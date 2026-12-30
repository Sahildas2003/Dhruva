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
