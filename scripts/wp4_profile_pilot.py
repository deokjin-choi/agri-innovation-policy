#!/usr/bin/env python3
"""Profile NTIS pilot list metadata CSV."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data" / "ntis" / "pilot" / "pilot_list_metadata.csv"
OUT = ROOT / "data" / "ntis" / "pilot" / "pilot_profile.json"


def main() -> None:
    df = pd.read_csv(PILOT)
    abs_ = df["meta"].astype(str).str.extract(r"관심정보함담기\s*(.*)$")[0].fillna("")
    prof = {
        "n_rows": int(len(df)),
        "unique_pjtId": int(df["pjtId"].nunique()),
        "by_label": df.groupby("pilot_label").size().to_dict(),
        "years": df["year"].value_counts(dropna=False).to_dict(),
        "abstract_len": abs_.str.len().describe().to_dict(),
        "ellipsis_in_list_abstract": int(abs_.str.contains("…", regex=False).sum()),
        "with_paper_count_ui": int(
            df["paper_count_ui"].astype("string").fillna("").str.len().gt(0).sum()
        )
        if "paper_count_ui" in df
        else None,
        "with_patent_count_ui": int(
            df["patent_count_ui"].astype("string").fillna("").str.len().gt(0).sum()
        )
        if "patent_count_ui" in df
        else None,
        "period_block_rows": int(df["meta"].astype(str).str.contains(r"▦").sum()),
    }
    OUT.write_text(json.dumps(prof, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(prof, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
