const assert=require('node:assert/strict');
const Q=require('./engine.js');
const run=(symbol,tf,mode)=>{let raw=Q.demo(symbol,6490);raw._interval=15;let bars=Q.aggregate(raw,tf,15),a=Q.analyze(bars,tf,raw,mode),r=Q.backtest(bars,a,{start:Math.floor(bars.length*.7)});return {raw,bars,a,r}};
for(const symbol of Object.keys(Q.assets))for(const tf of [15,60,240])for(const mode of ['hybrid','sweep','breakout']){
 const {bars,a,r}=run(symbol,tf,mode);
 assert(a.ind.every(x=>Number.isFinite(x.atr)&&x.rsi>=0&&x.rsi<=100));
 for(const p of a.plans.filter(Boolean)){
  assert(p.i>=60);assert(p.risk>0);assert(p.side==='BUY'?p.stop<p.entry&&p.entry<p.tp1&&p.tp1<p.tp2:p.stop>p.entry&&p.entry>p.tp1&&p.tp1>p.tp2);
 }
 let prev=-1;for(const t of r.trades){assert(t.entryI>t.i);assert(t.exitI>=t.entryI);assert(t.entryI>prev);assert(Number.isFinite(t.pnl));assert(t.units>0);prev=t.exitI;}
 assert(Math.abs(r.balance-(r.capital+r.trades.reduce((s,t)=>s+t.pnl,0)))<1e-6);
}
// No lookahead: full-series outputs up to cursor equal truncated-series outputs.
for(const tf of [15,60,240]){
 let {raw,bars,a}=run('XAUUSD',tf,'hybrid');
 let k=Math.floor(bars.length*.81), cut=bars[k].t+tf*Q.MIN;
 let prefix=raw.filter(b=>b.t<cut);prefix._interval=15;
 let pBars=Q.aggregate(prefix,tf,15),pAnalysis=Q.analyze(pBars,tf,prefix,'hybrid');
 assert.deepEqual(pAnalysis.plans,a.plans.slice(0,pBars.length));
 assert.deepEqual(pAnalysis.hmap,a.hmap.slice(0,pBars.length));
}
// Explicit stop priority, no fill on signal candle, cost-aware accounting.
let b=[{t:0,o:100,h:110,l:90,c:100,v:1},{t:900000,o:100,h:104,l:95,c:101,v:1},{t:1800000,o:101,h:110,l:95,c:102,v:1}];
let p={i:0,t:0,side:'BUY',kind:'Test',entry:102,stop:98,tp1:106,tp2:110,risk:4,expiry:8};
let r=Q.backtest(b,{plans:[p,null,null]},{start:0,end:2,capital:10000,riskPct:.5,costBps:0});
assert.equal(r.trades.length,1);assert.equal(r.trades[0].entryI,1);assert.equal(r.trades[0].why,'SL');assert.equal(r.trades[0].pnl,-50);
// CSV validation
const raw=Q.demo('XAUUSD',110);let csv='timestamp,open,high,low,close,volume\n'+raw.map(x=>[new Date(x.t).toISOString(),x.o,x.h,x.l,x.c,x.v].join(',')).join('\n');
let parsed=Q.parseCSV(csv);assert.equal(parsed.base,15);assert.equal(parsed.bars.length,110);
assert.throws(()=>Q.parseCSV('time,open,high,low,close\n1,2,3,4,5'));
console.log('PASS: 27 asset/timeframe/strategy combinations; prefix invariance (3 TFs); stop priority; CSV validation; accounting.');
