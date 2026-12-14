#!/usr/bin/env python3
"""Download KISTEP national R&D survey analysis tables (public)."""
from __future__ import annotations

from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ntis" / "raw" / "kistep"

# 2023년도 국가연구개발사업 조사·분석 보고서 첨부 (통계표 xlsx)
ATTACHMENTS = [
    (
        "https://www.kistep.re.kr/reportDownload.es?rpt_no=RES0220240143&seq=res_0026P@5",
        "kistep_2023_survey_analysis_tables.xlsx",
    ),
    (
        "https://www.kistep.re.kr/boardDownload.es?bid=0002&list_no=43380&seq=1",
        "kistep_budget_status_2023.pdf",
    ),
    (
        "https://www.kistep.re.kr/boardDownload.es?bid=0002&list_no=93784&seq=1",
        "kistep_budget_status_2024.pdf",
    ),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": "agri-innovation-policy/wp4"}
    for url, name in ATTACHMENTS:
        r = requests.get(url, headers=headers, timeout=120)
        r.raise_for_status()
        path = OUT / name
        path.write_bytes(r.content)
        print(name, r.status_code, len(r.content), path)


if __name__ == "__main__":
    main()
