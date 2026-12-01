const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const dir=path.resolve(__dirname,'../finance/sectors');
const dataName='data/china-semiconductor-20261127.js';
const scope={window:{}};
vm.runInNewContext(fs.readFileSync(path.join(dir,dataName),'utf8'),scope);
const d=scope.window.CHINA_SEMI;
const f=(v,n=2)=>Number.isFinite(v)?v.toFixed(n):'—';
const nums=(a,n=2)=>a.map(x=>f(x,n)).join(' / ');
const table=(headers,rows)=>'<div class="table-scroll"><table><thead><tr>'+headers.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const colors=['#55d9c8','#ffd08a','#aaa9ff','#f7a4c0'];
function chart(title,unit,series,source){
  const dates=[...new Set(series.flatMap(s=>s.rows.map(r=>r[0])))].sort();
  const columns=new Map(dates.map((date,i)=>[date,72+760*i/(dates.length-1)]));
  const values=series.flatMap(s=>s.rows.map(r=>r[1])), min=Math.min(...values),max=Math.max(...values);
  const pad=(max-min||1)*.07, y=v=>22+212*(max+pad-v)/(max-min+2*pad);
  const grids=Array.from({length:5},(_,i)=>{const v=min+(max-min)*i/4;return '<line x1="72" x2="832" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#ffffff28"/><text x="64" y="'+(y(v)+4)+'" text-anchor="end">'+f(v,1)+'</text>';});
  const ticks=[0,1,2,3,4].map(i=>{const k=dates[Math.round(i*(dates.length-1)/4)];return '<text x="'+columns.get(k)+'" y="264" text-anchor="'+(i===0?'start':i===4?'end':'middle')+'">'+k+'</text>';});
  const lines=series.map((s,i)=>'<polyline fill="none" stroke="'+colors[i]+'" stroke-width="2" points="'+s.rows.map(([day,v])=>columns.get(day)+','+y(v)).join(' ')+'"/>');
  return '<div class="chart"><h3>'+title+'</h3><div class="legend">'+series.map((s,i)=>'<span style="color:'+colors[i]+'">● '+s.name+'</span>').join(' ')+'</div><svg role="img" aria-label="'+title+'，'+unit+'" viewBox="0 0 900 285">'+[...grids,...ticks,...lines].join('')+'</svg><p class="caption">'+dates[0]+' 至 '+dates.at(-1)+' · '+unit+'。'+source+'。</p></div>';
}
const index={...d.index,name:'中证全指半导体 H30184'},bench={...d.bench,name:'沪深300'};
const main=[...d.companies,...d.funds];
const get=code=>main.find(x=>x.code===code);
const normalized=(instruments,key)=>instruments.map(s=>{const rows=s[key];return {name:s.name,rows:rows.map(r=>[key==='monthly'?r[0].slice(0,7):r[0],100*r[1]/rows[0][1]])};});
const sectorCharts=chart('板块与沪深300日线','价格指数，起点100',normalized([index,bench],'daily'),'中证指数，不含分红')
 +chart('板块与沪深300月线','价格指数，起点100',normalized([index,bench],'monthly'),'中证指数，11月截至27日')
 +chart('相对强弱与成交', '相对指数和成交倍率均按各自区间起点归一为100',[
  {name:'半导体／沪深300',rows:index.daily.map((r,i)=>[r[0],100*(r[1]/bench.daily[i][1])/(index.daily[0][1]/bench.daily[0][1])])},
  {name:'半导体成分成交额',rows:index.daily.map(r=>[r[0],100*r[2]/index.daily[0][2]])}],'中证指数')
 +chart('三只ETF日线','份额折算调整价格，起点100',normalized(d.funds,'daily'),'东方财富收盘，按可识别折算事件调整')
 +chart('三只ETF月线','共同起始月2023-07，起点100',normalized(d.funds.map(s=>({...s,monthly:s.monthly.filter(r=>r[0]>='2023-07-01')})),'monthly'),'东方财富，11月截至27日')
 +chart('核心A股日线','未复权价格，起点100',normalized(['002371','688008','688981','600584'].map(get),'daily'),'东方财富，跨公司除权会影响走势')
 +chart('ETF累计净申赎估算','近60交易日，亿元',d.funds.map(s=>{let v=0;return {name:s.name,rows:s.navDaily.map(r=>[r[0],v+=r[3]])};}),'ETF.run份额与净值估算')
 +chart('核心A股大单成交净额','近60交易日累计，亿元', ['002371','688008','603986','688981'].map(get).map(s=>{let v=0;return {name:s.name,rows:s.flow.rows.map(r=>[r[0],v+=r[1]])};}),'东方财富大单与超大单分类代理');
const valCharts=d.valuationWindows.map(w=>{const selected=d.valuations.filter(r=>r[0]>=w.start);const rows=[selected[0], ...new Map(selected.slice(1).map(r=>[r[0].slice(0,7),r])).values()];return chart('近'+w.years+'年板块PB', '等权PB，倍', [{name:'H30184等权PB',rows:rows.map(r=>[r[0],r[3]])},...w.pb.bands.map((b,i)=>({name:[20,50,80][i]+'分位 '+f(b)+'倍',rows:rows.map(r=>[r[0],b])}))],'ETF.run，按月末抽样绘图，最新月取11月27日，参考线用全部日样本');}).join('');
const valTable=table(['窗口','起始日期','日样本','PB／分位','PB P20 / P50 / P80','PE／分位','PE P20 / P50 / P80'],d.valuationWindows.map(w=>[w.years+'年',w.start,w.n,f(w.pb.current)+' / '+f(w.pb.pct)+'%',nums(w.pb.bands),f(w.pe.current)+' / '+f(w.pe.pct)+'%',nums(w.pe.bands)]));
const correlationTable=table(['窗口','完整月末数','水平 r（PE / PB）','月度变化 r（PE / PB）','未来6月 ρ（PE / PB）'],d.valuationWindows.map(w=>[w.years+'年',w.m, ...['level','change','forward'].map(k=>nums(w.correlationRows.map(r=>r[k]),3))]));
const companyTable=table(['A股','环节','收盘 元','总股本隐含市值 亿','PE／扣非PE','PB','2026年前三季营收／同比','归母／扣非 亿','归母同比','毛利／归母净利率','ROE','经营现金流／上年同期 亿'],d.companies.map(x=>[x.name+' '+x.code,x.segment,f(x.close),f(x.cap,0),nums([x.pe,x.corePe],1),f(x.pb),f(x.sales,1)+' / '+f(x.salesYoy,1)+'%',nums([x.profit,x.core],1),f(x.profitYoy,1)+'%',nums([x.gross,x.net],1)+'%',f(x.roe,1)+'%',nums([x.cash,x.cashPrior],1)]));
const marketTable=table(['标的','收盘','5 / 20 / 60日 %','MA20 / MA60','当日／20日日均成交 亿'],[index,bench,...main].map(x=>[x.name,f(x.close,x.nav?3:2),nums(x.ret),nums(x.ma,x.nav?3:2),nums([x.amount,x.avgAmount])]));
const flowTable=table(['标的','大单净额 5 / 20 / 60日 亿','ETF净份额 5 / 20 / 60日 亿份','ETF净申赎估算 5 / 20 / 60日 亿','ETF当日净申赎估算 亿'],main.map(x=>[x.name,nums(x.flow.net),x.nav?nums(x.unit):'—',x.nav?nums(x.net):'—',x.nav?f(x.latestNet):'—']));
const fundTable=table(['产品／交易所','跟踪指数','收盘／净值','折溢价','估算规模 亿','20日日均成交 亿','管理／托管','研究用途'],d.funds.map((s,i)=>[s.code+' '+s.name+'（'+(i?'深交所':'上交所')+'）',s.index,nums([s.close,s.nav],4),f(s.discount)+'%',f(s.assets),f(s.avgAmount),'0.50% / 0.10%',['全链核心工具','宽基芯片替代工具','前道设备材料卫星工具'][i]]));
const strategies=[
  {code:'002371',lo:478,hi:490,stop:452,t1:558,t2:605,reason:'前收479.44与近20日低点472附近；目标对应均线修复和前高区域。'},
  {code:'688008',lo:124,hi:132,stop:117,t1:157,t2:175,reason:'近20日低点123；目标参考箱体中上部与60日线。'},
  {code:'512480',lo:.695,hi:.715,stop:.665,t1:.82,t2:.875,reason:'11/27跳升起点及近20日低点0.688；目标参考近20日上沿和60日线。'},
  {code:'159516',lo:.445,hi:.465,stop:.421,t1:.54,t2:.585,reason:'11/27起涨区及前低0.431；目标观察箱体与60日线。'}
];
function plan(p){
  const s=get(p.code),c=s.nav?.002:.003;
  const rr=(e,t)=>(t/e-1-c)/(1-p.stop/e+c);
  const e=(p.lo+p.hi)/2, px=v=>f(v,s.nav?3:2);
  return [p.code+' '+s.name,px(s.close),px(p.lo)+'–'+px(p.hi),px(p.stop),px(p.t1)+' / '+px(p.t2),nums([p.t1/e-1-c,p.t2/e-1-c].map(x=>100*x))+'%',f(100*(1-p.stop/e+c))+'%',nums([rr(e,p.t1),rr(e,p.t2)]),[p.lo,p.hi].map(x=>nums([rr(x,p.t1),rr(x,p.t2)])).join(' ｜ '),px((p.t1+2*p.stop)/(3*(1+c))),p.reason];
}
const planTable=table(['标的','参考收盘','入场观察区','止损','两级止盈','中点净收益','计划损失','中点盈亏比','下沿 ｜ 上沿盈亏比','首目标2倍的理论最高入场','价格依据'],strategies.map(plan));
const scenarios=[
 ['北方华创','002371',[6,8,10,52,64,72]],
 ['澜起科技','688008',[2.5,3.5,4.5,30,42,48]],
 ['兆易创新','603986',[6,9,13,16,22,25]],
 ['长电科技','600584',[1.05,1.45,1.85,26,34,38]]
];
const scenarioTable=table(['公司','悲观／基准／乐观EPS','情景PE','情景价格','较11/27价格回报','主观概率加权回报'],scenarios.map(([name,code,[a,b,c,x,y,z]])=>{const prices=[a*x,b*y,c*z],ret=prices.map(p=>100*(p/get(code).close-1));return [name,nums([a,b,c]),nums([x,y,z],0),nums(prices),nums(ret)+'%',f(ret[0]*.25+ret[1]*.5+ret[2]*.25)+'%'];}));
const template=fs.readFileSync(path.join(dir,'hk-connect-nonbank-2026-11.html'),'utf8');
const head=template.slice(0,template.indexOf('<main class="research">')).replace(/<title>.*?<\/title>/,'<title>国产半导体产业链深度研究 · 2026-11-30</title>').replace(/<meta name="description" content="[^"]*">/,'<meta name="description" content="国产半导体产业链、A股及ETF、历史估值和成熟市场比较">');
const expansion=fs.readFileSync(path.join(__dirname,"china-semiconductor-expansion.html"),"utf8");
const fragments={expansion,companyTable,marketTable,flowTable,fundTable,valTable,correlationTable,valCharts,sectorCharts,planTable,scenarioTable,dataName};
const body=fs.readFileSync(path.join(__dirname,'china-semiconductor-report.html'),'utf8').replace(/\{\{(\w+)\}\}/g,(_,key)=>{if(!(key in fragments))throw Error(key);return fragments[key];});
fs.writeFileSync(path.join(dir,'china-semiconductor-2026-11.html'),head+body);
