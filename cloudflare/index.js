import { DurableObject } from 'cloudflare:workers';
import { authorized, sameOrigin } from './access.js';
export { DhruvaBrowser } from './browser.js';

const sleepAfter = 120_000;

export class DhruvaWeb extends DurableObject {
  starting;

  async fetch(request) {
    this.starting ??= this.startAndWait().finally(() => { this.starting = undefined; });
    await this.starting;
    if (!sameOrigin(request)) return new Response("Origin not allowed", { status: 403 });
    const url = new URL(request.url);
    url.protocol = 'http:';
    url.host = 'container';
    const forwarded = new Request(url, request);
    // Never give the Python application the owner-only staging credential.
    forwarded.headers.delete('Authorization');
    forwarded.headers.delete('host');
    if (request.headers.has('Origin')) forwarded.headers.set('Origin', 'http://container');
    return this.ctx.container.getTcpPort(8080).fetch(forwarded);
  }

  async startAndWait() {
    const container = this.ctx.container;
    if (!container.running) {
      if (!this.env.DATABASE_URL) throw new Error('Database is not configured');
      container.start({
        image: container.images.base,
        instance: 'basic',
        enableInternet: true,
        env: {
          DATABASE_URL: this.env.DATABASE_URL,
          GEMINI_API_KEY: this.env.GEMINI_API_KEY || '',
          DHRUVA_HOSTED: '1',
          DHRUVA_CLOUD_WORKER_ENABLED: '0',
          DHRUVA_CLOUD_ALLOW_SUBMIT: '0',
          PORT: '8080',
          // The proxy connects to an internal hostname; allow the exact external
          // Streamlit origin while retaining CORS and XSRF protection.
          STREAMLIT_BROWSER_SERVER_ADDRESS: this.env.PUBLIC_HOST || 'localhost',
        },
      });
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
