import json
from pathlib import Path
from statistics import mean
d='2026-12-01'
s='2026-11-30'
p=Path('reports/2026')
title='财经策略日报｜12月1日：科技延续反弹，关注过热与兑现'
cutoff='北京时间2026-12-01 07:45，覆盖此前24小时；行情基准11月30日。'
summary='科技反弹延续，广发、曙光、沪电仅作观察，主动仓位0；取消期货部分。'
def data(code,kind):
    if kind=='funds':
        f=p/f'{d}-{code}-eastmoney-funds.json'
        if not f.exists():return []
        raw=json.loads(f.read_text(encoding='utf8'))
        return [r.split(',') for r in (raw.get('data') or {}).get('klines',[]) if r[:10]<=s]
    sym=('sh' if code.startswith('6') else 'sz')+code
    raw=json.loads((p/f'{d}-{sym}-fallback.json').read_text(encoding='utf8'))['data'][sym]
    a=raw.get('qfqday') or raw.get('day')
    return [[x[0],x[1],x[2],x[3],x[4],x[5]] for x in a if x[0]<=s]
rows=[]
for code,name in [('000776','广发证券'),('603019','中科曙光'),('002463','沪电股份')]:
    a=data(code,'kline')
    f=data(code,'funds')
    x=a[-1]
    assert x[0]==s and len(a)>=15
    atr=mean(max(float(j[3])-float(j[4]),abs(float(j[3])-float(i[2])),abs(float(j[4])-float(i[2]))) for i,j in zip(a[-15:-1],a[-14:]))
    low=min(a[-5:],key=lambda j:float(j[4]))
    high=max(a[-5:],key=lambda j:float(j[3]))
    flow=f'{float(f[-1][1])/1e8:+.2f}亿' if f and f[-1][0]==s else '待核'
    rows.append(f'|{name} {code}|{x[2]} / {(float(x[2])/float(a[-2][2])-1)*100:+.2f}%|{x[5]}手 / 待核|待核 / {float(x[5])/mean(float(j[5]) for j in a[-6:-1]):.2f}×|{atr:.2f}|{flow}|{low[0][5:]}低{low[4]} / {high[0][5:]}高{high[3]}|')
plan_rows=[]
calculations=[]
for code,name in [('000776','广发证券'),('603019','中科曙光'),('002463','沪电股份')]:
    a=data(code,'kline')
    x=a[-1]
    low,high=float(x[4]),float(x[3])
    lo=round(low+0.40*(high-low),2)
    hi=round(low+0.55*(high-low),2)
    unique_levels={float(j[3]):j[0] for j in a[-20:] if float(j[3])>hi}
    levels=sorted(unique_levels.items())[:2]
    if len(levels)<2:
        plan_rows.append(name+'：最近20日未取得区间上方两档不同历史高点，目标与盈亏比不计算，不触发买单。')
        continue
    targets=[round(v-0.01,2) for v,_ in levels]
    plan_rows.append(f'**{name}**，11/30纸面区间{lo:.2f}–{hi:.2f}，参考失效{low:.2f}。首档{targets[0]:.2f}（{levels[0][1]}高{levels[0][0]:.2f}前），二档{targets[1]:.2f}（{levels[1][1]}高{levels[1][0]:.2f}前）。')
    plan_rows.append('|基准|风险/风险率|首档空间/毛比/净比|二档空间/毛比/净比|加权毛比/净比|首/二档二元门槛|\n|---|---|---|---|---|---|')
    for label,buy in [('中值',(lo+hi)/2),('上沿',hi)]:
        risk=buy-low
        fee=buy*.002
        gain=[v-buy for v in targets]
        net=[(v-fee)/(risk+fee) for v in gain]
        weighted=mean(gain)
        plan_rows.append(f'|{label} {buy:.3f}|{risk:.3f}/{risk/buy:.2%}|{gain[0]/buy:.2%}/{gain[0]/risk:.2f}:1/{net[0]:.2f}:1|{gain[1]/buy:.2%}/{gain[1]/risk:.2f}:1/{net[1]:.2f}:1|{weighted/risk:.2f}:1/{(weighted-fee)/(risk+fee):.2f}:1|{(risk+fee)/(targets[0]-low):.2%}/{(risk+fee)/(targets[1]-low):.2%}|')
        calculations.append(dict(code=code,base=buy,stop=low,targets=targets,risk=risk,fee=fee,net_rr=net))
    plan_rows.append('')
(p/f'{d}-trade-calculations.json').write_text(json.dumps(calculations,ensure_ascii=False,indent=2),encoding='utf8')
body='''## 01｜今日结论

科技价格修复延续，但连涨与订单兑现不能划等号。主动仓位0；广发、中科曙光、沪电为观察名单，无已激活买单。按用户要求删除股指期货部分。

## 02｜昨日全球市场

11/30收盘：上证3674.49（+1.89%）、深成11153.74（+3.14%）、创业板2542.18（+4.02%），腾讯完整日线。恒指22902.43（+0.92%）、日经60070.75（+2.32%）、KOSPI5221.17（+6.21%），金投汇总。恒科精确值待核。

美国：AP确认科技领涨、纳指约+1.4%、道指约+0.1%；二级日线汇总纳指24479.21（+1.45%）、道指50823.73（+0.10%）、标普7344.73（+0.65%）。标普精确收盘在不同汇总间有差异，待官方原表复核，不以该微小差异生成信号。

## 03｜资产温度计

美债2Y/10Y、DXY、USD/CNY、黄金、WTI/Brent、VIX、BTC：本次截止前最新同口径报价未完整核实，全部明确为缺口；不沿用11/27数值冒充11/30数据。因此宏观流动性与商品交叉验证不足，降低交易等级。

## 04｜核心市场主线

海外科技反弹与国内算力硬件上涨方向一致，A股创业板强于上证；这验证风险偏好，尚未验证新增订单和利润。融资保证金下限80%规则11/30生效，来自交易所此前公告；政策空间不等于实际资金流入。利率、商品和公司业绩交叉证据缺失，不能给高置信度买入。

## 05｜受益板块

算力硬件：中低置信度观察。催化为海外科技延续反弹，AP提及博通、美光推动纳指；国内曙光+4.84%、沪电+7.51%验证价格方向。服务器资本开支→设备与互连订单→交付与产品结构→季度利润，传导需数月。连续上涨已部分计价；风险为客户支出缩减、毛利承压。今天验证行业广度、客户公告及同刻量，缺海外行业量仓不列确定性第一买入方向。

证券：中低观察。融资规则生效→潜在交易及信用需求→手续费和利息收入，需数周持续验证；广发+2.44%、中金+1.99%、中信仅+0.34%显示分化，海外宽基上涨只是情绪验证。缺海外券商指数和融资余额变化，不能确认新增流入。反向风险为缩量和投资损失，今天看行业成交额、广度及融资实际使用。

板块估值与历史分位：证券PB/可持续ROE、硬件正常化利润与自由现金流为待核口径；缺成份权重、财务与3/5/10年序列，当前估值及历史分位不计算，不将涨幅当估值。

## 06｜风险板块

高波动科技追价：中等交易风险。国内多只硬件样本再涨约10%，海外科技向上支持方向，但缺利润上修，估值与交付存在时间错配。短期已计价较多，若同刻量不足而冲高回落需降级；客户订单确认可缓解。

银行相对收益：中低。农行−2.16%、招行−1.39%、工行−1.10%与成长走强背离，可能是风格轮动，不等于新增信用损失。海外银行与资金证据缺失，时间窗数日，市场转弱可能恢复防御需求。

## 07｜A股主板重点标的

按11/30完整日线重新比较22只主板样本。退出上一期中信与恒瑞（分别+0.34%、+0.27%，落后指数）、三花（+8.36%，连续大涨不追）。广发与曙光本轮入池第1期，沪电重新入池第1期，只作观察，不称全市场最高确定性。交易状态、非ST及停复牌仍须开盘前核验。光纤两只样本涨停不因换股追买。

|标的|收盘/涨幅|成交量/额|换手/前5日均量倍数|ATR14 元|主力估计净额|最近5日参考低/高（元）|
|---|---|---|---|---|---|---|
{ROWS}

广发证券000776：综合证券服务商，处于融资与资产交易服务环节；业务活跃经手续费、自营损益传到季度利润。PB与ROE及资本质量待核，市场回撤为风险。量价见表，+2.44%强于上证，资金缺失则不升级；定位中低置信度观察。

中科曙光603019：服务器及计算基础设施供应商，处于算力设备中游；客户采购、交付和费用决定季度盈利，不能将行业热度直接计为收入。正常化盈利、应收及存货估值待核；涨4.84%强于指数但前期波动大，定位低置信度观察。

沪电股份002463：高阶PCB制造商，互连环节订单经排产和产品结构影响季度毛利，客户集中、扩产与成本构成风险。估值和新增订单待核，涨7.51%延续前日上涨，定位低置信度观察，不追价。

量比剔除当日，按此前5个完整交易日均量；ATR14用TR简单平均。成交额、换手及当日资金缺项如实标记。历史高低仅为价格参考，不自动等同有效支撑压力。

## 08｜交易策略

无已激活买单。下列为不触发的纸面复核情景：11/30振幅40%–55%作为假设回撤区间，当日低点为假设失效参考，最近20日上方两档不同历史高点前0.01元作计算目标；不是确认买点或预测，可能低于当前收盘。两档模拟退出各50%。

{PLANS}

R=B−S，风险率R/B，空间=(T−B)/B，毛比=(T−B)/R；费滑点假设C=0.002B，净比=(T−B−C)/(R+C)，加权用两目标均价；二元完全退出门槛=(R+C)/(T−S)，不是预测胜率，超过100%表示模型不经济，不替代分批路径回测。脚本复算。实际佣金最低收费与滑点另受规模影响。

三股分批买入仓位0、实际持有期未激活。未核最近真实压力前上沿净比≥2及同刻量，不执行。小幅高开等核验，明显高开近参考高位取消复核，极端高开跳过。逻辑失效分别为证券活跃度回落、设备订单与回款恶化、PCB客户需求转弱。当前参考低点不是可执行硬止损，升级前须重新核技术依据。T+1及跳空可能使实际损失超过模型。

## 09｜今日情景推演

若科技广度、客户信息及同刻量共振，重新评估；若只有高位股冲高而行业缩量，继续观察；若海外科技转弱或利率压力重现，降低等级。均不赋预测概率。

## 10｜今日交易清单

主动交易无。广发、曙光、沪电同序观察；不参与涨停追价及缺数据买单，后两者有同一资本开支风险。

## 11｜开盘后验证

9:45、10:00与前5日同刻累计量比较，分钟数据仍待取得，不用早盘量除全天均量。核公司公告、停复牌和行业广度；资金数据未齐不称净流入确认。

## 12｜市场叙事追踪

融资规则生效是否带来持续交易增长；科技价格反弹是否转成客户订单、毛利与回款。分别检验政策、价格、利润，不混为同一事实。

## 13｜30秒速读版

科技反弹延续但不追高；重筛广发、曙光、沪电为观察。宏观、资金及业绩证据不足，主动仓位0。期货部分已取消。

## 昨日推荐复盘

11/30中信+0.34%、恒瑞+0.27%、三花+8.36%，为个股前复权收盘变化。上期未激活买单，无统一实际成交，不计算策略收益；本期均退出观察名单。

## 数据与信息来源

[AP收盘](https://apnews.com/article/01d37d1c7da807972b4c6e288369340b)、[亚太汇总](https://m.cngold.org/stock/xw10913096.html)、[美股汇总](https://portfolio-terminal.com/markets/stock-market-close/november-30-2026)、[上交所融资规则](https://www.sse.com.cn/aboutus/mediacenter/hotandd/c/c_20261122_10838649.shtml)、[腾讯](https://gu.qq.com/)。11/30日线原始数据按12/1归档。

## 数据边界

原信息截止12/1 07:45。最新宏观、资金、估值、公司公告与盘中同刻量未完整核实，不能据此执行买入。筛选限22只样本；缺失不填零，不沿用旧数据冒充当日。
'''.replace('{PLANS}','\n'.join(plan_rows)).replace('{ROWS}','\n'.join(rows)).replace('{DIGEST}',summary)
assert [line[3:5] for line in body.splitlines() if line.startswith('## ')][:13]==[f'{i:02}' for i in range(1,14)]
(p/f'{d}.md').write_text(f'# {title}\n\n{cutoff}\n\n{body}',encoding='utf8')
Path(f'finance/daily/data/{d}.json').write_text(json.dumps(dict(date=d,edition='每日财经',title=title,summary=summary,digest=summary,cutoff=cutoff,body=body),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with Path('reports/publish_log.md').open('a',encoding='utf8') as f:
    f.write(f'\n- {d}：盘前补刊，三股条件观察，零主动交易。https://lucky-xing.github.io/finance/daily/{d}.html\n')
