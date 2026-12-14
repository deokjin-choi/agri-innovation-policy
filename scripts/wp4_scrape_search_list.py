#!/usr/bin/env python3
"""Scrape NTIS project search list metadata without login.

Excel download and project detail pages require NTIS login; this script only
collects publicly rendered list cards (title, year, ministry, amounts, outcome counts).

Examples:
  .venv/bin/python scripts/wp4_scrape_search_list.py --word "농업 기계화" --year 2024
  .venv/bin/python scripts/wp4_scrape_search_list.py --word 농업 --year 2023 --ministry 농림축산식품부 --pages 2
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ntis" / "pilot"
URL = "https://www.ntis.go.kr/ThSearchProjectList.do"


def scrape(
    word: str,
    year: str | None,
    ministry: str | None,
    pages: int,
    page_size: int,
    label: str,
) -> pd.DataFrame:
    headers = {"User-Agent": "agri-innovation-policy/wp4"}
    rows: list[dict] = []
    for page in range(1, pages + 1):
        params = {
            "gubun": "link",
            "searchWord": word,
            "dbt": "project",
            "subPjt": "N",
            "downloadTarget": "project",
            "searchCategory": "project",
            "sort": "DATE/DESC",
            "pageSize": str(page_size),
            "pageNumber": str(page),
            "multiPopup": "Y",
        }
        if year:
            params["navigation1[0]"] = year
        if ministry:
            params["navigation4[0]"] = ministry
        r = requests.get(URL, params=params, headers=headers, timeout=90)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        page_rows = 0
        for a in soup.find_all("a", class_="announce"):
            href = a.get("href", "")
            if "pjtInfo.do" not in href:
                continue
            kind = "joint_or_entrust" if "U_PJT" in href else "main"
            title = a.get_text(" ", strip=True)
            parent = a.find_parent(["li", "div", "article"])
            meta = re.sub(r"\s+", " ", parent.get_text(" ", strip=True) if parent else "")
            pid = re.search(r"pjtId=(\d+)", href)
            ym = re.search(r"\((\d{7,})\)\s*(20\d{2})", meta)
            am = re.search(r"([\d,]+)\s*\(\s*([\d,]+)\s*\)", meta)
            papers = re.search(r"논문\((\d+)\)", meta)
            patents = re.search(r"특허\((\d+)\)", meta)
            rows.append(
                {
                    "pilot_label": label,
                    "kind": kind,
                    "pjtId": pid.group(1) if pid else None,
                    "title": title,
                    "year": ym.group(2) if ym else year,
                    "amount_left": am.group(1) if am else "",
                    "amount_right": am.group(2) if am else "",
                    "paper_count_ui": papers.group(1) if papers else "",
                    "patent_count_ui": patents.group(1) if patents else "",
                    "meta": meta[:800],
                    "href": href if href.startswith("http") else "https://www.ntis.go.kr" + href,
                }
            )
            page_rows += 1
        print(f"{label} page {page}: {page_rows}")
        if page_rows < page_size:
            break
        time.sleep(0.4)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--word", required=True)
    ap.add_argument("--year")
    ap.add_argument("--ministry", help="부처명 facet value, e.g. 농림축산식품부")
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--page-size", type=int, default=100)
    ap.add_argument("--label", default="pilot")
    ap.add_argument("--out", default=str(OUT / "pilot_list_metadata.csv"))
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    df = scrape(args.word, args.year, args.ministry, args.pages, args.page_size, args.label)
    path = Path(args.out)
    if path.exists() and path.stat().st_size > 0:
        old = pd.read_csv(path)
        df = pd.concat([old, df], ignore_index=True)
        df = df.drop_duplicates(subset=["pilot_label", "pjtId", "kind", "title"])
    df.to_csv(path, index=False)
    print("wrote", path, "rows", len(df))


if __name__ == "__main__":
    main()
