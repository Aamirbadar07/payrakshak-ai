/** Same trained TF-IDF / logistic-regression inference as the Python prototype. */
function grams(text, kind) {
  const out = [];
  if (kind === 'word') {
    const tokens = (text.match(/[\p{L}\p{N}_]+/gu) ?? []).filter(t => [...t].length >= 2);
    return tokens.concat(tokens.slice(1).map((t, i) => tokens[i] + ' ' + t));
  }
  const chars = [...text.replace(/\s{2,}/gu, ' ')];
  for (let n = 2; n <= 5; n++) {
    for (let i = 0; i + n <= chars.length; i++) out.push(chars.slice(i, i+n).join(''));
  }
  return out;
}
function classify(model, text) {
  const scores = model.bias.slice();
  let offset = 0;
  for (const term of model.terms) {
    const counts = new Map();
    for (const gram of grams(text.toLowerCase(), term.kind)) {
      if (Object.hasOwn(term.index, gram)) {
        const pos = term.index[gram];
        counts.set(pos, 1 + (counts.get(pos) || 0));
      }
    }
    let norm = 0;
    for (const [i, n] of counts) {
      const x = (1 + Math.log(n)) * term.idf[i];
      counts.set(i,x); norm += x*x;
    }
    if (norm) for (const [i,x] of counts) {
      for (let c=0;c<scores.length;c++) scores[c] += model.weights[c][offset+i] * x / Math.sqrt(norm);
    }
    offset += term.idf.length;
  }
  let p;
  if (scores.length===1) {
    const positive=1/(1+Math.exp(-scores[0]));
    p=[1-positive,positive];
  } else {
    const max=Math.max(...scores);
    const e=scores.map(s=>Math.exp(s-max));
    const sum=e.reduce((a,b)=>a+b,0);
    p=e.map(v=>v/sum);
  }
  const best=p.indexOf(Math.max(...p));
  return [model.labels[best],p[best]];
}
const folded = s => s.trim().toLowerCase().replaceAll('ß','ss').replaceAll('ς','σ');
function analyze(d) {
  const [i,p] = d.intent.trim() ? classify(MODELS.intent,d.intent.trim()) : ['unclear',0];
  const intent = p<.52 ? 'unclear' : i;
  const [c,q] = d.context.trim() ? classify(MODELS.context,d.context.trim()) : ['unknown',0];
  const context=q<.62?'unknown':c;
  const flags=[];
  const add=(type,text)=>flags.push({type,text});
  if ((intent==='send'||intent==='receive') && intent!==d.operation) add('mismatch',`Your stated intent is to ${intent} money, but this simulated operation will ${d.operation} money.`);
  if (context==='concern') add('pressure','The context resembles a potentially manipulative or suspicious financial request.');
  if (d.expected.trim() && d.recipient.trim() && folded(d.expected)!==folded(d.recipient)) add('recipient','The expected and displayed recipient names differ; verify independently.');
  if (intent==='unclear') add('unclear','The model could not establish your payment intention confidently.');
  if (context==='unknown') add('context','There is not enough reliable context to assess the circumstances.');
  const high=flags.some(f=>f.type==='mismatch'||f.type==='pressure');
  return {intent, confidence:Math.round(p*100), context, context_confidence:Math.round(q*100), operation:d.operation, amount:d.amount, recipient:d.recipient,
    level:high?'STOP & VERIFY':flags.length?'REVIEW REQUIRED':'NO MISMATCH FOUND', flags,
    advice:high?'Do not continue until you have independently verified the request and purpose.':flags.length?'Pause and confirm the details through a trusted source.':'Review the amount and recipient yourself. No mismatch found is not a safety guarantee.',
    training_examples:MODELS.samples};
}
const headers = {
  'Content-Security-Policy': CSP,
  'X-Content-Type-Options':'nosniff',
  'Referrer-Policy':'no-referrer',
  'Permissions-Policy':'camera=(), microphone=(), geolocation=(), payment=()',
  'Cache-Control':'no-store',
};
function json(obj,status=200, extra={}) {
  return Response.json(obj,{status,headers:{...headers,...extra}});
}
async function readJSON(request) {
  const MAX=18000;
  if (Number(request.headers.get('content-length'))>MAX) throw {status:413,text:'Scenario is too large.'};
  if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get('content-type')||'')) throw {status:415,text:'Send a JSON scenario.'};
  if (!request.body) throw {status:400,text:'Enter a simulated scenario.'};
  const reader=request.body.getReader();
  let size=0, raw='';
  const decoder=new TextDecoder('utf-8',{fatal:true});
  try {
    while(true) {
      const {done,value}=await reader.read();
      if(done) break;
      size+=value.byteLength;
      if(size>MAX) { await reader.cancel(); throw {status:413,text:'Scenario is too large.'}; }
      raw+=decoder.decode(value,{stream:true});
    }
    const data=JSON.parse(raw+decoder.decode());
    if (!data || typeof data!=='object' || Array.isArray(data)) throw Error();
    return data;
  } catch (err) {
    if (err.status===413) throw err;
    throw {status:400,text:'Enter a valid JSON scenario.'};
  } finally {reader.releaseLock();}
}
function input(d) {
  const out={};
  for(const [key,max] of [['intent',2000],['context',2000],['recipient',90],['expected',90]]) {
    const value=d[key]??'';
    if(typeof value!=='string' || value.length>max) throw {status:400,text:'Keep text fields within their character limits.'};
    out[key]=value.trim();
  }
  if(!out.intent) throw {status:400,text:'Describe what you intend to do.'};
  if(!['send','receive'].includes(d.operation)) throw {status:400,text:'Choose a simulated payment direction.'};
  const amount=(typeof d.amount==='number'||(typeof d.amount==='string' && /^\d+(?:\.\d{1,2})?$/.test(d.amount.trim())))?Number(d.amount):NaN;
  if(!Number.isFinite(amount)||amount<1||amount>1000000||Math.abs(amount*100-Math.round(amount*100))>1e-6) throw {status:400,text:'Enter an amount from ₹1 to ₹10,00,000 with up to two decimal places.'};
  return {...out,operation:d.operation,amount};
}
export default {
  async fetch(request) {
    const url=new URL(request.url);
    if(url.pathname==='/api/analyze') {
      if(request.method!=='POST') return json({error:'Use POST to analyse a scenario.'},405,{Allow:'POST'});
      try { return json(analyze(input(await readJSON(request)))); }
      catch (e) { return json({error:e.text||'Analysis could not be completed.'},e.status||500); }
    }
    if(!['GET','HEAD'].includes(request.method)) return json({error:'Method not allowed.'},405,{Allow:'GET, HEAD'});
    if(url.pathname==='/health') return request.method==='HEAD'?new Response(null,{headers}):json({ok:true,model:'tfidf-logistic-regression',samples:MODELS.samples});
    if(url.pathname==='/favicon.ico') return new Response(null,{status:204,headers});
    if(url.pathname!=='/') return json({error:'Not found.'},404);
    return new Response(request.method==='HEAD'?null:HTML,{headers:{...headers,'Content-Type':'text/html; charset=utf-8'}});
  },
};
