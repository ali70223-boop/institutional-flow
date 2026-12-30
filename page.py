"""把抓到的資料寫成頁面（README.md 和 chart.svg）。用法：python3 page.py"""
import json, os
import datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
f = lambda x, d=1: ("+" if x > 0 else "−" if x < 0 else "") + f"{abs(x):,.{d}f}"
esc = lambda s: str(s).replace("|", "/").replace("<", "&lt;")

T = json.load(open(f"{HERE}/tw.json", encoding="utf-8")); t_tw = T["fetched_at"]
mk = [{"date": d, **v} for d, v in sorted(T["market"].items())]; last = mk[-1]
usp = f"{HERE}/us.json"; us = json.load(open(usp, encoding="utf-8")) if os.path.exists(usp) else None
N5 = min(5, len(mk)); S5 = f"近 {N5} 日"   # 剛開始累積時不足 5 天
acc = {}   # 每檔股票最新一日和近 5 日的估計金額
for d, s in T["stocks"].items():
    for c, (n, fo, tr) in s.items():
        x = acc.setdefault(c, dict(code=c, name=n, foreign_1d=0, trust_1d=0, foreign_5d=0, trust_5d=0))
        x["foreign_5d"] += fo; x["trust_5d"] += tr
        if d == last["date"]: x["foreign_1d"], x["trust_1d"] = fo, tr
st = list(acc.values())

def chart():
    W, H, L, T, PH = 720, 640, 60, 34, 170; o = []
    for n, (k, name) in enumerate((("total", "上櫃三大法人合計"), ("foreign", "外資"), ("trust", "投信"))):
        v = [r[k] for r in mk]; hi, lo = max(0, *v), min(0, *v); y0 = n * 210 + T; s = min((W - L - 10) / len(v), 60)
        y = lambda x: y0 + (hi - x) / ((hi - lo) or 1) * (PH - 24)
        o.append(f'<text x="8" y="{y0-12}" class="h">{name}，每日買賣超（億元）</text>')
        for q in {hi, 0, lo}:
            o.append(f'<line x1="{L}" x2="{W-10}" y1="{y(q):.1f}" y2="{y(q):.1f}" stroke="{"#777" if q == 0 else "#ddd"}"/><text x="{L-8}" y="{y(q)+4:.1f}" text-anchor="end">{q:,.0f}</text>')
        for i, x in enumerate(v):
            a, b = y(max(x, 0)), y(min(x, 0))
            o.append(f'<rect x="{L+i*s+s*.18:.1f}" y="{a:.1f}" width="{s*.64:.1f}" height="{max(1, b-a):.1f}" rx="2" fill="{"#c8322b" if x >= 0 else "#13795b"}"/>')
            if (len(v) - 1 - i) % 4 == 0:
                o.append(f'<text x="{L+i*s+s/2:.1f}" y="{y0+PH-4}" text-anchor="middle">{mk[i]["date"][5:].replace("-", "/")}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><style>text{{font:14px sans-serif;fill:#555}}.h{{font-size:17px;font-weight:600;fill:#1d1d1b}}</style>'
            f'<rect width="{W}" height="{H}" fill="#fff"/>{"".join(o)}</svg>')
open(f"{HERE}/chart.svg", "w", encoding="utf-8").write(chart())

w = lambda k: ("買超" if last[k] >= 0 else "賣超") + f" {abs(last[k]):,.1f} 億"
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
M = ["# 機構資金流向看板\n**[打開互動版網頁](https://ali70223-boop.github.io/institutional-flow/)**\n\n", f"**{last['date']}：上櫃股票三大法人合計{w('total')}，外資{w('foreign')}，投信{w('trust')}。**\n",
     f"台股資料日期 {last['date']}，抓取時間 {dt.datetime.fromisoformat(t_tw):%Y-%m-%d %H:%M}（台北）。法人買賣是收盤後才公布，不是盤中即時資料，晚上也可能小幅修正。平日晚間自動更新。\n\n> 僅供參考，不是投資建議。資料可能有誤或延遲，請以官方公布為準。\n",
     f"## 台股上櫃：三大法人買賣超\n\n買賣超是「買進減賣出」，單位億元。只含上櫃股票，不含台積電等上市股票。紅色是買超，綠色是賣超。\n\n| | 最新一日 | {S5} |\n| --- | ---: | ---: |"]
for k, n in (("total", "合計"), ("foreign", "外資"), ("trust", "投信"), ("dealer", "自營商")):
    M.append(f"| {n} | {f(last[k])} | {f(sum(r[k] for r in mk[-5:]))} |")
M.append(f"\n![近 {len(mk)} 個交易日的上櫃三大法人買賣超](chart.svg)\n\n## 上櫃個股排行（估計金額，億元）\n\n官方只公布股數，金額用「股數 × 收盤價」估算。不含 ETF。")
def rank(k, title, open_=False):
    r = sorted(st, key=lambda x: -x[k]); a, b = [x for x in r[:10] if x[k] > 0], [x for x in r[:-11:-1] if x[k] < 0]
    c = lambda l, i: f"{esc(l[i]['name'])} {l[i]['code']} | {f(l[i][k])}" if i < len(l) else " | "
    M.append(f"\n<details{' open' if open_ else ''}><summary><b>{title}</b></summary>\n\n| 買超 | 億元 | 賣超 | 億元 |\n| --- | ---: | --- | ---: |")
    M.extend(f"| {c(a, i)} | {c(b, i)} |" for i in range(max(len(a), len(b)))); M.append("\n</details>")
rank("foreign_1d", "外資，最新一日", True); rank("trust_1d", "投信，最新一日", True); 
if N5 > 1: rank("foreign_5d", "外資，" + S5); rank("trust_5d", "投信，" + S5)
if us:
    d = max(m["report_date"] for m in us["managers"]); fd = max(m["filed_date"] for m in us["managers"])
    M.append(f"\n## 美股：大型機構季報持股\n\n**這是 {d} 的持股，{fd} 前公布，機構之後可能已經買賣。** 每季更新一次，季底後最多 45 天才申報。只含在美國掛牌的多頭持股，不含放空和選擇權。金額單位億美元，變動用「股數變化 × 季底股價」估算。")
    M.append("\n### 各機構")
    for m in us["managers"]:
        n = m["manager"]
        M.append(f"\n<details><summary><b>{n}</b>，{m['total_usd_bn']*10:,.0f} 億美元</summary>\n\n資料日期 {m['report_date']}\n\n| 持股前 10 名 | 占比 |\n| --- | ---: |")
        M.extend(f"| {esc(p['issuer'])} | {p['weight']:.1f}% |" for p in us["hold"][n])
        M.append("\n| 當季變動最大 | 動作 | 億美元 |\n| --- | --- | ---: |"); M.extend(f"| {esc(p['issuer'])} | {p['action']} | {f(p['est_change_m']/100)} |" for p in us["chg"][n]); M.append("\n</details>")
M.append("\n---\n法人買超不等於股價會漲。這裡只說明錢已經去了哪裡，不是買賣建議。\n\n資料來源：[證券櫃檯買賣中心 OpenAPI](https://www.tpex.org.tw/openapi/)、[美國證管會 EDGAR](https://www.sec.gov/edgar)。排行金額和持股變動為自行估算，非官方數字。")
open(f"{HERE}/README.md", "w", encoding="utf-8").write("\n".join(M) + "\n"); print("完成", last["date"], now)
