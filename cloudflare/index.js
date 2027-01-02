import { DurableObject } from 'cloudflare:workers';
import { wakingPage, wantsPage } from './page.js';
import { authorized, sameOrigin, workerAuthorized, actionRateKey } from './access.js';
export { DhruvaBrowser } from './browser.js';

// Ten quiet minutes, then the server sleeps and costs nothing
const sleepAfter = 600_000;

export class DhruvaWeb extends DurableObject {
  starting;

  async fetch(request) {
    const production = new URL(request.url).hostname === this.env.APP_HOST;
    this.starting ??= this.startAndWait(production).finally(() => { this.starting = undefined; });
    if (production && wantsPage(request)) {
      // A sleeping server needs some seconds. Show a friendly page instead of an empty one
      const ready = await Promise.race([this.starting.then(() => true), scheduler.wait(1200).then(() => false)]);
      if (!ready) {
        this.ctx.waitUntil(this.starting.catch(() => {}));
        return new Response(wakingPage, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } });
      }
    }
    await this.starting;
    if (!sameOrigin(request)) return new Response("Origin not allowed", { status: 403 });
    const url = new URL(request.url);
    url.protocol = 'http:';
    url.host = 'container';
    const forwarded = new Request(url, request);
    // Never give the Python application the owner-only staging credential.
    forwarded.headers.delete('Authorization');
    forwarded.headers.delete('host');
    // Streamlit OAuth signs the public origin into its identity cookie. Preserve it
    // for production; the external same-origin check and explicit server address
    // still protect the WebSocket from cross-site requests.
    if (!production && request.headers.has('Origin')) forwarded.headers.set('Origin', 'http://container');
    return this.ctx.container.getTcpPort(8080).fetch(forwarded);
  }

  async startAndWait(production = false) {
    const container = this.ctx.container;
    const release = this.env.WEB_RELEASE || 'initial';
    if (container.running && await this.ctx.storage.get('webRelease') !== release) {
      await container.destroy();
    }
    if (!container.running) {
      const database = production ? this.env.PRODUCTION_DATABASE_URL : this.env.DATABASE_URL;
      if (!database) throw new Error('Database is not configured');
      const workerEnabled = production && this.env.PRODUCTION_WORKER_ENABLED === '1' && Boolean(this.env.WORKER_WAKE_TOKEN);
      container.start({
        image: container.images.base,
        instance: 'basic',
        enableInternet: true,
        env: {
          DATABASE_URL: database,
          ...(production ? {
            DHRUVA_PRODUCTION: '1',
            // '1' hides the email and password login
            DHRUVA_GOOGLE_ONLY: this.env.GOOGLE_ONLY || '0',
            GOOGLE_CLIENT_ID: this.env.GOOGLE_CLIENT_ID,
            GOOGLE_CLIENT_SECRET: this.env.GOOGLE_CLIENT_SECRET,
            GOOGLE_REDIRECT_URI: `https://${this.env.APP_HOST}/oauth2callback`,
            STREAMLIT_COOKIE_SECRET: this.env.STREAMLIT_COOKIE_SECRET,
          } : {}),
          GEMINI_API_KEY: this.env.GEMINI_API_KEY || '',
          MAIL_USER: this.env.MAIL_USER || '',
          MAIL_PASSWORD: this.env.MAIL_PASSWORD || '',
          MAIL_HOST: this.env.MAIL_HOST || 'smtp.gmail.com',
          PASSWORD_RESET_URL: `https://${this.env.APP_HOST}/sign_in`,
          DHRUVA_HOSTED: '1',
          DHRUVA_CLOUD_WORKER_ENABLED: workerEnabled ? '1' : '0',
          DHRUVA_CLOUD_ALLOW_SUBMIT: workerEnabled ? '1' : '0',
          ...(workerEnabled ? { WORKER_WAKE_TOKEN: this.env.WORKER_WAKE_TOKEN,
            WORKER_WAKE_URL: `https://${this.env.APP_HOST}/__worker_wake` } : {}),
          PORT: '8080',
          // The proxy connects to an internal hostname; allow the exact external
          // Streamlit origin while retaining CORS and XSRF protection.
          STREAMLIT_BROWSER_SERVER_ADDRESS: production ? this.env.APP_HOST : this.env.PUBLIC_HOST || 'localhost',
        },
      });
      await this.ctx.storage.put('webRelease', release);
    }
    await container.setInactivityTimeout(sleepAfter);
    const port = container.getTcpPort(8080);
    for (let i = 0; i < 120; i++) {
      try {
        const result = await port.fetch('http://container/_stcore/health', { signal: AbortSignal.timeout(1000) });
        await result.body?.cancel();
        if (result.ok) return;
      } catch { /* Container may still be starting. */ }
      await scheduler.wait(250);
    }
    throw new Error('Container readiness timeout');
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === env.APP_HOST) {
      if (env.PRODUCTION_ENABLED !== '1' || !env.PRODUCTION_DATABASE_URL || !env.GOOGLE_CLIENT_ID || !env.GOOGLE_CLIENT_SECRET || !env.STREAMLIT_COOKIE_SECRET) {
        return new Response('Dhruva is preparing secure sign-in. Please visit https://dhruvaapply.com/', {status:503, headers:{'Cache-Control':'no-store', 'X-Robots-Tag':'noindex'}});
      }
      if (url.pathname === '/__worker_wake') {
        if (request.method !== 'POST' || env.PRODUCTION_WORKER_ENABLED !== '1' || !await workerAuthorized(request, env.WORKER_WAKE_TOKEN)) {
          return new Response('Not allowed', {status:403});
        }
        // One browser is enough on a quiet day. When it is busy with somebody's jobs, call the helpers too
        const first = await env.DHRUVA_BROWSER.getByName('production-browser').wake();
        if ((await first.clone().json()).busy) {
          await Promise.all(['production-browser-2', 'production-browser-3'].map(name => env.DHRUVA_BROWSER.getByName(name).wake()));
        }
        return first;
      }
      if (url.pathname.startsWith('/__') || !sameOrigin(request)) return new Response('Not allowed', {status:403});
      if (url.pathname.startsWith('/_stcore/upload_file/') && Number(request.headers.get('Content-Length')) > 11 * 1024 * 1024) {
        return new Response('File too large', {status:413});
      }
      const rateKey = actionRateKey(request);
      if (rateKey && env.WEB_ACTION_RATE && !(await env.WEB_ACTION_RATE.limit({key:rateKey})).success) {
        return new Response('Please wait a minute before trying again.', {status:429, headers:{'Retry-After':'60'}});
      }
      try {
        const response = await env.DHRUVA_WEB.getByName('production-web').fetch(request);
        if (response.status === 101) return response;
        const headers = new Headers(response.headers);
        // The proxy terminates TLS. Mark the auth and XSRF cookies HTTPS-only.
        const cookies = headers.getSetCookie();
        headers.delete('Set-Cookie');
        for (const cookie of cookies) headers.append('Set-Cookie', /(?:^|;\s*)secure(?:;|$)/i.test(cookie) ? cookie : `${cookie}; Secure`);
        headers.set('Strict-Transport-Security', 'max-age=31536000');
        headers.set('X-Content-Type-Options', 'nosniff');
        headers.set('Referrer-Policy', 'no-referrer');
        headers.set('X-Robots-Tag', 'noindex, nofollow');
        const page = new Response(response.body, { status: response.status, statusText: response.statusText, headers });
        // Until the app has loaded, the browser tab would say "Streamlit"
        if (!(headers.get('Content-Type') || '').includes('text/html')) return page;
        return new HTMLRewriter().on('title', { element(tag) { tag.setInnerContent('Dhruva'); } }).transform(page);
      } catch (error) {
        console.error(JSON.stringify({event:'production_unavailable', error:error.name}));
        return new Response('Dhruva is temporarily unavailable.', {status:503, headers:{'Cache-Control':'no-store'}});
      }
    }
    if (!env.STAGING_PASSWORD || !env.DATABASE_URL) {
      return new Response('Staging has not been configured.', { status: 503, headers: { 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow' } });
    }
    if (!await authorized(request, env.STAGING_PASSWORD)) {
      return new Response('Private Dhruva staging', {
        status: 401,
        headers: { 'WWW-Authenticate': 'Basic realm="Dhruva staging", charset="UTF-8"', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow' },
      });
    }
    if (!sameOrigin(request)) return new Response("Origin not allowed", { status: 403 });
    try {
      if (url.pathname === '/__production_worker_status' && request.method === 'GET') {
        return await env.DHRUVA_BROWSER.getByName('production-browser').status();
      }
      if (url.pathname === '/__worker_lifecycle') {
        return await env.DHRUVA_BROWSER.getByName('staging-browser-lifecycle').lifecycleSmoke(request.method);
      }
      if (new URL(request.url).pathname === '/__worker_smoke' && request.method === 'POST') {
        return await env.DHRUVA_BROWSER.getByName('staging-browser-smoke').smoke();
      }
      const response = await env.DHRUVA_WEB.getByName('staging-web').fetch(request);
      // Keep private staging out of search results without altering WebSocket upgrades.
      if (response.status === 101) return response;
      const headers = new Headers(response.headers);
      headers.set('X-Robots-Tag', 'noindex, nofollow');
      return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
    } catch (error) {
      console.error(JSON.stringify({ event: 'staging_unavailable', error: error.name }));
      return new Response('Dhruva is temporarily unavailable.', { status: 503, headers: { 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow' } });
    }
  },
};
