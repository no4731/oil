"""대전시 온통대전 가맹점 공공데이터(15178402)에서 주유소만 뽑아 지난번과 비교한다.
앱 목록(stations.json)은 바꾸지 않는다. 결과는 check/report.json에 남긴다."""
import time, csv, http.cookiejar, io, json, re, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

P, ID = "https://www.data.go.kr", "15178402"
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0 (oil-app merchant check)"), ("Referer", f"{P}/data/{ID}/fileData.do")]


def get(url, data=None):
    for n in range(4):  # 공공데이터포털이 가끔 늦게 응답해서 몇 번 더 시도한다
        try:
            return _get(url, data)
        except Exception as e:
            print("다시 시도", n + 1, type(e).__name__)
            time.sleep(30 * (n + 1))
    return _get(url, data)


def _get(url, data=None):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None,
                                 headers={"X-Requested-With": "XMLHttpRequest"} if data else {})
    with op.open(req, timeout=60) as r:
        return r.read()


page = get(f"{P}/data/{ID}/fileData.do").decode("utf-8", "replace")
tok = re.search(r"fn_fileDataDown\('" + ID + r"',\s*'(uddi:[0-9a-f-]+)'", page)
day = re.search(r"가맹점 정보_(\d{8})", page)
if not tok or not day:
    sys.exit("공공데이터 페이지 모양이 바뀌어 파일을 찾지 못했습니다.")
info = json.loads(get(f"{P}/tcs/dss/selectFileDataDownload.do", dict(publicDataDetailPk=tok[1], publicDataPk=ID, atchFileId="", fileDetailSn=1, publicDataTyCode="PR0051")))
raw = get(f"{P}/cmm/cmm/fileDownload.do?atchFileId={info['atchFileId']}&fileDetailSn=1")
try:
    text = raw.decode("utf-8-sig")
except UnicodeDecodeError:
    text = raw.decode("cp949")
rows = [r for r in csv.reader(io.StringIO(text)) if len(r) >= 3]
if len(rows) < 50000:
    sys.exit(f"가맹점 수가 너무 적어({len(rows)}) 멈춥니다.")
now = sorted({f"{r[0].strip()}|{' '.join(r[1].split())}" for r in rows if r[2].strip() == "주유소"})
f, rep = Path("check/daejeon.txt"), Path("check/report.json")
old = f.read_text(encoding="utf-8").splitlines() if f.exists() else None
prev = json.loads(rep.read_text(encoding="utf-8")) if rep.exists() else {}
base = f"{day[1][:4]}-{day[1][4:6]}-{day[1][6:]}"
today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
out = {"checked": today, "data_date": base, "previous_data_date": prev.get("data_date", ""), "total": len(rows) - 1, "stations": len(now),
       "added": [x for x in now if x not in set(old)] if old else [], "removed": [x for x in old if x not in set(now)] if old else []}
f.write_text("\n".join(now) + "\n", encoding="utf-8")
rep.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in out.items()}, ensure_ascii=False))
