"""오피넷 유가정보: 공식 오픈API(detailById)로 stations.json에 있는 주유소 가격을 받아 prices.json을 만든다.
인증키는 환경변수 OPINET_KEY로만 받고 화면이나 파일에 남기지 않는다."""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

API = os.environ.get("OPINET_URL", "https://www.opinet.co.kr/api/detailById.do")
KEY = os.environ.get("OPINET_KEY", "").strip()
WANT = ["B027", "D047", "B034"]  # 휘발유, 경유, 고급휘발유 (prices.json 순서)


def get(uid):
    # 안내 문서에는 certkey로 적혀 있지만 2026-12-20 확인 결과 code로 보내야 값이 온다
    q = urllib.parse.urlencode({"out": "json", "id": uid, "code": KEY})
    last = ""
    for wait in (0, 2, 6):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=20) as r:
                oil = json.loads(r.read().decode("utf-8"))["RESULT"]["OIL"]
            return oil[0] if isinstance(oil, list) and oil else oil or None, ""
        except Exception as e:
            last = type(e).__name__ + (f" {e.code}" if hasattr(e, "code") else "")
    return None, last


def row(uid, o):
    ps = o.get("OIL_PRICE") or []
    ps = {p["PRODCD"]: p for p in (ps if isinstance(ps, list) else [ps])}
    val, at = [], ""
    for c in WANT:
        p = ps.get(c, {})
        v = int(float(p.get("PRICE") or 0))
        val.append(v if 500 < v < 5000 else 0)
        if val[-1] and not at:
            d, t = str(p.get("TRADE_DT", "")), str(p.get("TRADE_TM", "")).zfill(6)
            if len(d) == 8:
                at = f"{d[:4]}-{d[4:6]}-{d[6:]} {t[:2]}:{t[2:4]}"
    return "|".join([uid, *map(str, val), at]) if any(val) and at else None


def diagnose():
    """빈 결과일 때 원인을 나눠 본다. 키 값은 출력하지 않는다."""
    print("키 모양:", "영문·숫자만" if KEY.isalnum() and KEY.isascii() else "다른 글자가 섞여 있음", f"/ {len(KEY)}글자")
    base = "https://www.opinet.co.kr/api/"
    for name, path, extra in [("전국 평균", "avgAllPrice.do", {}), ("옥천 포함 시군 코드", "areaCode.do", {"area": "05"}),
                              ("최저가", "lowTop10.do", {"prodcd": "B027", "cnt": "2"}), ("상세", "detailById.do", {"id": "A0013628"})]:
        for p in ("certkey", "code"):
            try:
                with urllib.request.urlopen(base + path + "?" + urllib.parse.urlencode({"out": "json", p: KEY, **extra}), timeout=20) as r:
                    t = r.read().decode("utf-8", "replace")
                print(f"[{name}/{p}] {len(t)}자:", " ".join(t.replace(KEY, "***").split())[:160])
            except Exception as e:
                print(f"[{name}/{p}]", type(e).__name__, getattr(e, "code", ""))
            time.sleep(0.5)


def main():
    if not KEY:
        sys.exit("OPINET_KEY가 없습니다. 저장소 Secrets에 인증키를 넣어 주세요.")
    ids = [s["id"] for s in json.load(open("stations.json", encoding="utf-8")) if s["id"].startswith("A")]
    rows, bad = [], []
    for i, uid in enumerate(ids):
        o, err = get(uid)
        r = row(uid, o) if o else None
        rows.append(r) if r else bad.append(f"{uid} {err or '가격 없음'}")
        if i == 4 and not rows:
            diagnose()
            sys.exit("처음 5곳을 모두 받지 못해 멈춥니다: " + "; ".join(bad))
        time.sleep(0.3)
    print(f"{len(ids)}곳 중 {len(rows)}곳 받음", *bad[:20], sep="\n")
    if len(rows) < len(ids) * 0.8:
        sys.exit("받은 곳이 80%보다 적어 기존 가격을 그대로 둡니다.")
    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    try:  # 날짜가 바뀌었으면 지난 가격을 prev.json으로 남긴다(가격 변동 표시용)
        old = json.load(open("prices.json", encoding="utf-8"))
        if old.get("checked") != today:
            with open("prev.json", "w", encoding="utf-8") as f:
                json.dump(old, f, ensure_ascii=False, indent=0)
    except (OSError, ValueError):
        pass
    with open("prices.json", "w", encoding="utf-8") as f:
        json.dump({"checked": today, "rows": rows}, f, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
