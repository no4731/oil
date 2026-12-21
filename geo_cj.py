"""check/cj_new.json 주소를 OpenStreetMap Nominatim으로 좌표로 바꾼다(1초에 1번)."""
import json, re, time, urllib.parse, urllib.request
L = json.load(open("check/cj_new.json", encoding="utf-8"))
def q(s):
    u = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": s, "format": "json", "limit": 1, "countrycodes": "kr"})
    time.sleep(1.2)
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "oil-app-personal/1.0 (github no4731/oil)"}), timeout=30).read())
        return (float(r[0]["lat"]), float(r[0]["lon"])) if r else None
    except Exception as e:
        print("err", type(e).__name__); return None
for s in L:
    a = re.sub(r"\(.*?\)", "", s["addr"]).replace("충북", "충청북도").strip()
    hit = q(a); s["geo"] = "addr"
    if not hit:
        hit = q(s["name"] + " " + " ".join(a.split()[:3])); s["geo"] = "name"
    if not hit:
        hit = q(re.sub(r"\s*\d+(-\d+)?$", "", a)); s["geo"] = "road"
    if hit: s["lat"], s["lng"] = round(hit[0], 5), round(hit[1], 5)
    else: s["geo"] = "none"
    print(s["name"], s["geo"], hit)
json.dump(L, open("check/cj_geo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
