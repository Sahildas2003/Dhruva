// What a visitor sees while the server starts. It opens Dhruva by itself as soon as it is ready.
export const wakingPage = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dhruva</title><meta http-equiv="refresh" content="20"><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:radial-gradient(circle at 50% 20%,#23306b,#0b1030 60%);color:#fff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;text-align:center}
h1{font-family:Georgia,serif;font-size:2.4rem;margin:1.2rem 0 .4rem}p{color:#d5dcff;font-size:1.1rem;margin:0;padding:0 1rem}
.star{width:18px;height:18px;margin:auto;border-radius:50%;background:#fff;box-shadow:0 0 30px 12px #a5b4fc;animation:glow 1.4s ease-in-out infinite alternate}
@keyframes glow{to{box-shadow:0 0 50px 22px #a5b4fc}}@media(prefers-reduced-motion:reduce){.star{animation:none}}
</style></head><body><main role="status"><div class="star"></div><h1>Dhruva</h1><p>Waking up. This takes about 15 seconds.</p></main>
<script>(async()=>{for(let i=0;i<40;i++){await new Promise(r=>setTimeout(r,1500));try{const r=await fetch('/_stcore/health',{cache:'no-store'});if(r.ok&&(await r.text()).trim()==='ok'){location.reload();return}}catch{}}})()</script></body></html>`;

// Only a normal page visit may get the waiting page. Sign-in steps and data requests wait for the real server.
export function wantsPage(request) {
  const path = new URL(request.url).pathname;
  return request.method === 'GET' && !request.headers.has('Upgrade')
    && (request.headers.get('Accept') || '').includes('text/html')
    && !path.startsWith('/_stcore') && !path.startsWith('/auth') && path !== '/oauth2callback';
}
