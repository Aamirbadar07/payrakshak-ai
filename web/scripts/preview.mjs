import {createServer} from 'node:http';
import {Readable} from 'node:stream';
await import('./assemble.mjs');
const {default:worker}=await import('../worker/index.js');
const port=Number(process.env.PORT||5173);
const host=process.env.HOST||'0.0.0.0';
const server=createServer(async(req,res)=>{
  try {
    const origin='http://'+(req.headers.host||'localhost:'+port);
    const more=['GET','HEAD'].includes(req.method)?{}:{body:Readable.toWeb(req),duplex:'half'};
    const r=await worker.fetch(new Request(new URL(req.url,origin),{method:req.method,headers:req.headers,...more}));
    res.writeHead(r.status,Object.fromEntries(r.headers));
    if(r.body) Readable.fromWeb(r.body).pipe(res); else res.end();
  } catch {res.writeHead(500).end('Preview request failed.');}
});
server.listen(port,host,()=>console.log(`PayRakshak AI preview listening on http://${host}:${server.address().port}`));
