"""Agriculture populations, exploratory tables, labor-saving candidates, patent keys.

Rules are token rules on observed category labels. They are written to
agriculture_classification_codes.csv so every label's assignment can be audited.
Keyword hits are candidate sets, not confirmed technology-purpose classes.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import connect, register_views  # noqa: E402
from ntislib import DOCS_DIR, MART_DIR, QUALITY_DIR, TABLE_DIR, ensure_dirs  # noqa: E402

STRONG = ["농업", "농작업", "농기계", "스마트팜", "정밀농업", "농업용 로봇", "농업용로봇", "농업 자동화", "농업자동화"]
WEAK = ["파종", "제초", "수확", "재배"]
WEAK_CONTEXT = ["농업", "작물", "농가", "농민", "농기계", "스마트팜"]
PURPOSE = [
    "노동력 부족", "노동력부족", "인력 부족", "인력부족", "노동절감", "노동 절감",
    "노동시간 단축", "노동시간단축", "작업부담 경감", "작업부담경감",
    "농업인 고령화", "인건비 절감", "인건비절감", "농작업 효율화", "농작업효율화",
]
MEANS = [
    "기계화", "자동화", "로봇", "무인", "자율주행",
    "자동 수확", "자동수확", "자동 제초", "자동제초", "자동 방제", "자동방제",
    "자동 파종", "자동파종",
]
TEXT_COLS = ("title", "objective", "content", "keywords_ko", "program_name")


def _ors(column: str, words: list[str]) -> str:
    return "(" + " OR ".join(f"{column} LIKE '%{w}%'" for w in words) + ")"


def _any_text(words: list[str]) -> str:
    return "(" + " OR ".join(_ors(c, words) for c in TEXT_COLS) + ")"


def _bucket(mid: str, major: str) -> str:
    # Tokens such as 기계 match the whole mechanical-engineering major.
    # Agri buckets are assigned only when the major label itself is the
    # agri-food bundle observed in this extract.
    return f"""
    CASE
      WHEN {mid} IS NULL AND {major} IS NULL THEN 'missing'
      WHEN {major} IN ('농림수산식품', '농림.수산') THEN
        CASE
          WHEN {mid} IN ('농림.수산') OR {mid} LIKE '기타%' OR {mid} LIKE '%달리 분류되지 않%' THEN 'bundle_other'
          WHEN {mid} LIKE '%산림%' OR {mid} LIKE '%임업%' THEN 'forest'
          WHEN {mid} LIKE '%수산%' OR {mid} LIKE '%어업%' OR {mid} LIKE '%양식%' THEN 'fishery'
          WHEN {mid} LIKE '%기계%' OR {mid} LIKE '%농공%' THEN 'machinery'
          WHEN {mid} LIKE '%식품%' THEN 'food'
          WHEN {mid} LIKE '%작물%' OR {mid} LIKE '%원예%' OR {mid} LIKE '%축산%'
            OR {mid} LIKE '%동물자원%' OR {mid} LIKE '%농생물%' OR {mid} LIKE '%농화학%'
            OR {mid} LIKE '%수의%' OR {mid} LIKE '%농업환경%' OR {mid} LIKE '%잠사%' THEN 'agri'
          ELSE 'bundle_other'
        END
      ELSE 'non_agri'
    END
    """


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _fetch(con, sql: str, params=None) -> list[dict]:
    rel = con.execute(sql, params or [])
    cols = [c[0] for c in rel.description]
    out = []
    for row in rel.fetchall():
        item = {}
        for c, v in zip(cols, row):
            if hasattr(v, "as_integer_ratio") and not isinstance(v, int):
                v = round(float(v), 4)
            item[c] = v
        out.append(item)
    return out


def build_flags(con) -> None:
    b1 = _bucket("cls1_mid", "cls1_major")
    b2 = _bucket("cls2_mid", "cls2_major")
    b3 = _bucket("cls3_mid", "cls3_major")
    c_strong = _any_text(STRONG)
    c_weak = _any_text(WEAK)
    c_ctx = _any_text(WEAK_CONTEXT)
    l_purpose = _any_text(PURPOSE)
    l_means = _any_text(MEANS)
    con.execute(
        f"""
        CREATE OR REPLACE TABLE project_flags AS
        WITH part AS (
          SELECT project_id, perform_year,
            COUNT(*) AS n_part_rows,
            COUNT(DISTINCT org_name) AS n_part_org_names,
            MAX(CASE WHEN performer_type IN ('중소기업','중견기업','대기업') THEN 1 ELSE 0 END) AS part_firm,
            MAX(CASE WHEN performer_type = '대학' THEN 1 ELSE 0 END) AS part_univ,
            MAX(CASE WHEN performer_type = '출연연구소' THEN 1 ELSE 0 END) AS part_gri,
            MAX(CASE WHEN joint_type = '공동' THEN 1 ELSE 0 END) AS part_joint,
            MAX(CASE WHEN joint_type = '위탁' THEN 1 ELSE 0 END) AS part_entrust
          FROM participants_v
          GROUP BY 1, 2
        ),
        base AS (
          SELECT
            p.*,
            {b1} AS bucket1,
            {b2} AS bucket2,
            {b3} AS bucket3,
            CASE
              WHEN p.ministry IN ('농촌진흥청', '농림축산식품부') THEN 'A_core'
              WHEN p.ministry = '농림수산식품부' THEN 'A_historical_label'
              WHEN p.ministry = '산림청' THEN 'forest_ministry'
              WHEN p.ministry IN ('해양수산부', '해양경찰청') THEN 'marine_ministry'
              WHEN p.ministry = '국토해양부' THEN 'land_marine_ministry'
              WHEN p.ministry IN ('식품의약품안전처', '식품의약품안전청') THEN 'food_safety_ministry'
              WHEN p.ministry LIKE '%농림%' OR p.ministry LIKE '%농촌%' OR p.ministry LIKE '%축산%' THEN 'A_review'
              ELSE 'other'
            END AS ministry_group,
            CASE WHEN p.performer_type IN ('중소기업','중견기업','대기업') THEN 1 ELSE 0 END AS firm_performer,
            CASE WHEN p.performer_type = '대학' THEN 1 ELSE 0 END AS univ_performer,
            CASE WHEN p.performer_type = '출연연구소' THEN 1 ELSE 0 END AS gri_performer,
            COALESCE(part.n_part_rows, 0) AS n_part_rows,
            COALESCE(part.n_part_org_names, 0) AS n_part_org_names,
            COALESCE(part.part_firm, 0) AS part_firm,
            COALESCE(part.part_univ, 0) AS part_univ,
            COALESCE(part.part_gri, 0) AS part_gri,
            COALESCE(part.part_joint, 0) AS part_joint,
            COALESCE(part.part_entrust, 0) AS part_entrust,
            {c_strong} AS kw_strong,
            ({c_weak}) AND ({c_ctx}) AS kw_weak_context,
            {c_weak} AS kw_weak_raw,
            {l_purpose} AS kw_labor_purpose,
            {l_means} AS kw_labor_means
          FROM projects_v p
          LEFT JOIN part
            ON p.project_id = part.project_id AND p.perform_year = part.perform_year
        )
        SELECT
          project_id, perform_year, prov_header_variant, ministry, ministry_group,
          program_name, subprogram_name, continue_flag, lead_role, performer_type,
          firm_performer, univ_performer, gri_performer,
          region_name, rd_stage, org_name,
          cls1_major, cls1_mid, cls1_minor, bucket1, bucket2, bucket3,
          w1, w2, w3, app1, aw1, aw2, aw3,
          gov_krw, private_krw, total_krw,
          collab_firm, collab_univ, collab_gri,
          n_part_rows, n_part_org_names, part_firm, part_univ, part_gri, part_joint, part_entrust,
          kw_strong, kw_weak_context, kw_weak_raw, kw_labor_purpose, kw_labor_means,
          title,
          left(objective, 180) AS objective_head,
          CASE WHEN ministry_group IN ('A_core', 'A_historical_label') THEN 1 ELSE 0 END AS flag_a,
          CASE WHEN ministry_group = 'A_core' THEN 1 ELSE 0 END AS flag_a_core,
          CASE WHEN ministry_group = 'A_historical_label' THEN 1 ELSE 0 END AS flag_a_hist,
          CASE WHEN bucket1 IN ('agri', 'machinery') THEN 1 ELSE 0 END AS flag_b_strict,
          CASE WHEN bucket1 IN ('agri','machinery','forest','fishery','food','bundle_other') THEN 1 ELSE 0 END AS flag_b_broad,
          CASE WHEN app1 = '농업, 임업 및 어업' THEN 1 ELSE 0 END AS flag_app_bundle,
          CASE WHEN bucket1 = 'machinery'
                 OR (cls1_major IN ('농림수산식품', '농림.수산') AND (
                      cls1_minor LIKE '%자동화%' OR cls1_minor LIKE '%로봇%' OR cls1_minor LIKE '%생산 기계%'
                 ))
               THEN 1 ELSE 0 END AS flag_class_mech,
          CASE WHEN kw_strong OR kw_weak_context THEN 1 ELSE 0 END AS flag_c_keyword,
          CASE WHEN kw_labor_purpose THEN 1 ELSE 0 END AS flag_l_purpose,
          CASE WHEN kw_labor_means THEN 1 ELSE 0 END AS flag_l_means,
          CASE WHEN (COALESCE(w1,0)+COALESCE(w2,0)+COALESCE(w3,0)) BETWEEN 99.5 AND 100.5
               THEN gov_krw * (
                 (CASE WHEN bucket1 IN ('agri','machinery') THEN COALESCE(w1,0) ELSE 0 END)
                 + (CASE WHEN bucket2 IN ('agri','machinery') THEN COALESCE(w2,0) ELSE 0 END)
                 + (CASE WHEN bucket3 IN ('agri','machinery') THEN COALESCE(w3,0) ELSE 0 END)
               ) / 100.0
               ELSE NULL END AS gov_weighted_strict_krw
        FROM base
        """
    )
    con.execute(
        f"""
        COPY (
          SELECT * EXCLUDE (objective_head)
          FROM project_flags
          WHERE flag_a = 1 OR flag_b_broad = 1 OR flag_c_keyword = 1
             OR flag_l_purpose = 1 OR flag_l_means = 1 OR flag_app_bundle = 1
        ) TO '{(MART_DIR / "project_flags.parquet").as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    con.execute(
        f"""
        COPY (
          SELECT project_id, perform_year, ministry, ministry_group, program_name,
                 performer_type, cls1_major, cls1_mid, cls1_minor, bucket1,
                 gov_krw, flag_a, flag_b_strict, flag_b_broad, flag_class_mech,
                 flag_l_purpose, flag_l_means, title
          FROM project_flags
          WHERE flag_a = 1 OR flag_b_strict = 1 OR flag_b_broad = 1
        ) TO '{(MART_DIR / "agriculture_projects.parquet").as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )
    con.execute(
        f"""
        COPY (
          SELECT project_id, perform_year, ministry, program_name, performer_type,
                 cls1_mid, cls1_minor, bucket1, gov_krw, title,
                 flag_a, flag_b_strict, flag_class_mech, flag_l_purpose, flag_l_means,
                 CASE
                   WHEN flag_l_purpose = 1 AND flag_l_means = 1 THEN 'purpose_and_means'
                   WHEN flag_l_purpose = 1 THEN 'purpose_only'
                   WHEN flag_class_mech = 1 THEN 'official_class'
                   WHEN flag_l_means = 1 THEN 'means_only'
                   ELSE 'other'
                 END AS labor_set
          FROM project_flags
          WHERE (flag_a = 1 OR flag_b_strict = 1)
            AND (flag_l_purpose = 1 OR flag_l_means = 1 OR flag_class_mech = 1)
        ) TO '{(MART_DIR / "labor_saving_candidate_projects.parquet").as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )


def population_tables(con) -> None:
    sets = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n_national,
          ROUND(SUM(gov_krw)/1e8, 2) AS gov_national_eok,
          SUM(flag_a) AS n_a,
          ROUND(SUM(CASE WHEN flag_a=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_eok,
          SUM(flag_a_core) AS n_a_core,
          ROUND(SUM(CASE WHEN flag_a_core=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_core_eok,
          SUM(flag_a_hist) AS n_a_hist,
          ROUND(SUM(CASE WHEN flag_a_hist=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_hist_eok,
          SUM(flag_b_strict) AS n_b_strict,
          ROUND(SUM(CASE WHEN flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_b_strict_eok,
          SUM(flag_b_broad) AS n_b_broad,
          ROUND(SUM(CASE WHEN flag_b_broad=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_b_broad_eok,
          SUM(CASE WHEN flag_a=1 AND flag_b_strict=1 THEN 1 ELSE 0 END) AS n_a_and_b,
          ROUND(SUM(CASE WHEN flag_a=1 AND flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_and_b_eok,
          SUM(CASE WHEN flag_a=1 AND flag_b_strict=0 THEN 1 ELSE 0 END) AS n_a_only,
          ROUND(SUM(CASE WHEN flag_a=1 AND flag_b_strict=0 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_only_eok,
          SUM(CASE WHEN flag_a=0 AND flag_b_strict=1 THEN 1 ELSE 0 END) AS n_b_only,
          ROUND(SUM(CASE WHEN flag_a=0 AND flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_b_only_eok,
          SUM(CASE WHEN flag_a=0 AND flag_b_broad=0 AND flag_c_keyword=1 THEN 1 ELSE 0 END) AS n_c_outside_ab,
          ROUND(SUM(CASE WHEN flag_a=0 AND flag_b_broad=0 AND flag_c_keyword=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_c_outside_ab_eok,
          SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN 1 ELSE 0 END) AS n_a_or_b,
          ROUND(SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_or_b_eok,
          SUM(flag_app_bundle) AS n_app_bundle,
          ROUND(SUM(CASE WHEN flag_app_bundle=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_app_bundle_eok,
          SUM(CASE WHEN ministry_group='forest_ministry' THEN 1 ELSE 0 END) AS n_forest_min,
          ROUND(SUM(CASE WHEN ministry_group='forest_ministry' THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_forest_min_eok,
          SUM(CASE WHEN ministry_group='marine_ministry' THEN 1 ELSE 0 END) AS n_marine_min,
          ROUND(SUM(CASE WHEN ministry_group='marine_ministry' THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_marine_min_eok,
          SUM(CASE WHEN ministry_group='A_review' THEN 1 ELSE 0 END) AS n_a_review
        FROM project_flags
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "population_comparison.csv", sets)
    _write(QUALITY_DIR / "population_comparison.csv", sets)
    _write(TABLE_DIR / "population_overlap_by_year.csv", sets)

    codes = _fetch(
        con,
        """
        SELECT 'mid1' AS level, cls1_major AS major, cls1_mid AS name, bucket1 AS bucket,
               COUNT(*) AS n_projects, ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok,
               MIN(perform_year) AS year_min, MAX(perform_year) AS year_max
        FROM project_flags
        GROUP BY 1, 2, 3, 4
        HAVING bucket1 <> 'non_agri' OR cls1_major IN ('농림수산식품','농림.수산')
        ORDER BY gov_eok DESC
        """,
    )
    _write(TABLE_DIR / "agriculture_classification_codes.csv", codes)
    ministries = _fetch(
        con,
        """
        SELECT ministry, ministry_group, MIN(perform_year) AS year_min, MAX(perform_year) AS year_max,
               COUNT(*) AS n_projects, ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE ministry_group <> 'other'
        GROUP BY 1, 2
        ORDER BY gov_eok DESC
        """,
    )
    _write(TABLE_DIR / "ministry_mapping.csv", ministries)
    _write(QUALITY_DIR / "ministry_mapping.csv", ministries)

    samples = _fetch(
        con,
        """
        WITH tagged AS (
          SELECT *,
            CASE
              WHEN flag_a=1 AND flag_b_strict=0 AND flag_b_broad=0 THEN 'A_not_in_agri_class'
              WHEN flag_a=0 AND flag_b_strict=1 THEN 'B_strict_outside_ministry_A'
              WHEN flag_a=0 AND flag_b_broad=0 AND flag_c_keyword=1 THEN 'C_keyword_outside_A_and_B'
              WHEN flag_a=1 AND bucket1='food' THEN 'A_primary_class_food'
              WHEN flag_a=1 AND bucket1='forest' THEN 'A_primary_class_forest'
              WHEN ministry_group='forest_ministry' AND bucket1='agri' THEN 'forest_ministry_agri_class'
              ELSE NULL
            END AS sample_group
          FROM project_flags
        ),
        ranked AS (
          SELECT * FROM tagged WHERE sample_group IS NOT NULL
          QUALIFY row_number() OVER (PARTITION BY sample_group ORDER BY gov_krw DESC NULLS LAST) <= 8
        )
        SELECT sample_group, perform_year, project_id, ministry, program_name, performer_type,
               cls1_major, cls1_mid, cls1_minor, bucket1,
               ROUND(gov_krw/1e8, 2) AS gov_eok, title, objective_head
        FROM ranked
        ORDER BY sample_group, gov_eok DESC
        """,
    )
    _write(TABLE_DIR / "population_review_samples.csv", samples)


def eda_tables(con) -> None:
    inv = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n_national,
          ROUND(SUM(gov_krw)/1e8, 2) AS gov_national_eok,
          ROUND(MEDIAN(gov_krw)/1e8, 3) AS median_project_eok,
          ROUND(AVG(gov_krw)/1e8, 3) AS mean_project_eok,
          SUM(CASE WHEN continue_flag='신규' THEN 1 ELSE 0 END) AS n_new,
          SUM(CASE WHEN continue_flag='계속' THEN 1 ELSE 0 END) AS n_continue,
          SUM(flag_a) AS n_a,
          ROUND(SUM(CASE WHEN flag_a=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_a_eok,
          ROUND(MEDIAN(CASE WHEN flag_a=1 THEN gov_krw END)/1e8, 3) AS median_a_eok,
          SUM(flag_b_strict) AS n_b_strict,
          ROUND(SUM(CASE WHEN flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_b_strict_eok,
          ROUND(SUM(CASE WHEN flag_a=1 THEN gov_krw ELSE 0 END)/NULLIF(SUM(gov_krw),0), 4) AS share_a,
          ROUND(SUM(CASE WHEN flag_b_strict=1 THEN gov_krw ELSE 0 END)/NULLIF(SUM(gov_krw),0), 4) AS share_b_strict
        FROM project_flags
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "investment_by_year.csv", inv)

    by_min = _fetch(
        con,
        """
        SELECT perform_year AS year, ministry, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE flag_a = 1
        GROUP BY 1, 2 ORDER BY 1, 3 DESC
        """,
    )
    _write(TABLE_DIR / "ministry_investment_A.csv", by_min)

    programs = _fetch(
        con,
        """
        SELECT program_name, ministry,
               MIN(perform_year) AS year_min, MAX(perform_year) AS year_max,
               COUNT(*) AS n, ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE flag_a = 1
        GROUP BY 1, 2
        ORDER BY gov_eok DESC
        LIMIT 40
        """,
    )
    _write(TABLE_DIR / "top_programs_A.csv", programs)

    buckets = _fetch(
        con,
        """
        SELECT perform_year AS year, bucket1 AS bucket, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE cls1_major IN ('농림수산식품', '농림.수산')
        GROUP BY 1, 2 ORDER BY 1, 4 DESC
        """,
    )
    _write(TABLE_DIR / "tech_bucket_by_year.csv", buckets)

    # Diversity within the agri-food-forest-fishery major, using primary buckets.
    diversity = []
    by_year: dict[int, list[tuple[str, float]]] = {}
    for row in buckets:
        by_year.setdefault(row["year"], []).append((row["bucket"], float(row["gov_eok"] or 0)))
    for year, pairs in sorted(by_year.items()):
        total = sum(v for _, v in pairs)
        shares = [v / total for _, v in pairs if total and v > 0]
        hhi = sum(s * s for s in shares)
        entropy = -sum(s * math.log(s) for s in shares if s > 0)
        diversity.append(
            {
                "year": year,
                "scope": "primary_class_major_in_agri_bundle",
                "n_buckets": len(shares),
                "hhi": round(hhi, 4),
                "shannon_entropy": round(entropy, 4),
                "gov_eok": round(total, 2),
                "note": "분류 개편(2009·2018·2023 반영) 전후 범주 구성이 달라 HHI를 하나의 시계열 지수로 해석하지 않음",
            }
        )
    _write(TABLE_DIR / "tech_diversity_by_year.csv", diversity)

    performers = _fetch(
        con,
        """
        SELECT perform_year AS year, performer_type, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags WHERE flag_a = 1
        GROUP BY 1, 2 ORDER BY 1, 4 DESC
        """,
    )
    _write(TABLE_DIR / "performer_A_by_year.csv", performers)
    stage = _fetch(
        con,
        """
        SELECT perform_year AS year, rd_stage, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags WHERE flag_a = 1
        GROUP BY 1, 2 ORDER BY 1, 4 DESC
        """,
    )
    _write(TABLE_DIR / "stage_A_by_year.csv", stage)
    cross = _fetch(
        con,
        """
        SELECT bucket1 AS bucket, performer_type, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE flag_a = 1 AND perform_year BETWEEN 2018 AND 2024
        GROUP BY 1, 2 ORDER BY 1, 4 DESC
        """,
    )
    _write(TABLE_DIR / "bucket_by_performer_A_2018_2024.csv", cross)
    stage_bucket = _fetch(
        con,
        """
        SELECT bucket1 AS bucket, rd_stage, COUNT(*) AS n,
               ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE flag_b_broad = 1 AND perform_year BETWEEN 2018 AND 2024
        GROUP BY 1, 2
        """,
    )
    _write(TABLE_DIR / "bucket_by_stage_Bbroad_2018_2024.csv", stage_bucket)

    collab = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n,
          ROUND(AVG(CASE WHEN n_part_rows > 0 THEN 1.0 ELSE 0 END), 4) AS share_with_participant_rows,
          ROUND(AVG(n_part_rows), 3) AS mean_participant_rows,
          ROUND(AVG(firm_performer), 4) AS share_firm_performer,
          ROUND(AVG(CASE WHEN collab_firm='Y' OR part_firm=1 OR firm_performer=1 THEN 1.0 ELSE 0 END), 4) AS share_firm_involved,
          ROUND(AVG(CASE WHEN collab_firm='Y' THEN 1.0 ELSE 0 END), 4) AS share_flag_firm,
          ROUND(AVG(CASE WHEN part_firm=1 THEN 1.0 ELSE 0 END), 4) AS share_participant_firm,
          ROUND(AVG(CASE WHEN (univ_performer=1 OR collab_univ='Y' OR part_univ=1)
                          AND (firm_performer=1 OR collab_firm='Y' OR part_firm=1)
                        THEN 1.0 ELSE 0 END), 4) AS share_univ_firm,
          ROUND(AVG(CASE WHEN (gri_performer=1 OR collab_gri='Y' OR part_gri=1)
                          AND (firm_performer=1 OR collab_firm='Y' OR part_firm=1)
                        THEN 1.0 ELSE 0 END), 4) AS share_gri_firm,
          ROUND(AVG(CASE WHEN collab_firm IS NULL THEN 1.0 ELSE 0 END), 4) AS share_flag_firm_null,
          COUNT(DISTINCT org_name) AS n_org_names
        FROM project_flags
        WHERE flag_a = 1
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "collaboration_A_by_year.csv", collab)
    collab_b = _fetch(
        con,
        """
        SELECT bucket1 AS bucket,
          COUNT(*) AS n,
          ROUND(AVG(CASE WHEN n_part_rows>0 THEN 1.0 ELSE 0 END), 4) AS share_with_participant_rows,
          ROUND(AVG(firm_performer), 4) AS share_firm_performer,
          ROUND(AVG(CASE WHEN (univ_performer=1 OR part_univ=1 OR collab_univ='Y')
                          AND (firm_performer=1 OR part_firm=1 OR collab_firm='Y')
                        THEN 1.0 ELSE 0 END), 4) AS share_univ_firm
        FROM project_flags
        WHERE flag_b_broad = 1 AND perform_year BETWEEN 2018 AND 2024
        GROUP BY 1 ORDER BY n DESC
        """,
    )
    _write(TABLE_DIR / "collaboration_by_bucket_2018_2024.csv", collab_b)

    # Outcomes attached by project_id + project year. Occurrence year can differ.
    con.execute(
        """
        CREATE OR REPLACE TABLE outcome_links AS
        SELECT 'patent' AS outcome_type, project_id, project_year, outcome_year,
               ntis_outcome_id AS outcome_id,
               application_no AS natural_id,
               CASE WHEN country_code='KR' OR country='대한민국' THEN 'domestic' ELSE 'foreign' END AS geo,
               NULL::DOUBLE AS money_krw
        FROM patents_v
        UNION ALL
        SELECT 'publication', project_id, project_year, outcome_year, ntis_outcome_id, doi,
               NULL, NULL
        FROM publications_v
        UNION ALL
        SELECT 'technology_fee', project_id, project_year, outcome_year, ntis_outcome_id, contract_name,
               NULL, fee_krw
        FROM technology_fees_v
        UNION ALL
        SELECT 'commercialization', project_id, project_year, outcome_year, ntis_outcome_id, title,
               NULL, sales_krw
        FROM commercialization_v
        UNION ALL
        SELECT 'human_resource', project_id, project_year, outcome_year, ntis_outcome_id, hr_kind,
               NULL, NULL
        FROM human_resources_v
        UNION ALL
        SELECT 'asset_' || asset_type, project_id, project_year, outcome_year, NULL, asset_type,
               NULL, NULL
        FROM research_assets_v
        """
    )
    outcomes = _fetch(
        con,
        """
        SELECT o.outcome_year AS year, o.outcome_type,
          COUNT(*) AS n_links,
          COUNT(DISTINCT o.outcome_id) AS n_outcome_ids,
          COUNT(DISTINCT o.natural_id) AS n_natural_ids,
          COUNT(DISTINCT o.project_id) AS n_project_ids
        FROM outcome_links o
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
    )
    _write(TABLE_DIR / "outcomes_by_occurrence_year.csv", outcomes)
    outcomes_a = _fetch(
        con,
        """
        SELECT o.outcome_year AS year, o.outcome_type,
          COUNT(*) AS n_links,
          COUNT(DISTINCT o.outcome_id) AS n_outcome_ids,
          COUNT(DISTINCT o.natural_id) AS n_natural_ids,
          COUNT(DISTINCT p.project_id) AS n_projects_in_A
        FROM outcome_links o
        JOIN project_flags p
          ON o.project_id = p.project_id AND o.project_year = p.perform_year
        WHERE p.flag_a = 1
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
    )
    _write(TABLE_DIR / "outcomes_A_by_occurrence_year.csv", outcomes_a)
    outcomes_bucket = _fetch(
        con,
        """
        SELECT p.bucket1 AS bucket, o.outcome_type,
          COUNT(*) AS n_links,
          COUNT(DISTINCT o.natural_id) AS n_natural_ids
        FROM outcome_links o
        JOIN project_flags p
          ON o.project_id = p.project_id AND o.project_year = p.perform_year
        WHERE p.flag_b_broad = 1 AND p.perform_year BETWEEN 2016 AND 2024
        GROUP BY 1, 2
        """,
    )
    _write(TABLE_DIR / "outcomes_by_bucket_project_years_2016_2024.csv", outcomes_bucket)
    outcomes_actor = _fetch(
        con,
        """
        SELECT p.performer_type, o.outcome_type, COUNT(*) AS n_links,
               COUNT(DISTINCT o.natural_id) AS n_natural_ids
        FROM outcome_links o
        JOIN project_flags p
          ON o.project_id = p.project_id AND o.project_year = p.perform_year
        WHERE p.flag_a = 1 AND p.perform_year BETWEEN 2016 AND 2024
        GROUP BY 1, 2
        """,
    )
    _write(TABLE_DIR / "outcomes_by_performer_A_2016_2024.csv", outcomes_actor)

    intensity = _fetch(
        con,
        """
        WITH pat AS (
          SELECT project_id, project_year,
            COUNT(*) AS n_links,
            COUNT(DISTINCT application_no) AS n_apps,
            COUNT(DISTINCT CASE WHEN country_code='KR' OR country='대한민국' THEN application_no END) AS n_kr_apps,
            MIN(outcome_year) AS first_outcome_year
          FROM patents_v
          WHERE application_no IS NOT NULL
          GROUP BY 1, 2
        ),
        pub AS (
          SELECT project_id, project_year, COUNT(*) AS n_pub_links,
                 COUNT(DISTINCT ntis_outcome_id) AS n_pub_ids
          FROM publications_v
          GROUP BY 1, 2
        ),
        com AS (
          SELECT project_id, project_year, COUNT(*) AS n_com_links
          FROM commercialization_v
          GROUP BY 1, 2
        )
        SELECT p.perform_year AS project_year,
          COUNT(*) AS n_projects,
          ROUND(SUM(p.gov_krw)/1e8, 2) AS gov_eok,
          SUM(CASE WHEN pat.n_links > 0 THEN 1 ELSE 0 END) AS n_with_patent,
          SUM(CASE WHEN pub.n_pub_links > 0 THEN 1 ELSE 0 END) AS n_with_publication,
          SUM(CASE WHEN com.n_com_links > 0 THEN 1 ELSE 0 END) AS n_with_commercialization,
          SUM(COALESCE(pat.n_kr_apps, 0)) AS n_kr_application_numbers,
          SUM(COALESCE(pub.n_pub_ids, 0)) AS n_publication_ids,
          ROUND(SUM(COALESCE(pat.n_kr_apps, 0)) / NULLIF(SUM(p.gov_krw)/1e9, 0), 3) AS kr_apps_per_1e9_krw,
          ROUND(SUM(COALESCE(pub.n_pub_ids, 0)) / NULLIF(SUM(p.gov_krw)/1e9, 0), 3) AS pubs_per_1e9_krw,
          ROUND(AVG(pat.first_outcome_year - p.perform_year), 2) AS mean_years_project_to_first_patent_outcome
        FROM project_flags p
        LEFT JOIN pat ON p.project_id = pat.project_id AND p.perform_year = pat.project_year
        LEFT JOIN pub ON p.project_id = pub.project_id AND p.perform_year = pub.project_year
        LEFT JOIN com ON p.project_id = com.project_id AND p.perform_year = com.project_year
        WHERE p.flag_a = 1
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "funding_outcome_intensity_A.csv", intensity)
    intensity_firm = _fetch(
        con,
        """
        WITH pat AS (
          SELECT project_id, project_year, COUNT(DISTINCT application_no) AS n_apps
          FROM patents_v WHERE application_no IS NOT NULL
          GROUP BY 1, 2
        )
        SELECT CASE WHEN firm_performer=1 THEN 'firm_performer' ELSE 'non_firm_performer' END AS performer_group,
          COUNT(*) AS n_projects,
          ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok,
          SUM(CASE WHEN COALESCE(pat.n_apps,0)>0 THEN 1 ELSE 0 END) AS n_with_patent,
          ROUND(AVG(CASE WHEN n_part_rows>0 THEN 1.0 ELSE 0 END), 4) AS share_with_participant_rows
        FROM project_flags p
        LEFT JOIN pat ON p.project_id = pat.project_id AND p.perform_year = pat.project_year
        WHERE flag_a = 1 AND perform_year BETWEEN 2016 AND 2020
        GROUP BY 1
        """,
    )
    _write(TABLE_DIR / "intensity_by_firm_A_cohort_2016_2020.csv", intensity_firm)


def labor_tables(con) -> None:
    overlap = _fetch(
        con,
        """
        SELECT
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 THEN 1 ELSE 0 END) AS n_purpose,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_purpose_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_means=1 THEN 1 ELSE 0 END) AS n_means,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_means=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_means_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 AND flag_l_means=1 THEN 1 ELSE 0 END) AS n_both,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 AND flag_l_means=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_both_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 THEN 1 ELSE 0 END) AS n_class_mech,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_class_mech_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 AND flag_l_purpose=1 THEN 1 ELSE 0 END) AS n_class_and_purpose,
          SUM(CASE WHEN flag_l_means=1 AND flag_a=0 AND flag_b_strict=0 THEN 1 ELSE 0 END) AS n_means_outside_agri_pop
        FROM project_flags
        """,
    )
    _write(TABLE_DIR / "labor_saving_overlap.csv", overlap)
    trends = _fetch(
        con,
        """
        SELECT perform_year AS year,
          SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN 1 ELSE 0 END) AS n_agri_pop,
          ROUND(SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_agri_pop_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 THEN 1 ELSE 0 END) AS n_purpose,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_purpose_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_means=1 THEN 1 ELSE 0 END) AS n_means,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_means=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_means_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 AND flag_l_means=1 THEN 1 ELSE 0 END) AS n_both,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 AND flag_l_means=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_both_eok,
          SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 THEN 1 ELSE 0 END) AS n_class_mech,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_class_mech_eok,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_l_purpose=1 THEN gov_krw ELSE 0 END)
                / NULLIF(SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN gov_krw ELSE 0 END), 0), 4) AS share_purpose,
          ROUND(SUM(CASE WHEN (flag_a=1 OR flag_b_strict=1) AND flag_class_mech=1 THEN gov_krw ELSE 0 END)
                / NULLIF(SUM(CASE WHEN flag_a=1 OR flag_b_strict=1 THEN gov_krw ELSE 0 END), 0), 4) AS share_class_mech
        FROM project_flags
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "labor_saving_trends.csv", trends)
    who = _fetch(
        con,
        """
        SELECT
          CASE
            WHEN flag_l_purpose=1 AND flag_l_means=1 THEN 'purpose_and_means'
            WHEN flag_l_purpose=1 THEN 'purpose_only'
            WHEN flag_class_mech=1 THEN 'official_class_only'
            WHEN flag_l_means=1 THEN 'means_only'
          END AS labor_set,
          ministry, performer_type,
          COUNT(*) AS n, ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok
        FROM project_flags
        WHERE (flag_a=1 OR flag_b_strict=1)
          AND (flag_l_purpose=1 OR flag_l_means=1 OR flag_class_mech=1)
        GROUP BY 1, 2, 3
        ORDER BY 1, gov_eok DESC
        """,
    )
    _write(TABLE_DIR / "labor_saving_by_actor.csv", who)
    samples = _fetch(
        con,
        """
        WITH tagged AS (
          SELECT *,
            CASE
              WHEN flag_l_purpose=1 AND flag_l_means=1 THEN 'purpose_and_means'
              WHEN flag_l_purpose=1 THEN 'purpose_only'
              WHEN flag_l_means=1 AND flag_class_mech=0 THEN 'means_only_not_class'
              WHEN flag_class_mech=1 AND flag_l_purpose=0 AND flag_l_means=0 THEN 'class_without_keywords'
              ELSE NULL
            END AS sample_group
          FROM project_flags
          WHERE flag_a=1 OR flag_b_strict=1
        )
        SELECT sample_group, perform_year, project_id, ministry, performer_type, program_name,
               cls1_mid, cls1_minor, ROUND(gov_krw/1e8, 2) AS gov_eok, title, objective_head
        FROM tagged
        WHERE sample_group IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY sample_group ORDER BY gov_krw DESC NULLS LAST) <= 10
        ORDER BY sample_group, gov_eok DESC
        """,
    )
    _write(TABLE_DIR / "labor_saving_review_samples.csv", samples)
    # Outcome attachment for labor sets, descriptive only.
    labor_out = _fetch(
        con,
        """
        WITH lab AS (
          SELECT project_id, perform_year, gov_krw,
            CASE
              WHEN flag_l_purpose=1 AND flag_l_means=1 THEN 'purpose_and_means'
              WHEN flag_l_purpose=1 THEN 'purpose_only'
              WHEN flag_class_mech=1 THEN 'official_class'
              WHEN flag_l_means=1 THEN 'means_only'
            END AS labor_set
          FROM project_flags
          WHERE (flag_a=1 OR flag_b_strict=1)
            AND (flag_l_purpose=1 OR flag_l_means=1 OR flag_class_mech=1)
        ),
        pat AS (
          SELECT project_id, project_year, COUNT(DISTINCT application_no) AS n_apps
          FROM patents_v WHERE application_no IS NOT NULL GROUP BY 1, 2
        ),
        com AS (
          SELECT project_id, project_year, COUNT(*) AS n_com FROM commercialization_v GROUP BY 1, 2
        )
        SELECT lab.labor_set, COUNT(*) AS n,
          ROUND(SUM(lab.gov_krw)/1e8, 2) AS gov_eok,
          SUM(CASE WHEN COALESCE(pat.n_apps,0)>0 THEN 1 ELSE 0 END) AS n_with_patent,
          SUM(CASE WHEN COALESCE(com.n_com,0)>0 THEN 1 ELSE 0 END) AS n_with_commercialization,
          ROUND(AVG(p.firm_performer), 4) AS share_firm_performer,
          ROUND(AVG(CASE WHEN p.part_firm=1 OR p.collab_firm='Y' THEN 1.0 ELSE 0 END), 4) AS share_firm_participant_or_flag
        FROM lab
        JOIN project_flags p USING (project_id, perform_year)
        LEFT JOIN pat ON lab.project_id = pat.project_id AND lab.perform_year = pat.project_year
        LEFT JOIN com ON lab.project_id = com.project_id AND lab.perform_year = com.project_year
        GROUP BY 1
        """,
    )
    _write(TABLE_DIR / "labor_saving_outcomes.csv", labor_out)


def patent_tables(con) -> None:
    quality = _fetch(
        con,
        """
        SELECT prov_file_year AS file_year,
          COUNT(*) AS n_rows,
          SUM(CASE WHEN application_no IS NULL THEN 1 ELSE 0 END) AS n_app_null,
          SUM(CASE WHEN register_no IS NULL THEN 1 ELSE 0 END) AS n_reg_null,
          COUNT(DISTINCT application_no) AS n_distinct_app,
          COUNT(DISTINCT register_no) AS n_distinct_reg,
          COUNT(DISTINCT ntis_outcome_id) AS n_distinct_ntis_id,
          SUM(CASE WHEN country_code='KR' OR country='대한민국' THEN 1 ELSE 0 END) AS n_domestic_rows,
          SUM(CASE WHEN right_type LIKE '%출원%' THEN 1 ELSE 0 END) AS n_application_type,
          SUM(CASE WHEN right_type LIKE '%등록%' THEN 1 ELSE 0 END) AS n_grant_type
        FROM patents_v
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "patent_identifier_quality.csv", quality)
    _write(QUALITY_DIR / "patent_identifier_quality.csv", quality)
    multi = _fetch(
        con,
        """
        SELECT
          (SELECT COUNT(*) FROM (
              SELECT application_no FROM patents_v
              WHERE application_no IS NOT NULL
              GROUP BY 1 HAVING COUNT(DISTINCT project_id) > 1
          )) AS application_numbers_linked_to_multiple_projects,
          (SELECT COUNT(*) FROM (
              SELECT application_no FROM patents_v
              WHERE application_no IS NOT NULL GROUP BY 1
          )) AS distinct_application_numbers,
          (SELECT COUNT(*) FROM patents_v) AS patent_rows,
          (SELECT MIN(outcome_year) FROM patents_v) AS min_outcome_year,
          (SELECT MAX(outcome_year) FROM patents_v) AS max_outcome_year,
          (SELECT MIN(project_year) FROM patents_v) AS min_project_year,
          (SELECT MAX(project_year) FROM patents_v) AS max_project_year
        """,
    )
    _write(TABLE_DIR / "patent_linkage_summary.csv", multi)
    formats = _fetch(
        con,
        """
        SELECT
          CASE
            WHEN application_no IS NULL THEN 'null'
            WHEN regexp_matches(application_no, '^[0-9]{10,14}$') THEN 'digits_10_14'
            WHEN regexp_matches(application_no, '^[0-9]{6,9}$') THEN 'digits_6_9'
            WHEN application_no LIKE '%-%' THEN 'contains_hyphen'
            ELSE 'other'
          END AS app_pattern,
          COUNT(*) AS n
        FROM patents_v
        GROUP BY 1 ORDER BY n DESC
        """,
    )
    _write(TABLE_DIR / "patent_application_number_patterns.csv", formats)
    region = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n_a,
          SUM(CASE WHEN region_name IS NULL THEN 1 ELSE 0 END) AS n_region_null,
          COUNT(DISTINCT region_name) AS n_regions
        FROM project_flags WHERE flag_a = 1
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write(TABLE_DIR / "region_coverage_A.csv", region)
    (TABLE_DIR / "analysis_headline.json").write_text(
        json.dumps({"patent_linkage_summary": multi, "labor_overlap_written": True}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_rule_docs() -> None:
    rules = """# 농업 R&D 모집단 규칙

금액은 명목 원이며 표에서는 억원으로 적는다. 정부연구비는 과제 행의 `정부지원연구개발비(원)`(2001–2021년 헤더는 `정부연구비(원)`)이다. 2022–2023년 농식품부·농촌진흥청 합계가 KISTEP 조사·분석 집행액과 일치한다.

분석에 쓰는 모집단은 둘이다. 부처 중심과 기술 중심. 문서에서는 이 이름을 쓴다.

## 부처 중심

| 구분 | 관측된 부처명 | 처리 |
|---|---|---|
| 포함 | 농촌진흥청, 농림축산식품부 | 포함 |
| 과거 라벨 | 농림수산식품부 (파일상 2001–2012) | 포함. `농림부`라는 문자열은 없다 |
| 제외 | 산림청, 해양수산부, 해양경찰청, 국토해양부, 식품의약품안전처, 식품의약품안전청 | 모집단에 넣지 않음 |

기간은 2001–2024년이다. `농림수산식품부` 라벨이 2008년 이전에도 있다. 법적 부처명으로 되돌리지 않는다.

부처 소속만으로 농업기술 과제라고 두지 않는다. 2024년 부처 중심이면서 기술 중심이 아닌 정부연구비는 2,881억 원(348건)이다. 그중 1,538억 원은 대분류가 농업 계열이 아니다.

## 기술 중심

주분류 대분류가 `농림.수산`(2002–2009) 또는 `농림수산식품`(2010–2024)이고, 중분류가 다음인 과제만 넣는다.

- 작물, 원예, 축산, 동물자원, 농생물, 농화학, 수의, 농업환경, 잠사
- 농업기계, 농공

대분류가 `기계`인 국방·산업 기계는 넣지 않는다. 정부연구비는 그 과제 전액을 둔다.

비교 가능한 시작은 2006년이다. 2002–2005년 중분류는 `농림.수산` 하나라 기술 중심 금액이 0이다. 투자가 없던 해가 아니다.

같은 대분류 안의 식품, 산림, 수산, 미분화는 기술 중심에 넣지 않는다. 2024년 그 금액은 식품 1,372억 원, 산림 1,022억 원, 수산 969억 원, 미분화 2,372억 원이다.

적용분야 `농업, 임업 및 어업`은 한 라벨이라 모집단으로 쓰지 않는다. 2009년 전에는 비어 있다.

중분류를 나누는 순서는 코드에 있다. 미분화(`농림.수산`, `기타`, `달리 분류되지 않`)를 수산보다 먼저 가른다.

2009·2018·2023년 개편은 제공자 유의문에 적혀 있다. 공식 대응표가 없어 코드를 하나로 합치지 않았다.

## 2024년 겹침

| 집합 | 정부연구비(억원) | 과제 수 |
|---|---:|---:|
| 부처 중심 | 9,035 | 1,663 |
| 기술 중심 | 8,102 | 2,375 |
| 둘 다 | 6,155 | 1,315 |
| 부처 중심만 | 2,881 | 348 |
| 기술 중심만 | 1,947 | 1,060 |

기술 중심이면서 부처 중심이 아닌 금액이 큰 곳은 과학기술정보통신부, 다부처, 교육부, 중소벤처기업부, 산업통상자원부이다.

가중치 합이 100인 행만 농업·농기계 슬롯으로 나눈 2024년 금액은 8,059억 원으로, 전액 8,102억 원과 거의 같다.

## 문장 후보는 모집단이 아니다

과제명, 연구목표, 연구내용의 농업·농기계·스마트팜 키워드는 검토 목록으로만 남긴다. 투자 추이와 비중의 분모에 넣지 않는다.
"""
    (DOCS_DIR / "agriculture_population_rules.md").write_text(rules, encoding="utf-8")
    labor = """# 노동절감형 후보 규칙

확정 분류가 아니다. 분모는 부처 중심 또는 기술 중심 과제이다. 그 밖에서 잡힌 기술 수단 키워드는 산업 로봇 등 오탐 가능성을 보기 위한 대조군으로만 센다.

## 직접 목적 표현

노동력 부족, 인력 부족, 노동절감, 노동시간 단축, 작업부담 경감, 농업인 고령화, 인건비 절감, 농작업 효율화.
띄어쓰기만 다른 형태를 같은 표현으로 포함했다.

## 기술 수단 표현

기계화, 자동화, 로봇, 무인, 자율주행, 자동 수확, 자동 제초, 자동 방제, 자동 파종.
이 단어가 있다고 노동절감 목적이라고 두지 않는다.

## 공식 분류

주분류 버킷 machinery, 또는 소분류에 자동화·로봇·생산 기계가 있는 과제.
소분류는 2016년 이후만 채워진다.

## 집합

- 목적 키워드
- 수단 키워드
- 둘 다
- 공식 분류
- 분류에는 있으나 목적·수단 키워드가 없는 경계 사례

변수 M의 최종 정의는 정하지 않는다. 측정 가능성은 `government_rd_variable_feasibility.md`에 적는다.
"""
    (DOCS_DIR / "labor_saving_candidate_rules.md").write_text(labor, encoding="utf-8")


def cross_ministry_table(con) -> None:
    """Other-ministry share of government R&D by primary mid class and year.

    Denominator: projects whose primary mid is in the agri or machinery bucket.
    Numerator: those whose ministry is outside 부처 중심.
    Labels are not crosswalked across classification revisions.
    """
    rows = _fetch(
        con,
        """
        SELECT
          perform_year AS year,
          bucket1 AS bucket,
          cls1_mid,
          COUNT(*) AS n,
          ROUND(SUM(gov_krw)/1e8, 2) AS gov_total_eok,
          ROUND(SUM(CASE WHEN flag_a=0 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_other_eok,
          ROUND(SUM(CASE WHEN flag_a=1 THEN gov_krw ELSE 0 END)/1e8, 2) AS gov_ministry_eok,
          ROUND(
            SUM(CASE WHEN flag_a=0 THEN gov_krw ELSE 0 END) / NULLIF(SUM(gov_krw), 0),
            4
          ) AS other_share
        FROM project_flags
        WHERE bucket1 IN ('agri', 'machinery') AND perform_year >= 2006
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
        """,
    )
    _write(TABLE_DIR / "cross_ministry_share_by_mid.csv", rows)


def main() -> None:
    ensure_dirs()
    con = connect()
    register_views(con)
    print("building flags (text scan)", flush=True)
    build_flags(con)
    print("population", flush=True)
    population_tables(con)
    print("eda", flush=True)
    eda_tables(con)
    print("labor", flush=True)
    labor_tables(con)
    print("patents", flush=True)
    patent_tables(con)
    print("cross ministry", flush=True)
    cross_ministry_table(con)
    write_rule_docs()
    con.close()
    print("analyze done", flush=True)


if __name__ == "__main__":
    main()
