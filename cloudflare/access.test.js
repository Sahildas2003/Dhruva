import { test } from 'node:test';
import assert from 'node:assert/strict';
import { authorized, sameOrigin } from './access.js';

const password = 'synthetic-password-for-test-only';
const request = (value) => new Request('https://stage.example.invalid/', value ? { headers: { Authorization: value } } : {});
const credentials = (user, value) => `Basic ${btoa(`${user}:${value}`)}`;

test('staging requires a configured strong password and exact credentials', async () => {
  assert.equal(await authorized(request(credentials('staging', password)), password), true);
  assert.equal(await authorized(request(credentials('staging', password)), undefined), false);
  assert.equal(await authorized(request(credentials('staging', 'short')), 'short'), false);
  assert.equal(await authorized(request(), password), false);
  assert.equal(await authorized(request(credentials('other', password)), password), false);
  assert.equal(await authorized(request(credentials('staging', password + 'x')), password), false);
});

test('only same-origin browser requests may be proxied', () => {
  const url = 'https://stage.example.invalid/';
  assert.equal(sameOrigin(new Request(url)), true);
  assert.equal(sameOrigin(new Request(url, { headers: { Origin: 'https://stage.example.invalid' } })), true);
  assert.equal(sameOrigin(new Request(url, { headers: { Origin: 'https://other.example.invalid' } })), false);
  assert.equal(sameOrigin(new Request(url, { headers: { Origin: 'http://stage.example.invalid' } })), false);
});
