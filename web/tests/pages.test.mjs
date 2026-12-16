/**
 * Check the static Pages bundle: the fetch shim must answer /api/analyze with
 * the same body the Worker would, and must leave every other request alone.
 * Run `npm --prefix web run pages` first.
 */
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const site = new URL('../../site/', import.meta.url);
const page = await readFile(new URL('index.html', site), 'utf8');

assert.match(page, /<script type="module" src="\.\/app\.js"><\/script>/, 'module script missing');
assert.match(page, /http-equiv="Content-Security-Policy"/, 'meta CSP missing');
assert.match(page, /script-src 'sha256-[^']+' 'self'/, 'inline script hash missing from CSP');
assert.ok(!/frame-ancestors/.test(page.split('</head>')[0]), 'frame-ancestors is ignored in meta CSP');

// The bundle expects a browser: give it the two globals it touches.
let passthrough = 0;
globalThis.location = {href: 'https://example.github.io/payrakshak-ai/'};
globalThis.fetch = async () => {
  passthrough++;
  return new Response('upstream');
};

// `site` is already a file:// URL, so resolve against it directly. Going via
// .pathname and pathToFileURL() round-trips through a platform-specific path
// and breaks on Windows, where the pathname starts /C:/ and the drive letter
// is then prepended a second time.
await import(new URL('app.js', site).href);

const scenario = {
  intent: 'I am expecting a refund of 5000 rupees.',
  context: 'A person says I must pay a fee before my refund can be released.',
  operation: 'send', amount: 5000, recipient: 'Demo merchant', expected: '',
};
const call = (path, body) => globalThis.fetch(path, {
  method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body),
});

// Absolute path, as index.html writes it, and a repo-subpath form.
for (const path of ['/api/analyze', './api/analyze']) {
  const response = await call(path, scenario);
  assert.equal(response.status, 200, `shim did not answer ${path}`);
  const data = await response.json();
  assert.equal(data.level, 'STOP & VERIFY', `wrong verdict for ${path}`);
  assert.deepEqual([...data.flags.map(f => f.type)].sort(), ['mismatch', 'pressure']);
}

// Validation still runs inside the shim.
assert.equal((await call('/api/analyze', {...scenario, operation: 'transfer'})).status, 400);
assert.equal((await call('/api/analyze', {...scenario, intent: '  '})).status, 400);
assert.equal((await call('/api/analyze', {...scenario, amount: 0})).status, 400);

// Anything else goes to the network untouched.
assert.equal(await (await globalThis.fetch('/some/other/path')).text(), 'upstream');
assert.equal(passthrough, 1, 'shim intercepted a request it should have passed through');

console.log('Static Pages bundle: shim routes /api/analyze to the Worker, validation intact, '
  + 'other requests passed through.');
