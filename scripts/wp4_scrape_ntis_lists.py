#!/usr/bin/env python3
"""NTIS public project-list pilot scraper (no login).

Reproduces the 2026-12-09 pilot: MAFRA/RDA × year samples + '농업 기계화' 2024.
Does NOT download detail fields or Excel (login required).
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://www.ntis.go.kr/ThSearchProjectList.do"
HEADERS = {"User-Agent": "agri-innovation-policy/wp4 (research; contact via repo)"}


def scrape(label: str, nav: dict, search_word: str, page_size: int = 100, max_pages: int = 2):
    rows = []
    for page in range(1, max_pages + 1):
        params = {
            "gubun": "link",
            "searchWord": search_word,
            "dbt": "project",
            "subPjt": "N",
            "downloadTarget": "project",
            "searchCategory": "project",
            "sort": "DATE/DESC",
            "pageSize": str(page_size),
            "pageNumber": str(page),
            "multiPopup": "Y",
        }
        params.update(nav)
        r = requests.get(BASE, params=params, headers=HEADERS, timeout=90)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        page_rows = []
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
            papers = re.search(r"논문\((\d+)\)", meta)
            patents = re.search(r"특허\((\d+)\)", meta)
            am = re.search(r"([\d,]+)\s*\(\s*([\d,]+)\s*\)", meta)
            page_rows.append(
                {
                    "pilot_label": label,
                    "kind": kind,
                    "pjtId": pid.group(1) if pid else None,
                    "title": title,
                    "year": ym.group(2) if ym else None,
                    "gov_or_total_display": am.group(1) if am else "",
                    "paren_amount_display": am.group(2) if am else "",
                    "paper_count_ui": papers.group(1) if papers else "",
                    "patent_count_ui": patents.group(1) if patents else "",
                    "meta": meta[:600],
                    "href": "https://www.ntis.go.kr" + href if href.startswith("/") else href,
                }
            )
        rows.extend(page_rows)
        if len(page_rows) < page_size:
            break
        time.sleep(0.5)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/ntis/pilot/pilot_list_metadata.csv")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for year in ["2022", "2023", "2024"]:
        for ministry, code in [("MAFRA", "농림축산식품부"), ("RDA", "농촌진흥청")]:
            all_rows.extend(
                scrape(
                    f"{ministry}_{year}",
                    {"navigation1[0]": year, "navigation4[0]": code},
                    search_word="농업",
                    page_size=100,
                    max_pages=2,
                )
            )
    all_rows.extend(
        scrape(
            "mechanization_2024",
            {"navigation1[0]": "2024"},
            search_word="농업 기계화",
            page_size=100,
            max_pages=1,
        )
    )
    df = pd.DataFrame(all_rows).drop_duplicates(subset=["pilot_label", "pjtId", "kind", "title"])
    df.to_csv(out, index=False)
    print(f"saved {out} rows={len(df)} unique_pjtId={df['pjtId'].nunique()}")


if __name__ == "__main__":
    main()
