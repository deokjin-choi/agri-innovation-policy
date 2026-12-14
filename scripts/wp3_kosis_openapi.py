"""WP3: KOSIS OpenAPI(공유서비스)로 요소제약 통계표를 재수집한다.

KOSIS는 통계자료 URL을 직접 생성해 내부 다운로드 엔드포인트(makeLarge.do 등)를
호출하는 방식을 허용하지 않는다. 스크립트 재현 경로는 공식 OpenAPI뿐이다.

준비:
  1) KOSIS 회원가입 후 https://kosis.kr/openapi/ 에서 활용신청(자동승인, 유효기간 2년)
  2) 발급된 인증키를 환경변수 KOSIS_API_KEY 로 지정 (코드·파일에 저장 금지)

사용법:
  KOSIS_API_KEY=... python scripts/wp3_kosis_openapi.py [--out data/agriculture/raw/kosis_api] [--only DT_1EC0007]

상태: 인증키가 없어 실제 호출은 검증하지 못했다(2026-12-09). 분류 수(n_obj)는
웹 UI에서 내려받은 CSV의 분류 열 수에서 가져왔다. 호출 오류 코드 31(조회결과 초과)이 나면
--window 값을 줄인다.
"""
import argparse
import json
import os
import sys
import time

import requests

URL = "https://kosis.kr/openapi/Param/statisticsParameterData.do"

# (orgId, tblId, n_obj, prdSe, start, end, 설명)
TABLES = [
    ("143", "DT_143002_B001", 4, "Y", 2003, 2022, "농산물소득조사 노동투입표 식량특용"),
    ("143", "DT_143002_B002", 4, "Y", 2003, 2022, "노동투입표 노지채소"),
    ("143", "DT_143002_B003", 4, "Y", 2003, 2022, "노동투입표 시설채소"),
    ("143", "DT_143002_B004", 4, "Y", 2003, 2022, "노동투입표 과수"),
    ("143", "DT_143002_E006", 4, "Y", 2023, 2025, "노동투입표 식량특용(2023~)"),
    ("143", "DT_143002_E007", 4, "Y", 2023, 2025, "노동투입표 노지채소(2023~)"),
    ("143", "DT_143002_E008", 4, "Y", 2023, 2025, "노동투입표 시설채소(2023~)"),
    ("143", "DT_143002_E009", 4, "Y", 2023, 2025, "노동투입표 과수(2023~)"),
    ("143", "DT_143002_D001", 2, "Y", 2003, 2012, "소득분석표 식량특용"),
    ("143", "DT_143002_D002", 2, "Y", 2003, 2012, "소득분석표 노지채소"),
    ("143", "DT_143002_D003", 2, "Y", 2003, 2012, "소득분석표 시설채소"),
    ("143", "DT_143002_D004", 2, "Y", 2003, 2012, "소득분석표 과수"),
    ("143", "DT_143002_A001", 2, "Y", 2013, 2022, "소득분석표 식량특용"),
    ("143", "DT_143002_A002", 2, "Y", 2013, 2022, "소득분석표 노지채소"),
    ("143", "DT_143002_A003", 2, "Y", 2013, 2022, "소득분석표 시설채소"),
    ("143", "DT_143002_A004", 2, "Y", 2013, 2022, "소득분석표 과수"),
    ("143", "DT_143002_E001", 2, "Y", 2023, 2025, "소득분석표 식량특용(2023~)"),
    ("143", "DT_143002_E002", 2, "Y", 2023, 2025, "소득분석표 노지채소(2023~)"),
    ("143", "DT_143002_E003", 2, "Y", 2023, 2025, "소득분석표 시설채소(2023~)"),
    ("143", "DT_143002_E004", 2, "Y", 2023, 2025, "소득분석표 과수(2023~)"),
    ("101", "DT_1EC0004", 2, "Y", 1966, 2025, "논벼 생산비"),
    ("101", "DT_1EC0007", 2, "Y", 1966, 2025, "논벼 주요투입물량 및 시간"),
    ("101", "DT_1EC0042", 1, "Y", 1991, 2026, "마늘 생산비"),
    ("101", "DT_1EC0043", 1, "Y", 1991, 2026, "마늘 투입물량 및 시간"),
    ("101", "DT_1EC0052", 1, "Y", 1991, 2026, "양파 생산비"),
    ("101", "DT_1EC0053", 1, "Y", 1991, 2026, "양파 투입물량 및 시간"),
    ("101", "DT_1EC0062", 1, "Y", 1991, 2025, "고추 생산비"),
    ("101", "DT_1EC0063", 1, "Y", 1991, 2025, "고추 투입물량 및 시간"),
    ("101", "DT_1EC0082", 1, "Y", 2009, 2025, "콩 생산비"),
    ("101", "DT_1EC0083", 1, "Y", 2009, 2025, "콩 투입물량 및 시간"),
    ("101", "DT_1EE019", 1, "Y", 2003, 2025, "한우비육우 생산비"),
    ("101", "DT_1EE0111", 1, "Y", 2003, 2025, "한우비육우 경영현황"),
    ("101", "DT_1EE306", 1, "Y", 2008, 2025, "비육돈 생산비"),
    ("101", "DT_1EE308", 1, "Y", 2008, 2025, "비육돈 경영현황"),
    ("114", "DT_114_2013_S0017", 2, "Y", 2007, 2025, "농업기계 보유현황(시도)"),
    ("143", "DT_143004N_024", 2, "Y", 2015, 2023, "논벼 기계화율"),
    ("143", "DT_143004N_025", 3, "Y", 2015, 2023, "밭작물 기계화율(전국)"),
    ("143", "DT_143004N_021", 1, "Y", 2015, 2024, "벼농사 작업별 임작업료"),
    ("101", "DT_1EB001", 2, "Y", 1975, 2025, "경지면적"),
    ("101", "DT_1ET0012", 2, "Y", 1975, 2026, "식량작물 재배면적"),
    ("101", "DT_1ET0013", 2, "Y", 1975, 2026, "채소 재배면적"),
    ("101", "DT_1ET0014", 2, "Y", 1975, 2026, "과수 재배면적"),
    ("101", "DT_1ET0017", 2, "Y", 1979, 2026, "시설작물 재배면적"),
    ("101", "DT_1EA1018", 1, "Y", 2010, 2024, "영농형태별 농가"),
    ("101", "DT_1EA1027", 1, "Y", 2010, 2024, "영농형태별 고용농가"),
    ("101", "DT_1J62", 1, "Y", 2005, 2025, "농가구입가격지수(2020=100)"),
    ("101", "DT_1J60", 1, "Y", 2005, 2025, "농가판매가격지수(2020=100)"),
    ("101", "DT_1J51", 1, "Y", 1959, 2012, "농가구입가격지수(2005=100)"),
]


def fetch(key, org, tbl, n_obj, prd, start, end):
    params = {
        "method": "getList", "apiKey": key, "format": "json", "jsonVD": "Y",
        "orgId": org, "tblId": tbl, "itmId": "ALL", "prdSe": prd,
        "startPrdDe": str(start), "endPrdDe": str(end),
    }
    for i in range(1, n_obj + 1):
        params[f"objL{i}"] = "ALL"
    r = requests.get(URL, params=params, timeout=120)
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict) and data.get("err"):
        raise RuntimeError(f"{tbl} {start}-{end}: err {data.get('err')} {data.get('errMsg')}")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/agriculture/raw/kosis_api")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--window", type=int, default=5, help="한 번에 요청할 연도 수")
    args = ap.parse_args()
    key = os.environ.get("KOSIS_API_KEY")
    if not key:
        print("KOSIS_API_KEY 환경변수가 없다. https://kosis.kr/openapi/ 에서 활용신청 후 지정할 것.",
              file=sys.stderr)
        return 2
    os.makedirs(args.out, exist_ok=True)
    for org, tbl, n_obj, prd, start, end, desc in TABLES:
        if args.only and tbl not in args.only:
            continue
        rows = []
        for y0 in range(start, end + 1, args.window):
            y1 = min(end, y0 + args.window - 1)
            rows.extend(fetch(key, org, tbl, n_obj, prd, y0, y1))
            time.sleep(0.5)
        path = os.path.join(args.out, f"{tbl}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False)
        print(f"{tbl}\t{desc}\t{len(rows)} cells\t{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
