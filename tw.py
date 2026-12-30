"""上櫃三大法人：從櫃買中心 OpenAPI 抓最新一日，累積在 tw.json。用法：python3 tw.py"""
import json, os, time, urllib.request
import datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); F = f"{HERE}/tw.json"
def api(n):
    q = urllib.request.Request("https://www.tpex.org.tw/openapi/v1/" + n, headers={"User-Agent": "market-dashboard/1.0"})
    for i in range(3):   # 官方介面有時很慢，最多試三次
        try: return json.load(urllib.request.urlopen(q, timeout=110))
        except OSError:
            if i == 2: raise
            time.sleep(20)
def num(s):
    try: return float(str(s).replace(",", ""))
    except ValueError: return None
day = lambda s: f"{int(s[:-4])+1911}-{s[-4:-2]}-{s[-2:]}"
sm, det, px = api("tpex_3insti_summary"), api("tpex_3insti_daily_trading"), api("tpex_mainboard_quotes")
d = day(sm[0]["Date"])
if {day(r["Date"]) for r in sm + det + px} != {d}: raise SystemExit("三份資料日期不同，稍後再試")
v = {r["Investor"].strip("\u3000 "): num(r["Net"]) for r in sm}
m = dict(foreign=v["外資及陸資(不含自營商)"], trust=v["投信"], dealer=v["自營商合計"], total=v["三大法人合計*"])
if abs(m["foreign"] + m["trust"] + m["dealer"] - m["total"]) > 2: raise SystemExit("加總不符")
close = {r["SecuritiesCompanyCode"]: num(r["Close"]) for r in px}; st = {}
for r in det:
    r = {k.replace(" ", ""): x for k, x in r.items()}; c = r["SecuritiesCompanyCode"]
    if c.startswith("00") or not close.get(c): continue
    f, t = num(r["ForeignInvestorsincludeMainlandAreaInvestors(ForeignDealersexcluded)-Difference"]), num(r["SecuritiesInvestmentTrustCompanies-Difference"])
    if f or t: st[c] = [r["CompanyName"], round(f*close[c]/1e8, 4), round(t*close[c]/1e8, 4)]
o = json.load(open(F, encoding="utf-8")) if os.path.exists(F) else {"market": {}, "stocks": {}}
o["market"][d] = {k: round(x/1e8, 2) for k, x in m.items()}; o["stocks"][d] = st
o["market"] = dict(sorted(o["market"].items())[-20:]); o["stocks"] = dict(sorted(o["stocks"].items())[-5:])
o["fetched_at"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds")
json.dump(o, open(F, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); print(d, o["market"][d], len(st))
