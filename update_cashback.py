"""대전사랑카드 고객센터의 '연매출 30억 초과(캐시백 제공 불가)' 명단에서 주유소만 뽑아 check/nocash.txt에 두고,
온통대전 주유소마다 cb(yes/no/ask)를 stations.json에 적는다. 명단의 사업자번호는 저장하지 않는다."""
import json, re, sys, urllib.request
from pathlib import Path
from apply_merchants import key, lines, norm, region

URL = "https://cdn.nmcs.co.kr/zdata/merchant/20260331/daejeon_market_list.html"


def fetch():
    """명단을 새로 받는다. 못 받으면 저장해 둔 명단을 그대로 쓴다."""
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (oil-app cashback check)"})
    try:
        t = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    except Exception as e:
        print("명단을 새로 받지 못해 저장해 둔 것을 씁니다:", type(e).__name__)
        return
    i = t.index("MERCHANT_DATA")
    data, _ = json.JSONDecoder().raw_decode(t[t.index("[", i):].replace("\n", " "))
    oil = sorted({f"{d['name'].strip()}|{' '.join(d['address'].split())}" for d in data if d["category"].startswith("주유소")})
    print("명단", len(data), "곳 중 주유소", len(oil), "곳")
    if len(data) < 500 or len(oil) < 100:
        sys.exit("명단이 너무 짧아 그대로 둡니다.")
    Path("check/nocash.txt").write_text("\n".join(oil) + "\n", encoding="utf-8")


def judge(s, L, X):
    """yes: 명단에 없음 / no: 명단에 있음 / ask: 같은 주소에 명단에 있는 상호와 없는 상호가 섞여 있음"""
    def near(T):
        k, names = key(s["addr"]), {norm(s["name"]), norm(s["reg"])} - {""}
        return {(norm(x.split("|")[0]), key(x.split("|")[1])) for x in T if region(x.split("|")[1]) == s["gu"] and ((k and key(x.split("|")[1]) == k) or norm(x.split("|")[0]) in names)}
    def core(n):
        return re.sub(r"^(HD|에이치디)?(현대오일뱅크|SK네트웍스|SK에너지|지에스칼텍스|GS칼텍스|대양석유|남선석유)|직영|셀프|self|주유소|주유$|주$", "", n.replace("아이씨", "IC"), flags=re.I)
    bad, me = near(X), norm(s["name"])
    if not bad:
        return "yes"
    badn = {n for n, _ in bad}
    good = {n for n, _ in near(L)} - badn
    if s["brand"] != "SKE":  # 지금은 SK가 아닌데 남아 있는 예전 SK 등록은 빼고 본다
        good = {n for n in good if not n.startswith("SK네트웍스")}
    if me in badn or not good:
        return "no"
    same = lambda T: any(core(n) and core(me) and (core(n) in core(me) or core(me) in core(n)) for n in T)
    return "no" if same(badn) and not same(good) else "ask"


def from_app(s, A):
    """온통대전 앱에서 확인한 표시. 같은 주소에 상호가 여럿이면 이름이 맞는 것, 아니면 표시가 모두 같을 때만 쓴다."""
    k, me = key(s["addr"]), norm(s["name"])
    hit = [r for r in A if (k and r[1] and region(r[1]) == s["gu"] and key(r[1]) == k)]
    named = [r for r in A if norm(r[0]) in {me, norm(s["reg"])}] if not hit or len({r[2] for r in hit}) > 1 else []
    if named and (not hit or any(r in hit for r in named) or not named[0][1]):
        hit = [r for r in named if not hit or r in hit or not r[1]] or named
    v = {r[2] for r in hit}
    return ("yes" if v == {"Y"} else "no") if len(v) == 1 else None


def main():
    if "--offline" not in sys.argv:
        fetch()
    S = json.loads(Path("stations.json").read_text(encoding="utf-8"))
    L, X = lines("daejeon.txt"), lines("nocash.txt")
    global APP, APP_DAY
    f = Path("check/app_cashback.txt")
    APP = [x.split("|") for x in f.read_text(encoding="utf-8").splitlines() if x.count("|") == 2] if f.exists() else []
    APP_DAY = (re.search(r"\((\d{4}-\d\d-\d\d)\)", f.read_text(encoding="utf-8")) or [None, ""])[1] if f.exists() else ""
    n = {}
    for s in S:
        if s["card"] == "dj":
            s["cb"] = judge(s, L, X)
            s.pop("cbapp", None)
            a = from_app(s, APP)
            if a:
                s["cb"], s["cbapp"] = a, APP_DAY
            else:  # 앱 캡처에서 '캐시백 제공'을 못 본 곳은 캐시백 안 되는 것으로 본다
                s["cb"] = "no"
            n[s["cb"]] = n.get(s["cb"], 0) + 1
    Path("stations.json").write_text("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for s in S) + "\n]\n", encoding="utf-8")
    print(n)


if __name__ == "__main__":
    main()
