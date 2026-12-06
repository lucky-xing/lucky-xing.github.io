const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const dir='finance/sectors/';
const template=fs.readFileSync(dir+'china-semiconductor-2026-11.html','utf8');
const head=template.slice(0,template.indexOf('<main class="research">')).replace(/<title>.*?<\/title>/,'<title>AI安全与金融AI安全研究 · 2026-12-06</title>').replace(/<meta name="description" content="[^"]*">/,'<meta name="description" content="AI安全、金融AI治理与反欺诈研究">');
const source=fs.readFileSync('scripts/build-china-semiconductor-report.cjs','utf8');
const render=vm.runInNewContext('const f=(x,n)=>x.toFixed(n);'+source.slice(source.indexOf('const colors='),source.indexOf('const index='))+';chart');
const names={'159851':'金融科技ETF','159852':'软件ETF','000300':'沪深300'};
const history=Object.fromEntries(Object.keys(names).map(c=>[c,JSON.parse(fs.readFileSync('.cache/ai-security/'+c+'-day.json')).data.klines.map(v=>{const [date,,close,,,,amount]=v.split(',');return [date,+close,+amount/1e8]})]));
function series(month){
 return Object.entries(history).map(([c,rows])=>{const s=month?[...new Map(rows.filter(r=>r[0]>='2023-01-01').map(r=>[r[0].slice(0,7),r])).values()]:rows.slice(-250);return {name:names[c],rows:s.map(r=>[month?r[0].slice(0,7):r[0],100*r[1]/s[0][1]])};});
}
const charts=render('ETF与沪深300日线','共同起点100',series(false),'东方财富前复权收盘；沪深300为价格指数')+render('ETF与沪深300月线','共同起点100，12月截至4日',series(true),'东方财富前复权收盘，月末采样')+render('ETF成交额日线','亿元，近60个交易日',Object.entries(history).slice(0,2).map(([c,r])=>({name:names[c],rows:r.slice(-60).map(([d,,a])=>[d,a])})),'东方财富成交额，买卖合计');
for(const [c,r] of Object.entries(history)){assert.equal(r.at(-1)[0],'2026-12-04');console.log(c,'20日日均成交',r.slice(-20).reduce((s,x)=>s+x[2],0)/20,'近20日低高',Math.min(...r.slice(-20).map(x=>x[1])),Math.max(...r.slice(-20).map(x=>x[1])));}
const body=fs.readFileSync('scripts/ai-finance-security-report.html','utf8').replace('{{charts}}',charts).replace('{{attackDefense}}',fs.readFileSync('scripts/ai-security-attack-defense.html','utf8')).replace('{{coreChain}}',fs.readFileSync('scripts/ai-security-core-chain.html','utf8').trimStart());
assert.ok(!/NaN|undefined|\{\{/.test(body));fs.writeFileSync(dir+'ai-finance-security-2026-12.html',head+body);
fs.writeFileSync(dir+'data/ai-finance-security-market-20261204.json',JSON.stringify(history)+'\n');
