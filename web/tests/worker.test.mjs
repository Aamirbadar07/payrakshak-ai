import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import worker from '../worker/index.js';
const route='https://demo.example';
const request=(path,init)=>worker.fetch(new Request(route+path,init));
const post=(body,headers={'Content-Type':'application/json'})=>request('/api/analyze',{method:'POST',body,headers});
const fixtures=JSON.parse(await readFile(new URL('./parity.json',import.meta.url)));
for(const [i,c] of fixtures.entries()){
  const r=await post(JSON.stringify(c.input));
  assert.equal(r.status,200,`parity fixture ${i}`);
  assert.deepEqual(await r.json(),c.output,`parity fixture ${i}`);
}
const normal=await request('/');
assert.equal(normal.status,200);
assert.match(normal.headers.get('content-security-policy'),/script-src 'sha256-/);
assert.match(await normal.text(),/PayRakshak AI/);
assert.equal((await request('/api/analyze')).status,405);
assert.equal((await request('/not-a-route')).status,404);
assert.equal((await post('x'.repeat(18001))).status,413);
assert.equal((await post('not json')).status,400);
assert.equal((await post('{}',{'Content-Type':'text/plain'})).status,415);
for(const extra of [{amount:-1},{amount:1.234},{amount:1000001},{amount:true},{intent:'  '},{operation:'transfer'}]){
  assert.equal((await post(JSON.stringify({...fixtures[0].input,...extra}))).status,400);
}
const health=await request('/health');
assert.equal((await health.json()).ok,true);
console.log(`Passed ${fixtures.length} Python/hosted-model parity cases and API validation checks.`);
