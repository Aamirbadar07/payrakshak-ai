/**
 * Build a static site/ directory that GitHub Pages can serve.
 *
 * Pages serves files, not code, so there is no POST /api/analyze to call. Rather
 * than reimplement inference for the browser, this reuses the assembled Worker
 * verbatim and installs a fetch shim that routes that one path to the Worker's
 * own fetch handler. Validation, policy and model code stay single-sourced in
 * web/src/runtime.mjs, so the 294 parity cases still cover what the static site
 * runs. index.html is untouched apart from one added module script and a meta
 * CSP standing in for the headers the Worker would send.
 *
 * Run `npm --prefix web run build` first, then `npm --prefix web run pages`.
 */
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';

const read = path => readFile(new URL('../' + path, import.meta.url), 'utf8');
const [html, worker] = await Promise.all(['../index.html', 'worker/index.js'].map(read));

const digest = source => "'sha256-" + createHash('sha256').update(source, 'utf8').digest('base64') + "'";
const inlineHashes = tag =>
  [...html.matchAll(new RegExp('<' + tag + '>([\\s\\S]*?)</' + tag + '>', 'g'))]
    .map(match => digest(match[1]))
    .join(' ');

// frame-ancestors is ignored in a meta policy, so it is omitted here rather
// than emitted and warned about; on Pages it would need a header anyway.
const csp = [
  "default-src 'none'",
  `script-src ${inlineHashes('script')} 'self'`,
  `style-src ${inlineHashes('style')}`,
  "connect-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
].join('; ');

const page = html.replace(
  '</body>',
  `<script type="module" src="./app.js"></script></body>`,
).replace(
  '<head>',
  `<head><meta http-equiv="Content-Security-Policy" content="${csp}">`,
);

if (!page.includes('./app.js')) throw new Error('could not inject the module script');
if (!page.includes('Content-Security-Policy')) throw new Error('could not inject the meta CSP');

const shim = `
// Route /api/analyze to the bundled Worker instead of the network. Any other
// request falls through to the real fetch untouched.
//
// The Worker matches url.pathname exactly, but a GitHub Pages project site is
// served from /<repo>/, so the page's own request resolves to
// /<repo>/api/analyze and would fall through to the Worker's 405 branch. The
// request is therefore rebuilt at the origin root before being handed over,
// which keeps the Worker's routing unchanged and works on a project site, a
// user site and a custom domain alike.
const upstream = globalThis.fetch.bind(globalThis);
globalThis.fetch = async (input, init) => {
  const request = input instanceof Request ? input : new Request(new URL(input, location.href), init);
  if (!new URL(request.url, location.href).pathname.endsWith('/api/analyze')) return upstream(input, init);
  const method = request.method.toUpperCase();
  const rooted = new Request(new URL('/api/analyze', location.href).href, {
    method,
    headers: request.headers,
    signal: request.signal,
    ...(method === 'GET' || method === 'HEAD' ? {} : {body: await request.text()}),
  });
  return worker.fetch(rooted);
};
`;

const app = worker.replace('export default {', 'const worker = {') + shim;
if (app.includes('export default')) throw new Error('worker export was not rewritten');

const out = new URL('../../site/', import.meta.url);
await mkdir(out, {recursive: true});
await writeFile(new URL('index.html', out), page);
await writeFile(new URL('app.js', out), app);
// Tell Pages not to run the file list through Jekyll.
await writeFile(new URL('.nojekyll', out), '');

const domain = process.env.PAGES_CUSTOM_DOMAIN?.trim();
if (domain) await writeFile(new URL('CNAME', out), domain + '\n');

console.log(`Built site/ for GitHub Pages (app.js ${(app.length / 1024).toFixed(0)} KiB`
  + `${domain ? `, CNAME ${domain}` : ''}).`);
