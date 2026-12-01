from pathlib import Path
from html import escape
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
out = root / "finance/sectors/xiaohongshu/china-semiconductor-20261130"
out.mkdir(parents=True, exist_ok=True)
fonts = Path("C:/Windows/Fonts")
def font(size, bold=False):
    return ImageFont.truetype(str(fonts / ("msyhbd.ttc" if bold else "msyh.ttc")), size)

pages = [
    ("国产半导体", "产业扩张，股价急涨", [("设备与材料","跟踪客户验收、复购和回款"),("服务器互连","跟踪订单交付和扣非利润"),("市场策略","11月27日大涨后等回踩与资金确认")]),
    ("景气有分化", "集成电路产量 +21.9%", [("国内供给","10月产量532亿块，前10月累计同比+23.0%"),("终端分化","10月智能手机产量同比−28.9%"),("代工样本","中芯Q3利用率97.3%，Q4毛利率指引26%–28%")]),
    ("产业链怎么选", "前道设备材料优先看", [("设备与材料","国产份额提升要经过产线验证、验收与回款"),("服务器互连","带宽和DDR5换代增加需求，核对出货与扣非利润"),("封测与代工","跟踪高端产能利用率、折旧与资本回报")]),
    ("估值到底贵不贵", "等权PB 5.51倍", [("历史分位","近10／5／3年分别为57.9%／54.2%／55.1%"),("另一个信号","等权PE 60.03倍，近3年仅4.8分位，需核验利润周期"),("成熟市场","11/25 A股PE 53.16倍、PB 4.86倍；SOXX为32.40倍、7.41倍，组合口径不同")]),
    ("两条个股线索", "用扣非和现金流验证", [("北方华创","11/27收527.38元，TTM PE约66倍；前三季经营现金流55.91亿元"),("澜起科技","11/27收144.50元，TTM PE约46倍、扣非约61倍；前三季经营现金28.98亿元"),("兆易创新","TTM PE约13倍。若EPS回到6–9元，正常化PE约24–36倍")]),
    ("ETF高折价怎么看", "净值与场内价格同看", [("512480全链","收0.766元，NAV 0.8040，折价4.73%"),("159516设备材料","收0.505元，NAV 0.5384，折价6.20%"),("资金与盘口","三只样本当日净赎回估算约30.63亿元。涨幅上限会延迟部分价格发现")]),
    ("扩产受益有先后", "厂务设备先拿订单", [("建设与验收","厂务按项目进度确认，主机看装机、验证与回款"),("投片后再复购","硅片、靶材、特气和抛光液随有效投片消耗"),("新增观察样本","11/30亚翔约15.8倍扣非PE，华海清科约110.4倍，盈利和现金流需要分别验证")]),
    ("等待哪些条件", "入场前重算盈亏比", [("全链512480","条件观察0.695–0.715，止损0.665，两级目标0.820／0.875"),("设备159516","条件观察0.445–0.465，止损0.421，两级目标0.540／0.585"),("确认信号","首目标净盈亏比至少2，同时验证趋势、最新IOPV与申赎。价格截至11/27")]),
]
bg, panel, ink, accent, muted = "#101e35", "#1b304b", "#f6f9ff", "#80efdc", "#bdcce0"
def wrapped(draw, value, face, width):
    lines, line = [], ""
    for char in value:
        if draw.textlength(line+char,font=face)>width:
            lines.append(line)
            line=char
        else:
            line+=char
    return lines+[line]

files=[]
for i,(section,title,cards) in enumerate(pages,1):
    img=Image.new("RGB",(1080,1440),bg)
    draw=ImageDraw.Draw(img)
    draw.rectangle((72,81,204,89),fill=accent)
    draw.text((72,116),section,font=font(47,True),fill=accent)
    draw.text((72,230),title,font=font(69,True),fill=ink)
    for j,(label,body) in enumerate(cards):
        top=400+280*j
        draw.rounded_rectangle((72,top,1008,top+247),radius=28,fill=panel)
        draw.text((105,top+25),label,font=font(37,True),fill=accent)
        lines=wrapped(draw,body,font(40),863)
        if len(lines)>3:
            raise ValueError((section,label,lines))
        for k,line in enumerate(lines):
            draw.text((105,top+90+k*51),line,font=font(40),fill=ink)
    draw.text((72,1314),"行情基准 11/27 · 扩产专题个股 11/30",font=font(27),fill=muted)
    draw.text((948,1310),f"{i:02d}",font=font(34,True),fill=accent)
    name=f"{i:02d}.png"
    img.save(out/name,optimize=True)
    files.append(name)

full="https://lucky-xing.github.io/finance/sectors/china-semiconductor-2026-11.html"
title="国产半导体：板块急涨之后，先看这三组数据"
post="""11月27日中证全指半导体涨15.29%，三只ETF合计却净赎回约30.63亿元（份额和净值估算）。指数仍低于60日均线，先等回踩和份额趋势确认。

产业在扩张，但分化明显。10月国内集成电路产量同比+21.9%，同期智能手机产量−28.9%。前道设备材料与服务器互连优先跟踪。设备看验收、复购和回款，互连看交付、扣非利润与现金。

板块等权PB为5.51倍，近10／5／3年分位57.9%／54.2%／55.1%。60.03倍PE在近3年处于4.8分位，仍要核验当期盈利的可持续性。11月25日A股样本比SOXX的PE高、PB低，成分和计算口径有差异。

个股看北方华创的设备兑现和澜起的互连订单。全链ETF看512480，设备材料看159516。大幅折价日要核对最新IOPV和盘口。条件交易先重算止损与首目标盈亏比，至少2才进入观察范围。

扩产专题把受益分为两段。厂务与设备先拿订单，材料与测试等待实际投片。亚翔估值与现金兑现相对靠前，仍需观察海外大项目接续。专题个股行情截至11月30日，原板块行情截至11月27日。全文及数据："""+full+"""

#国产半导体 #国产替代 #芯片ETF #半导体设备 #估值 #A股行业研究"""
(out/"post.txt").write_text(title+"\n\n"+post,encoding="utf-8")
notes="标题备选\n"+title+"\n国产半导体估值实测：为什么PB和PE给出不同信号\n\n轮播文案\n"
notes+="\n\n".join(f"{j:02d} {s} | {t}\n"+"\n".join(f"{k} — {v}" for k,v in cs) for j,(s,t,cs) in enumerate(pages,1))
(out/"carousel-copy.txt").write_text(notes,encoding="utf-8")
with ZipFile(out/"china-semiconductor-carousel.zip","w",ZIP_DEFLATED) as archive:
    for name in [*files,"post.txt","carousel-copy.txt"]:
        archive.write(out/name,name)
gallery="".join(f'<a href="{name}"><img src="{name}" width="1080" height="1440" alt="{escape(pages[i][0])}" loading="lazy"></a>' for i,name in enumerate(files))
(out/"index.html").write_text(f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>国产半导体图文 · Lighting Future</title><style>body{{max-width:1080px;margin:32px auto;padding:0 16px;background:#101e35;color:#f6f9ff;font:16px/1.7 system-ui}}a{{color:#80efdc}}.pictures{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}img{{width:100%;height:auto;border-radius:12px;display:block}}textarea{{width:100%;min-height:360px;box-sizing:border-box;padding:14px;font:inherit}}button{{padding:8px 14px}}</style><h1>国产半导体图文</h1><p><a href="../../china-semiconductor-2026-11.html">查看完整报告</a> · <a href="china-semiconductor-carousel.zip" download>下载8张图与文案</a> · <a href="carousel-copy.txt">标题与轮播文案</a></p><p>点击图片查看原尺寸。</p><div class="pictures">{gallery}</div><h2>发布文案</h2><p><button onclick="navigator.clipboard.writeText(document.querySelector('textarea').value).then(()=>this.textContent='已复制')">复制正文</button> · <a href="post.txt">下载文案</a></p><textarea readonly>{escape(title+chr(10)+chr(10)+post)}</textarea></html>""",encoding="utf-8")
