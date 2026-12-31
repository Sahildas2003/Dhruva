import { DurableObject } from 'cloudflare:workers';

const smokeScript = `import json, os
from playwright.sync_api import sync_playwright
assert os.getuid() != 0
with sync_playwright() as play:
    browser = play.chromium.launch(headless=True)
    first, second = browser.new_context(), browser.new_context()
    first.add_cookies([{'name':'synthetic','value':'test','url':'https://example.invalid'}])
    assert not second.cookies()
    page = first.new_page()
    page.set_content('<form><textarea maxlength="255" required></textarea><button>Submit</button></form><script>document.querySelector("form").onsubmit=e=>{e.preventDefault();document.body.innerHTML="<h1>Thank you for applying</h1>"}</script>')
    page.locator('textarea').fill('Synthetic application answer')
    assert page.locator('textarea').get_attribute('maxlength') == '255'
    page.get_by_role('button',name='Submit').click()
    assert page.get_by_role('heading').inner_text() == 'Thank you for applying'
    browser.close()
print(json.dumps({'chromium':True,'isolated_contexts':True,'synthetic_form':True,'non_root':True}))`;

// Staging only: start a short-lived, network-disabled browser container on demand.
// No customer records, API keys, or employer websites are involved in this check.
export class DhruvaBrowser extends DurableObject {
  async smoke() {
    const last = await this.ctx.storage.get('lastSmoke') || 0;
    if (Date.now() - last < 300_000) return Response.json({ status: 'recently tested' }, { status: 429 });
    await this.ctx.storage.put('lastSmoke', Date.now());
    const container = this.ctx.container;
    try {
      if (!container.running) container.start({
        image: container.images.base,
        instance: 'standard-1',
        entrypoint: ['sleep', '180'],
        enableInternet: false,
      });
      await container.setInactivityTimeout(30_000);
      const process = await container.exec(['python', '-c', smokeScript], {
        cwd: '/app', user: 'dhruva', env: { PLAYWRIGHT_BROWSERS_PATH: '/opt/playwright' },
        signal: AbortSignal.timeout(90_000),
      });
      const output = await process.output();
      if (output.exitCode !== 0) {
        console.error(JSON.stringify({ event: 'browser_smoke_failed', exitCode: output.exitCode,
          details: new TextDecoder().decode(output.stderr).slice(-1000) }));
        return Response.json({ status: 'failed', exitCode: output.exitCode }, { status: 500 });
      }
      return Response.json(JSON.parse(new TextDecoder().decode(output.stdout)));
    } catch (error) {
      console.error(JSON.stringify({ event: 'browser_smoke_failed', error: error.name }));
      return Response.json({ status: 'failed', error: error.name }, { status: 503 });
    } finally {
      if (container.running) await container.destroy();
    }
  }
}
