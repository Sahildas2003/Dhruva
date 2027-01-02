import { cp, mkdir } from 'node:fs/promises';
const target = '.wrangler/public-site';
await mkdir(`${target}/assets`, { recursive: true });
await cp('cloudflare/public', target, { recursive: true });
for (const name of ['favicon.png', 'hero.jpg', 'night_sky.jpg']) {
  await cp(`assets/${name}`, `${target}/assets/${name}`);
}
