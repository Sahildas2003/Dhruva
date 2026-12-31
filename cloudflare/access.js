// Private staging gate; only authenticated requests can start a container.
export async function authorized(request, password) {
  if (typeof password !== 'string' || password.length < 24) return false;
  const expected = `Basic ${btoa(`staging:${password}`)}`;
  const supplied = request.headers.get('Authorization') || '';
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
