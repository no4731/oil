"""check/cheongju.txt(청주페이 주유소 가맹점, 코나아이 결제 매장 검색)를 오피넷에서 찾아 check/cheongju_build.json에 남긴다.
목록 주소엔 건물번호가 없어서, 이름이 같고 청주시·같은 도로명인 주유소가 한 곳일 때만 쓴다. 인증키는 출력하지 않는다."""
import json, re
from pathlib import Path
import update_prices as up
from apply_merchants import search, norm, KATEC
from pyproj import Transformer

T = Transformer.from_crs(KATEC, "EPSG:4326", always_xy=True)
core = lambda n: re.sub(r"(셀프)?(주유소|석유|충전소|에너지)", "", norm(n))
found, miss, rows = [], [], []
for line in Path("check/cheongju.txt").read_text(encoding="utf-8").splitlines():
    n, a = line.split("|")
    road = a.split()[-1]
    gu = a.split()[0]
    cand = [o for o in search(n) if "청주" in (o.get("NEW_ADR") or "")]
    hit = [o for o in cand if road in o["NEW_ADR"].replace(" ", "")] if not road.endswith("동") and not road.endswith("읍") else [o for o in cand if gu in o["NEW_ADR"]]
    if len(hit) > 1:
        hit = [o for o in hit if core(o["OS_NM"]) == core(n)] or hit
    if len(hit) != 1:
        miss.append({"line": line, "cand": [f'{o["OS_NM"]}|{o.get("NEW_ADR")}' for o in cand][:6]}); continue
    d, _ = up.get(hit[0]["UNI_ID"])
    if not d: miss.append({"line": line, "cand": ["상세 없음"]}); continue
    lng, lat = T.transform(float(d["GIS_X_COOR"]), float(d["GIS_Y_COOR"]))
    m = re.search(r"(상당구|서원구|흥덕구|청원구)", d["NEW_ADR"])
    found.append({"id": d["UNI_ID"], "card": "cj", "gu": m[1] if m else gu, "name": d["OS_NM"].strip(), "brand": d.get("POLL_DIV_CO") or d.get("POLL_DIV_CD") or "",
                  "tel": (d.get("TEL") or "").strip(), "addr": d["NEW_ADR"].strip(), "h24": False, "self": "셀프" in d["OS_NM"], "sure": True,
                  "reg": "" if core(d["OS_NM"]) == core(n) else n, "lat": round(lat, 5), "lng": round(lng, 5), "cb": "yes"})
    r = up.row(d["UNI_ID"], d)
    if r: rows.append(r)
uniq = {s["id"]: s for s in found}
Path("check/cheongju_build.json").write_text(json.dumps({"found": list(uniq.values()), "rows": sorted(set(rows)), "miss": miss}, ensure_ascii=False, indent=0), encoding="utf-8")
print("찾음", len(uniq), "못 찾음", len(miss))
