const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const cutoff = '2026-11-27';
const read = key => fs.readFileSync(path.join(root,'.cache/robot/china-semi',key+'.raw'),'utf8');
const json = key => JSON.parse(read(key));
const pct = (a,b) => 100*(a/b-1);
const avg = a => a.reduce((s,v)=>s+v,0)/a.length;
const sum = a => a.reduce((s,v)=>s+v,0);
const monthly = a => [...new Map(a.map(r=>[r[0].slice(0,7),r])).values()];
const windows = [5,20,60];
const stats = rows => {
  const close=rows.at(-1)[1];
  return {close,ret:windows.map(n=>pct(close,rows.at(-1-n)[1])),ma: [20,60].map(n=>avg(rows.slice(-n).map(r=>r[1]))),amount:rows.at(-1)[2],avgAmount:avg(rows.slice(-20).map(r=>r[2])),low:Math.min(...rows.slice(-20).map(r=>r[3])),high:Math.max(...rows.slice(-20).map(r=>r[4])),yesterday:rows.at(-2)[1]};
};
function prices(key){
  const rows=json(key).data.klines.map(line=>{const [d,,c,h,l,,a]=line.split(',');return [d,+c,+a/1e8,+l,+h];}).filter(r=>r[0]<=cutoff);
  assert.equal(rows.at(-1)[0],cutoff);
  return rows;
}
function pack(rows){return {daily:rows.slice(-250),monthly:monthly(rows),...stats(rows)};}
function flow(code){
  const rows=json(code+'-flow').data.klines.map(s=>{const [d,v]=s.split(',');return [d,+v/1e8];}).filter(r=>r[0]<=cutoff).slice(-60);
  assert.equal(rows.at(-1)[0],cutoff);
  return {rows,net:windows.map(n=>sum(rows.slice(-n).map(r=>r[1])))};
}
const companies=[
  ['002371','北方华创','前道设备'],['688012','中微公司','刻蚀与沉积'],['688019','安集科技','CMP材料'],['688008','澜起科技','内存互连'],['603986','兆易创新','存储及MCU'],['688981','中芯国际','晶圆代工'],['600584','长电科技','封装测试']
].map(([code,name,segment])=>{
  const entries=json(code+'-fin').result.data.filter(r=>r.NOTICE_DATE?.slice(0,10)<=cutoff);
  const f=entries.find(r=>r.REPORT_DATE.startsWith('2026-09-30'));
  const fy=entries.find(r=>r.REPORT_DATE.startsWith('2025-12-31'));
  const prev=entries.find(r=>r.REPORT_DATE.startsWith('2025-09-30'));
  const ttm=k=>(fy[k]+f[k]-prev[k])/1e8;
  const p=pack(prices(code+'-day')),cap=p.close*f.TOTAL_SHARE/1e8;
  return {code,name,segment,...p,flow:flow(code),cap,pe:cap/ttm('PARENTNETPROFIT'),corePe:cap/ttm('KCFJCXSYJLR'),pb:p.close/f.BPS,ttm:ttm('PARENTNETPROFIT'),sales:f.TOTALOPERATEREVE/1e8,salesYoy:f.TOTALOPERATEREVETZ,profit:f.PARENTNETPROFIT/1e8,profitYoy:f.PARENTNETPROFITTZ,core:f.KCFJCXSYJLR/1e8,gross:f.XSMLL,net:pct(f.PARENTNETPROFIT+f.TOTALOPERATEREVE,f.TOTALOPERATEREVE),roe:f.ROEJQ,cash:f.NETCASH_OPERATE_PK/1e8,cashPrior:prev.NETCASH_OPERATE_PK/1e8};
});
const funds=[['512480','国联安半导体ETF','wide','H30184',[['2026-07-03',2]]],['159995','华夏芯片ETF','chip','980017',[['2026-07-07',2]]],['159516','国泰半导体材料设备ETF','equip','931743',[['2026-03-30',2],['2026-07-10',2]]]].map(([code,name,key,index,events])=>{
  const raw=prices(code+'-day');
  const adjusted=raw.map(([d,c,a,l,h])=>{const divisor=events.reduce((v,[date,ratio])=>d<date?v*ratio:v,1);return [d,c/divisor,a,l/divisor,h/divisor];});
  const html=read(key).replaceAll('\\\"','"');
  const nav=JSON.parse(html.match(/"recentDaily":(\[\{.*?\}\])/s)[1]).map(r=>({...r,date:new Date(r.tradeAt+28800000).toISOString().slice(0,10)})).filter(r=>r.date<=cutoff).sort((a,b)=>a.date.localeCompare(b.date));
  const last=nav.at(-1),recent=nav.slice(-60);
  assert.equal(last.date,cutoff);assert.equal(raw.at(-1)[1],last.close);
  return {code,name,index,events,...pack(adjusted),flow:flow(code),nav:last.nav,assets:last.currentNetAssets/1e8,discount:pct(last.close,last.nav),navDaily:recent.map(r=>[r.date,r.nav,r.shares/1e8,r.netSubscriptionAmount/1e8]),net:windows.map(n=>sum(recent.slice(-n).map(r=>r.netSubscriptionAmount/1e8))),unit:windows.map(n=>sum(recent.slice(-n).map(r=>r.netSubscriptionShares/1e8))),latestNet:last.netSubscriptionAmount/1e8};
});
function official(key){
  const rows=json(key).data.map(r=>[r.tradeDate.replace(/^(\d{4})(\d{2})(\d{2})$/,'$1-$2-$3'),r.close,r.tradingValue,r.low,r.high]).filter(r=>r[0]<=cutoff&&r[0]>'2021-11-27');
  assert.equal(rows.at(-1)[0],cutoff);
  return pack(rows);
}
const index=official('csi'),bench=official('bench');
const compressed=read('index').replaceAll('\\\"','"').match(/"compressedIndexDaily":\{[^}]*?"fieldNames":(\[[^\]]+\]),"values":(\[\[.*?\]\])/s);
const fields=JSON.parse(compressed[1]);
const valuations=JSON.parse(compressed[2]).map(r=>['date','close','equalWeightedPeTtm','equalWeightedPbTtm'].map(k=>r[fields.indexOf(k)])).filter(r=>r[0]<=cutoff&&r[2]>0&&r[3]>0);
assert.equal(valuations.at(-1)[0],cutoff);
const correlation=(a,b)=>{
  const am=avg(a),bm=avg(b);
  return sum(a.map((v,i)=>(v-am)*(b[i]-bm)))/Math.sqrt(sum(a.map(v=>(v-am)**2))*sum(b.map(v=>(v-bm)**2)));
};
const rank=a=>a.map(v=>a.filter(x=>x<v).length+(a.filter(x=>x===v).length+1)/2);
const monthRows=monthly(valuations);
const describe=(rows,col)=>{
  const values=rows.map(r=>r[col]).sort((a,b)=>a-b),current=rows.at(-1)[col];
  return {current,pct:100*values.filter(v=>v<=current).length/values.length,bands:[.2,.5,.8].map(q=>values[Math.ceil(q*values.length)-1])};
};
const valuationWindows=[10,5,3].map(years=>{
  const start=(2026-years)+'-11-27';
  const rows=valuations.filter(r=>r[0]>=start),m=monthRows.filter(r=>r[0]>=start&&r[0]<'2026-11-01');
  const correlationRows=[2,3].map(col=>{
    const diff=m.slice(1).map((r,i)=>[Math.log(r[1]/m[i][1]),Math.log(r[col]/m[i][col])]);
    const future=m.slice(0,-6).map((r,i)=>[r[col],pct(m[i+6][1],r[1])]);
    return {level:correlation(m.map(r=>r[col]),m.map(r=>r[1])),change:correlation(diff.map(r=>r[0]),diff.map(r=>r[1])),forward:correlation(rank(future.map(r=>r[0])),rank(future.map(r=>r[1])))};
  });
  return {years,start:rows[0][0],n:rows.length,pe:describe(rows,2),pb:describe(rows,3),m:m.length,monthStart:m[0][0],monthEnd:m.at(-1)[0],correlationRows};
});
const result={cutoff,index,bench,companies,funds,valuations,valuationWindows};
fs.writeFileSync(path.join(root,'finance/sectors/data/china-semiconductor-20261127.js'),'window.CHINA_SEMI = '+JSON.stringify(result)+';\n');
for(const r of [...companies,...funds,index,bench]) console.log(r.name,r.close,r.ret.map(x=>x.toFixed(2)),r.ma,r.low,r.high,r.cap,r.pe,r.corePe,r.pb,r.net,r.unit,r.flow?.net,r.avgAmount,r.latestNet);
console.log(JSON.stringify(valuationWindows));
