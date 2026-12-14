"""WP3: 수집한 원자료의 작목별 제공연도(coverage)를 요약한다.

availability_matrix.csv와 feasibility_report.md의 연도·결측 정보는 이 스크립트 출력에서 가져왔다.
사용법: python scripts/wp3_profile_coverage.py [--raw data/agriculture/raw]
"""
import argparse
import glob
import os
import re

import openpyxl
import pandas as pd


def year_cols(df):
    return [c for c in df.columns if re.match(r"^\d{4} 년$", str(c))]


def span(years):
    if not years:
        return ""
    miss = [y for y in range(min(years), max(years) + 1) if y not in years]
    s = f"{min(years)}-{max(years)}"
    return s + (f"(결측 {','.join(map(str, miss))})" if miss else "")


def rda_labor(raw):
    """농산물소득조사 노동투입표(B00x, E00x): 작목별 10a당 총 노동시간이 있는 연도."""
    for f in sorted(glob.glob(os.path.join(raw, "kosis_rda_income", "*_[BE]00[1-9]_labor_*.csv"))):
        d = pd.read_csv(f)
        yc = year_cols(d)
        step = [c for c in d.columns if "작업" in c][0]
        crop = [c for c in d.columns if "작목" in c][0]
        lab = [c for c in d.columns if c.startswith("노동")]
        t = d[d[step].astype(str).str.contains("합계|계$")]
        if lab:
            t = t[t[lab[0]].astype(str).str.contains("합계|^계")]
        for cr, g in t.groupby(crop, sort=False):
            ys = [int(c[:4]) for c in yc if pd.to_numeric(g[c], errors="coerce").notna().any()]
            print(f"rda_labor\t{os.path.basename(f)[:14]}\t{cr}\t{span(ys)}")


def rda_timeseries(raw):
    """농촌진흥청 1977~2018 소득자료 시계열 xlsx: 노동시간·대농구·토지자본용역비 열의 연도."""
    base = os.path.join(raw, "rda_income_yearbooks", "timeseries_1977_2018")

    def cover(rows, col):
        out = []
        for r in rows:
            if r and r[0] is not None and re.match(r"^\d{4}(\.0)?$", str(r[0]).strip()) and len(r) > col:
                try:
                    if float(str(r[col]).replace(",", "")) != 0:
                        out.append(int(float(r[0])))
                except ValueError:
                    pass
        return out

    def header(rows):
        width = max(len(r) for r in rows)
        return [" ".join(str(r[c]) for r in rows[3:8] if len(r) > c and r[c] is not None) for c in range(width)]

    for f in sorted(glob.glob(os.path.join(base, "*", "*.xlsx"))):
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        res = {}
        rows = list(wb["투입물량"].iter_rows(values_only=True))
        h = header(rows)
        c = [i for i, x in enumerate(h) if "노동력" in x or "Grand Total" in x]
        if c:
            res["노동시간"] = span(cover(rows, c[0]))
        rows = list(wb["생산비"].iter_rows(values_only=True))
        h = header(rows)
        for name, key in [("대농구상각", "대농구"), ("토지자본용역비", "토지자본")]:
            c = [i for i, x in enumerate(h) if key in x]
            if c:
                res[name] = span(cover(rows, c[0]))
        print(f"rda_ts\t{os.path.basename(os.path.dirname(f))}\t{os.path.basename(f)[:-5]}\t{res}")


def kosis_files(raw):
    for f in sorted(glob.glob(os.path.join(raw, "kosis_*", "*.csv"))):
        d = pd.read_csv(f, nrows=3)
        yc = [c for c in d.columns if re.match(r"^\d{4}", str(c))]
        print(f"kosis\t{os.path.relpath(f, raw)}\t{yc[-1] if yc else ''}~{yc[0] if yc else ''}\t{len(yc)} 시점")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/agriculture/raw")
    a = ap.parse_args()
    kosis_files(a.raw)
    rda_labor(a.raw)
    rda_timeseries(a.raw)


if __name__ == "__main__":
    main()
