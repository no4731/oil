"""가맹점 목록(check/daejeon.txt, check/okcheon.txt)의 변화를 stations.json에 반영한다.
- 목록에서 빠진 곳: 지우지 않고 out(확인한 날짜)만 적는다. 다시 올라오면 out을 지운다.
- 새로 생긴 곳: 오피넷에서 도로명주소가 똑같은 주유소가 딱 한 곳일 때만 넣는다. 아니면 report에 남긴다.
- 한꺼번에 너무 많이 빠지면 자료가 잘못된 것으로 보고 멈춘다."""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
import update_prices as up

KATEC = "+proj=tmerc +lat_0=38 +lon_0=128 +k=0.9999 +x_0=400000 +y_0=600000 +ellps=bessel +units=m +towgs84=-115.80,474.99,674.11,1.16,-2.31,-1.63,6.43 +no_defs"
TODAY = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
C = Path("check")


def key(a):
    a = re.sub(r"(로|길)\s*(\d+번?길)", r"\1\2", re.sub(r"\(.*", "", a))
    m = re.search(r"(\S+?(?:로\d+번?길|로|길))\s*(\d+(?:-\d+)?)(?!\d*번?길)", a)
    return f"{m[1]} {m[2]}" if m else ""


def norm(n):
    return re.sub(r"\(주\)|㈜|주식회사|\(유\)|\(.*?\)|\s", "", n)


def lines(f):
    f = C / f
    return [x for x in f.read_text(encoding="utf-8").splitlines() if "|" in x] if f.exists() else []


def region(a):
    m = re.search(r"(\S+[구군])(?:\s|$)", a)
    return m[1] if m else "옥천군"


def listed(s, L):
    k, names = key(s["addr"]), {norm(s["name"]), norm(s["reg"])} - {""}
    for x in L:
        n, a = x.split("|", 1)
        if s["card"] == "dj" and region(a) != s["gu"]:
            continue
        if (k and key(a) == k) or norm(n) in names:
            return True
    return False


def search(name):
    out = {}
    for q in dict.fromkeys([norm(name), re.sub(r"(셀프)?주유소.*$", "", norm(name)), re.sub(r"^(SK|GS|에스케이|지에스|현대오일뱅크|에쓰오일|S-OIL)(네트웍스|에너지|칼텍스)?(직영)?", "", norm(name))]):
        if len(q) < 2:
            continue
        u = "https://www.opinet.co.kr/api/searchByName.do?" + urllib.parse.urlencode({"out": "json", "code": up.KEY, "osnm": q})
        try:
            with urllib.request.urlopen(u, timeout=20) as r:
                oil = json.loads(r.read().decode("utf-8"))["RESULT"]["OIL"]
            for o in oil if isinstance(oil, list) else [oil]:
                out[o["UNI_ID"]] = o
        except Exception as e:
            print("검색 실패", type(e).__name__)
        time.sleep(0.4)
    return list(out.values())


def find(name, addr, card):
    """주소까지 똑같은 주유소 한 곳만 돌려준다."""
    k, gu = key(addr), region(addr)
    area = ("대전", gu) if card == "dj" else ("충", "옥천")
    hit = [o for o in search(name) if k and key(o.get("NEW_ADR") or "") == k and all(w in o["NEW_ADR"] for w in area)]
    if len(hit) != 1:
        return None
    d, _ = up.get(hit[0]["UNI_ID"])
    r = up.row(hit[0]["UNI_ID"], d) if d else None
    if not r:
        return None
    from pyproj import Transformer
    lng, lat = Transformer.from_crs(KATEC, "EPSG:4326", always_xy=True).transform(float(d["GIS_X_COOR"]), float(d["GIS_Y_COOR"]))
    _, g, ds, p, at = r.split("|")
    return {"id": d["UNI_ID"], "card": card, "gu": gu if card == "dj" else "옥천군", "name": d["OS_NM"].strip(), "brand": d.get("POLL_DIV_CO") or d.get("POLL_DIV_CD") or "",
            "tel": (d.get("TEL") or "").strip(), "addr": d["NEW_ADR"].strip(), "h24": False, "self": "셀프" in d["OS_NM"], "g": int(g), "d": int(ds), "p": int(p), "at": at,
            "sure": True, "reg": "", "lat": round(lat, 5), "lng": round(lng, 5)}


def selftest(S):
    """이미 아는 주유소를 같은 방법으로 찾아 코드와 위치가 맞는지 본다."""
    ok = True
    for uid in ("A0013628", "A0012625"):
        s = next((x for x in S if x["id"] == uid), None)
        if not s:
            continue
        f = find(s["name"], s["addr"], s["card"])
        good = bool(f) and f["id"] == uid and abs(f["lat"] - s["lat"]) < 0.0005 and abs(f["lng"] - s["lng"]) < 0.0005 and f["brand"] == s["brand"]
        print("자체 점검", s["name"], "맞음" if good else f"다름 {f}")
        ok &= good
    return ok


def main():
    S = json.loads(Path("stations.json").read_text(encoding="utf-8"))
    rep = {"applied": TODAY, "added": [], "out": [], "back": [], "not_added": [], "stopped": []}
    can_add = bool(up.KEY) and selftest(S)
    rep["can_add"] = can_add
    for card, f, minimum, limit in (("dj", "daejeon", 250, 15), ("ok", "okcheon", 15, 4)):
        new, old = lines(f + ".txt"), lines(f + "_done.txt")
        mine = [s for s in S if s["card"] == card]
        gone = [s for s in mine if not listed(s, new)]
        fresh = [s for s in gone if not s.get("out")]
        if len(new) < minimum or len(fresh) > limit:
            rep["stopped"].append(f"{card}: 목록 {len(new)}줄, 새로 빠진 곳 {len(fresh)}곳이라 반영하지 않음")
            continue
        for s in mine:
            if s in fresh:
                s["out"] = TODAY
                rep["out"].append(f"{s['name']}|{s['addr']}")
            elif s.get("out") and s not in gone:
                del s["out"]
                rep["back"].append(f"{s['name']}|{s['addr']}")
        wait = []
        for x in [x for x in new if old and x not in set(old)]:
            n, a = x.split("|", 1)
            if "충전소" in n or "LPG" in n.upper() or any(key(a) and key(a) == key(s["addr"]) and (card == "ok" or region(a) == s["gu"]) for s in mine) or any(norm(n) == norm(s["name"]) and region(a) == s["gu"] for s in mine):
                continue
            g = find(n, a, card) if can_add else None
            if g and all(g["id"] != s["id"] for s in S):
                S.append(g)
                rep["added"].append(f"{g['name']}|{g['addr']}")
            else:
                rep["not_added"].append(f"{card}|{x}")
                if not can_add:
                    wait.append(x)  # 다음에 다시 시도
        (C / f"{f}_done.txt").write_text("\n".join(x for x in new if x not in wait) + "\n", encoding="utf-8")
    Path("stations.json").write_text("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for s in S) + "\n]\n", encoding="utf-8")
    (C / "applied.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    d = json.loads((C / "report.json").read_text(encoding="utf-8"))["data_date"].split("-")
    h = Path("index.html").read_text(encoding="utf-8")
    h = re.sub(r"대전시 가맹점 정보\(\d+년 \d+월 \d+일 기준\)", f"대전시 가맹점 정보({int(d[0])}년 {int(d[1])}월 {int(d[2])}일 기준)", h)
    o = (C / "okcheon_date.txt").read_text().strip().split("-")
    h = re.sub(r"\(\d+년? ?\d*월? ?\d*일? ?조회\)|\(\d+월 \d+일 조회\)", f"({int(o[0])}년 {int(o[1])}월 {int(o[2])}일 조회)", h, count=1)
    Path("index.html").write_text(h, encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
