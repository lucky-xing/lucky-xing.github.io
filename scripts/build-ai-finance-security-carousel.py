from pathlib import Path
from html import escape
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
out = root / "finance/sectors/xiaohongshu/ai-finance-security-20261206"
out.mkdir(parents=True, exist_ok=True)
fonts = Path("C:/Windows/Fonts")
def font(size, bold=False):
    return ImageFont.truetype(str(fonts / ("msyhbd.ttc" if bold else "msyh.ttc")), size)

pages = [
 ("AI安全研究","金融AI怎样过准入", [("安全治理","模型登记、数据权限、运行审计"),("付费场景","支付反欺诈、安全平台增购"),("研究结论","等生产验收、续签和实际回款")]),
 ("预算从哪里来","三类产品，三套预算", [("保护AI","安全和平台团队购买准入、运行管控"),("AI辅助安全","已有安全平台增购，验证效率和误报"),("金融AI风控","风险和合规部门验证损失与复核成本")]),
 ("五家A股观察","用扣非和现金交叉验证", [("深信服","前三季营收同比增32.3%，含服务器涨价影响"),("恒生电子","TTM PE约30倍，前三季扣非4.95亿元、经营现金−7.51亿元"),("宇信科技","TTM PE约20倍，前三季营收同比下降11.2%")]),
 ("ETF只是间接暴露","金融科技与软件对照", [("159851","收0.576元，折价约0.21%，覆盖整个金融科技主题"),("159852","收0.637元，折价约0.05%，覆盖广义软件"),("资金信号","成交放大需结合份额和净申购确认")]),
 ("怎样跟踪兑现","从试点到付费复购", [("生产准入","看付费合同、模型覆盖和审批留痕"),("风险指标","看实际损失率、误报和复核成本"),("估值纪律","纯主题历史分位缺失，参考正常化利润及现金")]),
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
    draw.text((72,1314),"行情截至 2026-12-04 · 板块研究",font=font(27),fill=muted)
    draw.text((948,1310),f"{i:02d}",font=font(34,True),fill=accent)
    name=f"{i:02d}.png"
    img.save(out/name,optimize=True)
    files.append(name)

full="https://lucky-xing.github.io/finance/sectors/ai-finance-security-2026-12.html"
title="AI安全与金融AI安全：什么场景能付费？"
post="""AI安全有三类需求：保护模型和数据、AI辅助安全运营、金融AI反欺诈与治理。金融监管要求加强模型全生命周期管理，付费增量还要看独立预算、生产部署和验收回款。

A股观察恒生电子、深信服和宇信科技。集团营收包含其他业务，估值看正常化盈利和现金。159851与159852分别代理金融科技和软件风格，不能据此推算主题收入。行情截至2026年12月4日。

全文与图表："""+full+"""

#AI安全 #金融科技 #模型治理 #反欺诈 #行业研究"""
(out/"post.txt").write_text(title+"\n\n"+post,encoding="utf-8")
notes="标题备选\n"+title+"\n金融AI治理：从模型准入到回款\n\n轮播文案\n"
notes+="\n\n".join(f"{j:02d} {s} | {t}\n"+"\n".join(f"{k} — {v}" for k,v in cs) for j,(s,t,cs) in enumerate(pages,1))
(out/"carousel-copy.txt").write_text(notes,encoding="utf-8")
with ZipFile(out/"ai-finance-security.zip","w",ZIP_DEFLATED) as archive:
    for name in [*files,"post.txt","carousel-copy.txt"]:
        archive.write(out/name,name)
gallery="".join(f'<a href="{name}"><img src="{name}" width="1080" height="1440" alt="{escape(pages[i][0])}" loading="lazy"></a>' for i,name in enumerate(files))
(out/"index.html").write_text(f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI安全与金融AI安全图文 · Lighting Future</title><style>body{{max-width:1080px;margin:32px auto;padding:0 16px;background:#101e35;color:#f6f9ff;font:16px/1.7 system-ui}}a{{color:#80efdc}}.pictures{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}img{{width:100%;height:auto;border-radius:12px;display:block}}textarea{{width:100%;min-height:360px;box-sizing:border-box;padding:14px;font:inherit}}button{{padding:8px 14px}}</style><h1>AI安全与金融AI安全图文</h1><p><a href="../../ai-finance-security-2026-12.html">查看完整报告</a> · <a href="ai-finance-security.zip" download>下载5张图与文案</a> · <a href="carousel-copy.txt">标题与轮播文案</a></p><p>点击图片查看原尺寸。</p><div class="pictures">{gallery}</div><h2>发布文案</h2><p><button onclick="navigator.clipboard.writeText(document.querySelector('textarea').value).then(()=>this.textContent='已复制')">复制正文</button> · <a href="post.txt">下载文案</a></p><textarea readonly>{escape(title+chr(10)+chr(10)+post)}</textarea></html>""",encoding="utf-8")
