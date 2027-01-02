// Private staging gate; only authenticated requests can start a container.
export async function authorized(request, password) {
  if (typeof password !== 'string' || password.length < 24) return false;
  return equalSecret(`Basic ${btoa(`staging:${password}`)}`, request.headers.get('Authorization') || '');
}

export async function workerAuthorized(request, token) {
  return typeof token === 'string' && token.length >= 32
    && await equalSecret(`Bearer ${token}`, request.headers.get('Authorization') || '');
}

async function equalSecret(expected, supplied) {
  const encode = new TextEncoder();
  const [left, right] = await Promise.all([
    crypto.subtle.digest('SHA-256', encode.encode(expected)),
    crypto.subtle.digest('SHA-256', encode.encode(supplied)),
  ]);
  let difference = 0;
  const a = new Uint8Array(left), b = new Uint8Array(right);
  for (let i = 0; i < a.length; i++) difference |= a[i] ^ b[i];
  return difference === 0;
}

// The browser must originate from the public site before the proxy rewrites
// its Origin header to match the container's internal HTTP hostname.
export function sameOrigin(request) {
  const origin = request.headers.get('Origin');
  return origin === null || origin === new URL(request.url).origin;
}


// Only expensive, dynamic entry points are limited; static assets and job pages
// continue to load normally. Group upload IDs into one per-client counter.
export function actionRateKey(request) {
  const path = new URL(request.url).pathname;
  let action = null;
  if (path === '/auth/login' || path === '/oauth2callback') action = 'auth';
  else if (path.startsWith('/_stcore/upload_file/')) action = 'upload';
  else if (path === '/_stcore/stream') action = 'socket';
  if (!action) return null;
  const ip = request.headers.get('CF-Connecting-IP');
  return ip ? `${action}:${ip}` : null;
}
