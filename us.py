"""美股 13F 季報持股：從美國證管會抓取，寫成 us.json。用法：SEC_CONTACT=<聯絡方式> python3 us.py <暫存資料夾>"""
import json, sys, time, urllib.request, os
import xml.etree.ElementTree as ET
HERE, CACHE = os.path.dirname(os.path.abspath(__file__)), sys.argv[1]; os.makedirs(CACHE, exist_ok=True)
MANAGERS = [(1067983, "波克夏（巴菲特創立）"), (1350694, "橋水基金"), (1536411, "Duquesne（德魯肯米勒）"),
            (1029160, "索羅斯基金"), (1697748, "ARK（木頭姐）"), (1167483, "老虎環球"), (1656456, "Appaloosa（泰珀）")]

def get(url, raw=False, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": ("market-dashboard/1.0 " + os.environ.get("SEC_CONTACT", "")).strip() if "sec.gov" in url else "market-dashboard/1.0"})
            b = urllib.request.urlopen(r, timeout=40).read()
            return b if raw else json.loads(b)
        except Exception as e:
            err = e; time.sleep(4 * (i + 1))
    raise RuntimeError(f"{url}: {err}")

def fix_unit(h):
    """申報金額應為美元，但有些機構仍以千美元填寫；若多數持股換算股價低於 1 美元，就乘回 1000。"""
    px = sorted(x[2]/x[3] for x in h.values() if x[3])
    if px and px[len(px)//2] < 1:
        for x in h.values(): x[2] *= 1000
    return h

def holdings(cik, acc):
    p = f"{CACHE}/13f-{acc}.json"
    if os.path.exists(p): return json.load(open(p))
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/"
    names = [x["name"] for x in get(base + "index.json")["directory"]["item"]]
    h = {}
    for n in (n for n in names if n.endswith(".xml") and n != "primary_doc.xml"):
        time.sleep(.2); root = ET.fromstring(get(base + n, raw=True))
        for e in root.iter():
            if not e.tag.endswith("}infoTable"): continue
            g = {c.tag.split("}")[1]: (c.text or "").strip() for c in e.iter()}
            if g.get("putCall") or g.get("sshPrnamtType") != "SH": continue   # 只算實際持股，不含選擇權
            x = h.setdefault(g["cusip"].upper(), [g["nameOfIssuer"], g.get("titleOfClass", ""), 0, 0])
            x[2] += float(g["value"]); x[3] += float(g["sshPrnamt"])
    json.dump(h, open(p, "w")); return h

def us():
    pos, summ = [], []
    for cik, zh in MANAGERS:
        j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"); f = j["filings"]["recent"]; time.sleep(.2)
        q = [(f["reportDate"][i], f["filingDate"][i], f["accessionNumber"][i]) for i in range(len(f["form"])) if f["form"][i] == "13F-HR"][:2]
        new, old = fix_unit(holdings(cik, q[0][2])), fix_unit(holdings(cik, q[1][2]))
        tot = sum(x[2] for x in new.values())
        summ.append(dict(manager=zh, report_date=q[0][0], filed_date=q[0][1], prev_date=q[1][0], total_usd_bn=round(tot/1e9, 2), positions=len(new)))
        for c in set(new) | set(old):
            n, o = new.get(c), old.get(c); a = n or o
            sh, so = (n[3] if n else 0), (o[3] if o else 0)
            px = n[2]/n[3] if n and n[3] else (o[2]/o[3] if o and o[3] else 0)
            act = "新買進" if not o else "全部賣出" if not n else "加碼" if sh > so else "減碼" if sh < so else "不變"
            pos.append(dict(manager=zh, cusip=c, issuer=a[0], cls=a[1], value_m=round((n[2] if n else 0)/1e6, 1), shares=sh, prev_shares=so,
                            weight=round((n[2] if n else 0)/tot*100, 2), action=act, est_change_m=round((sh-so)*px/1e6, 1), report_date=q[0][0]))
        print(zh, q[0], len(new), round(tot/1e9, 1))
    o = {"managers": summ, "hold": {}, "chg": {}}
    for m in summ:
        r = [p for p in pos if p["manager"] == m["manager"]]
        o["hold"][m["manager"]] = sorted(r, key=lambda p: -p["value_m"])[:10]
        o["chg"][m["manager"]] = sorted(r, key=lambda p: -abs(p["est_change_m"]))[:10]
    json.dump(o, open(f"{HERE}/us.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

us()
