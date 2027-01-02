import test from 'node:test';
import assert from 'node:assert/strict';
import { wakingPage, wantsPage } from './page.js';

const visit = (path, headers = { Accept: 'text/html' }, method = 'GET') => wantsPage(new Request(`https://app.example${path}`, { headers, method }));

test('only normal page visits see the waiting page', () => {
  assert.equal(visit('/'), true);
  assert.equal(visit('/apply'), true);
  assert.equal(visit('/oauth2callback?code=x'), false);
  assert.equal(visit('/auth/login'), false);
  assert.equal(visit('/_stcore/health'), false);
  assert.equal(visit('/static/app.js', { Accept: '*/*' }), false);
  assert.equal(visit('/', { Accept: 'text/html' }, 'POST'), false);
});

test('the waiting page opens the app by itself', () => {
  assert.match(wakingPage, /_stcore\/health/);
  assert.match(wakingPage, /http-equiv="refresh"/);
});

test('the worker is not killed before its own time limit', async () => {
  const source = await (await import('node:fs/promises')).readFile(new URL('./browser.js', import.meta.url), 'utf8');
  const run = source.slice(source.indexOf("'cloud_worker.py', '--once'") - 120, source.indexOf("'cloud_worker.py', '--once'") + 300);
  const limit = Number(run.match(/'(\d+)', 'python', 'cloud_worker/)[1]) * 1000;
  const abort = Number(run.match(/AbortSignal\.timeout\(([\d_]+)\)/)[1].replaceAll('_', ''));
  assert.ok(abort > limit);
});
