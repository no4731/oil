import json, urllib.parse, urllib.request, update_prices as up
for q in ["개소문", "개소문주유소", "삼거리주유소"]:
    u = "https://www.opinet.co.kr/api/searchByName.do?" + urllib.parse.urlencode({"out": "json", "code": up.KEY, "osnm": q})
    t = urllib.request.urlopen(u, timeout=30).read().decode("utf-8", "replace")
    print(q, len(t), t.replace(up.KEY, "***")[:300])
d, e = up.get("A0013628"); print("detail", bool(d), e)
