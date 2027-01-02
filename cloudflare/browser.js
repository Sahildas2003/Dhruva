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

// The staging probe uses a disposable database and only reads a public jobs feed.
const lifecycleScript = `import json, os, requests
from db import open_db
from cloud_worker import next_wake
from playwright.sync_api import sync_playwright
assert os.getuid() != 0
db = open_db()
try:
    assert db.execute('SELECT 1').fetchone()[0] == 1
finally:
    db.close()
assert requests.get('https://boards-api.greenhouse.io/v1/boards/stripe/jobs', timeout=20).status_code == 200
with sync_playwright() as play:
    browser = play.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content('<h1>Worker ready</h1>')
    assert page.locator('h1').inner_text() == 'Worker ready'
    browser.close()
print(json.dumps({'database': True, 'public_job_feed': True, 'chromium': True, 'next_wake': next_wake()}))`;

export class DhruvaBrowser extends DurableObject {
  active = false;

  // A durable alarm starts the expensive browser only when work is available.
  async wake() {
    const now = Date.now();
    await this.ctx.storage.put('wakeRequested', crypto.randomUUID());
    const alarm = await this.ctx.storage.getAlarm();
    if (alarm === null || alarm > now + 1000) await this.ctx.storage.setAlarm(now + 1000);
    return Response.json({ queued: true, busy: this.active }, { status: 202 });
  }

  async alarm() {
    if (await this.ctx.storage.get('stagingProbe') === 'queued') {
      await this.runLifecycleProbe();
      return;
    }
    if (this.env.PRODUCTION_WORKER_ENABLED !== '1') return;
    if (this.active) {
      await this.ctx.storage.setAlarm(Date.now() + 30_000);
      return;
    }
    this.active = true;
    const requested = await this.ctx.storage.get('wakeRequested');
    const container = this.ctx.container;
    let next = Date.now() + 120_000;
    let outcome = 'failed';
    await this.ctx.storage.put('lastRun', {status:'running', time:Date.now()});
    try {
      // If the runtime is interrupted mid-claim, the next alarm can expire the lease.
      await this.ctx.storage.setAlarm(Date.now() + 14 * 60_000);
      if (!container.running) container.start({
        image: container.images.base,
        instance: 'standard-1',
        entrypoint: ['sleep', '900'],
        enableInternet: true,
      });
      // Cloudflare exec inherits only PATH, so inject the secrets directly into
      // the short-lived worker command instead of the container entrypoint.
      const process = await container.exec(['timeout', '--kill-after=5', '720', 'python', 'cloud_worker.py', '--once'], {
        cwd: '/app', user: 'dhruva', // Aborting kills the worker, so this must be longer than its own 720 second limit
        signal: AbortSignal.timeout(760_000),
        env: {
          DATABASE_URL: this.env.PRODUCTION_DATABASE_URL,
          GEMINI_API_KEY: this.env.GEMINI_API_KEY || '',
          DHRUVA_HOSTED: '1',
          DHRUVA_CLOUD_WORKER_ENABLED: '1',
          DHRUVA_CLOUD_ALLOW_SUBMIT: '1',
          PLAYWRIGHT_BROWSERS_PATH: '/opt/playwright',
        },
      });
      const output = await process.output();
      if (output.exitCode !== 0) throw new Error('Worker command failed');
      const lines = new TextDecoder().decode(output.stdout).trim().split('\n');
      const result = JSON.parse(lines.at(-1));
      next = result.next_wake === null ? null : Math.max(Date.now() + 1000, result.next_wake * 1000);
      if (next !== null && !Number.isFinite(next)) throw new Error('Invalid next wake');
      await this.ctx.storage.delete('consecutiveFailures');
      outcome = 'passed';
    } catch (error) {
      console.error(JSON.stringify({ event: 'application_worker_failed', error: error.name }));
      const failures = (await this.ctx.storage.get('consecutiveFailures') || 0) + 1;
      await this.ctx.storage.put('consecutiveFailures', failures);
      next = failures < 3 ? Date.now() + 120_000 : null;
    } finally {
      try {
        if (container.running) await container.destroy();
      } finally {
        if (await this.ctx.storage.get('wakeRequested') !== requested) next = Date.now() + 1000;
        if (next === null) await this.ctx.storage.deleteAlarm();
        else await this.ctx.storage.setAlarm(next);
        await this.ctx.storage.put('lastRun', {status:outcome, time:Date.now(), next, destroyed:!container.running});
        this.active = false;
      }
    }
  }

  async status() {
    return Response.json(await this.ctx.storage.get('lastRun') || {status:'not started'});
  }

  async lifecycleSmoke(method) {
    if (method === 'GET') return Response.json(await this.ctx.storage.get('stagingProbeResult') || {status: 'not started'});
    if (method !== 'POST') return new Response('Method not allowed', {status:405});
    const last = await this.ctx.storage.get('lastLifecycleSmoke') || 0;
    if (Date.now() - last < 300_000) return Response.json({status:'recently tested'}, {status:429});
    await this.ctx.storage.put('lastLifecycleSmoke', Date.now());
    await this.ctx.storage.put('stagingProbe', 'queued');
    await this.ctx.storage.put('stagingProbeResult', {status:'queued'});
    await this.ctx.storage.setAlarm(Date.now() + 1000);
    return Response.json({status:'queued'}, {status:202});
  }

  async runLifecycleProbe() {
    const container = this.ctx.container;
    let result = {status:'failed'};
    try {
      await this.ctx.storage.put('stagingProbeResult', {status:'running'});
      if (!container.running) container.start({
        image: container.images.base, instance:'standard-1', entrypoint:['sleep','180'], enableInternet:true,
      });
      const process = await container.exec(['timeout','--kill-after=5','120','python','-c',lifecycleScript],
        {cwd:'/app', user:'dhruva', signal:AbortSignal.timeout(150_000),
          env:{DATABASE_URL:this.env.DATABASE_URL, DHRUVA_HOSTED:'1', PLAYWRIGHT_BROWSERS_PATH:'/opt/playwright'}});
      const output = await process.output();
      if (output.exitCode !== 0) {
        result.exitCode = output.exitCode;
        throw new Error('Lifecycle probe failed');
      }
      result = {status:'passed', ...JSON.parse(new TextDecoder().decode(output.stdout).trim().split('\n').at(-1))};
    } catch (error) {
      console.error(JSON.stringify({event:'lifecycle_probe_failed', error:error.name}));
    } finally {
      try {
        if (container.running) await container.destroy();
        result.destroyed = !container.running;
      } finally {
        await this.ctx.storage.put('stagingProbeResult', result);
        await this.ctx.storage.delete('stagingProbe');
        await this.ctx.storage.deleteAlarm();
      }
    }
  }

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
