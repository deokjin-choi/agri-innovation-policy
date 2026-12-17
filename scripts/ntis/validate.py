"""Build DuckDB views and write structural validation outputs.

Validation uses only columns observed in the bulk files. Funding is not
interpreted as a multi-year stock. Joint and outcome rows are not folded
into the project funding sum.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import connect, register_views  # noqa: E402
from ntislib import DOCS_DIR, META_DIR, PII_NAME_RE, QUALITY_DIR, ensure_dirs  # noqa: E402

KISTEP = [
    # year, ministry or ALL, metric, value, unit, note
    (2022, "ALL", "projects", 76052, "count", "KISTEP 2023 조사분석 1-2 전체 세부과제"),
    (2023, "ALL", "projects", 71804, "count", "KISTEP 2023 조사분석 1-2 전체 세부과제"),
    (2022, "농림축산식품부", "projects", 1624, "count", "KISTEP 2023 조사분석 1-2"),
    (2022, "농림축산식품부", "gov_eok", 2662, "억원", "KISTEP 2023 조사분석 1-2 집행액"),
    (2023, "농림축산식품부", "projects", 1347, "count", "KISTEP 2023 조사분석 1-2"),
    (2023, "농림축산식품부", "gov_eok", 2535, "억원", "KISTEP 2023 조사분석 1-2 집행액"),
    (2022, "농촌진흥청", "projects", 4676, "count", "KISTEP 2023 조사분석 1-2"),
    (2022, "농촌진흥청", "gov_eok", 8124, "억원", "KISTEP 2023 조사분석 1-2 집행액"),
    (2023, "농촌진흥청", "projects", 1567, "count", "KISTEP 2023 조사분석 1-2"),
    (2023, "농촌진흥청", "gov_eok", 8777, "억원", "KISTEP 2023 조사분석 1-2 집행액"),
]


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _fetch(con, sql: str) -> list[dict]:
    rel = con.execute(sql)
    cols = [c[0] for c in rel.description]
    return [dict(zip(cols, row)) for row in rel.fetchall()]


def _md_table(rows: list[dict], cols: list[str] | None = None) -> str:
    if not rows:
        return "_행 없음_\n"
    cols = cols or list(rows[0].keys())
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
    for row in rows:
        lines.append("| " + " | ".join("" if row.get(c) is None else str(row.get(c)) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def field_inventory(con: duckdb.DuckDBPyConnection) -> None:
    tables = _fetch(
        con,
        """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema='main' AND table_type='VIEW'
          AND table_name IN (
            'projects','participants','patents','publications',
            'technology_fees','commercialization','human_resources','research_assets'
          )
        ORDER BY 1
        """,
    )
    rows = []
    coverage = []
    for t in tables:
        name = t["table_name"]
        cols = _fetch(con, f"DESCRIBE {name}")
        col_names = [c["column_name"] for c in cols]
        pieces = ["COUNT(*) AS n"]
        for i, col in enumerate(col_names):
            q = '"' + col.replace('"', '""') + '"'
            pieces.append(f"COUNT({q}) AS nn_{i}")
            if any(k in col for k in ("요약", "키워드", "내용", "목표", "효과")):
                pieces.append(f"CAST(NULL AS BIGINT) AS u_{i}")
                pieces.append(f"avg(length({q})) AS len_{i}")
            else:
                pieces.append(f"approx_count_distinct({q}) AS u_{i}")
                pieces.append(f"CAST(NULL AS DOUBLE) AS len_{i}")
        stats = con.execute(f"SELECT {', '.join(pieces)} FROM {name}").fetchone()
        n = stats[0] or 0
        for i, col in enumerate(col_names):
            nn = stats[1 + i * 3]
            uniq = stats[2 + i * 3]
            avg_len = stats[3 + i * 3]
            null_rate = None if not n else round(1 - (nn or 0) / n, 6)
            sample = ""
            sensitive = bool(PII_NAME_RE.search(col))
            if (
                not sensitive
                and uniq is not None
                and uniq <= 25
                and not col.startswith("prov_")
                and "연구비" not in col
                and "(원)" not in col
            ):
                q = '"' + col.replace('"', '""') + '"'
                vals = con.execute(
                    f"""
                    SELECT {q} AS v, COUNT(*) c FROM {name}
                    WHERE {q} IS NOT NULL
                    GROUP BY 1 ORDER BY c DESC LIMIT 5
                    """
                ).fetchall()
                sample = " | ".join(str(v[0])[:60] for v in vals)
            rows.append(
                {
                    "table": name,
                    "column": col,
                    "n_rows": n,
                    "n_nonnull": nn,
                    "null_rate": null_rate,
                    "approx_nunique": uniq,
                    "avg_length": None if avg_len is None else round(avg_len, 1),
                    "sample_non_sensitive": sample,
                    "sample_suppressed": sensitive,
                }
            )
        if "prov_file_year" in col_names and name == "projects":
            pass
    _write_csv(META_DIR / "field_inventory.csv", rows)
    _write_csv(QUALITY_DIR / "field_inventory.csv", rows)

    # Presence of canonical project columns is complete after position mapping.
    # Coverage here is non-null rate by file year for the analysis fields.
    if con.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name='projects_v'").fetchone()[0]:
        coverage = _fetch(
            con,
            """
            SELECT perform_year AS year,
              COUNT(*) AS n_projects,
              ROUND(AVG(CASE WHEN project_id IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_project_id,
              ROUND(AVG(CASE WHEN ministry IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_ministry,
              ROUND(AVG(CASE WHEN gov_krw IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_gov,
              ROUND(AVG(CASE WHEN cls1_major IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_cls_major,
              ROUND(AVG(CASE WHEN cls1_mid IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_cls_mid,
              ROUND(AVG(CASE WHEN cls1_minor IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_cls_minor,
              ROUND(AVG(CASE WHEN app1 IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_app1,
              ROUND(AVG(CASE WHEN performer_type IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_performer,
              ROUND(AVG(CASE WHEN title IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_title,
              ROUND(AVG(CASE WHEN objective IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_objective,
              ROUND(AVG(CASE WHEN content IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_content,
              ROUND(AVG(CASE WHEN region_name IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_region,
              ROUND(AVG(CASE WHEN local_name IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_local,
              ROUND(AVG(CASE WHEN collab_firm IS NULL THEN 1 ELSE 0 END), 4) AS null_rate_collab_firm,
              ROUND(SUM(gov_krw)/1e8, 1) AS gov_eok,
              ROUND(SUM(total_krw)/1e8, 1) AS total_eok,
              ROUND(SUM(private_krw)/1e8, 1) AS private_eok
            FROM projects_v
            GROUP BY 1 ORDER BY 1
            """,
        )
        _write_csv(META_DIR / "field_coverage_by_year.csv", coverage)
        _write_csv(QUALITY_DIR / "coverage_by_year.csv", coverage)


def schema_changes() -> None:
    path = META_DIR / "schema_mapping.csv"
    if not path.exists():
        return
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    # One row per dataset-year-sheet: how many labels differ from the canonical name.
    grouped: dict[tuple, dict] = {}
    for r in rows:
        key = (r["dataset"], r["file_year"], r["sheet"], r["header_variant"])
        g = grouped.setdefault(
            key,
            {
                "dataset": r["dataset"],
                "file_year": r["file_year"],
                "sheet": r["sheet"],
                "header_variant": r["header_variant"],
                "n_columns": 0,
                "n_labels_differ_from_canonical": 0,
                "mapping_method": r["mapping_method"],
            },
        )
        g["n_columns"] += 1
        if str(r.get("names_differ")).lower() in ("true", "1"):
            g["n_labels_differ_from_canonical"] += 1
    out = sorted(grouped.values(), key=lambda r: (r["dataset"], r["file_year"], r["sheet"]))
    _write_csv(META_DIR / "schema_changes_by_year.csv", out)
    _write_csv(QUALITY_DIR / "schema_changes_by_year.csv", out)


def project_and_funding(con) -> dict:
    key_rows = _fetch(
        con,
        """
        WITH base AS (
          SELECT perform_year,
            COUNT(*) AS n_rows,
            COUNT(DISTINCT project_id) AS n_ids,
            SUM(CASE WHEN project_id IS NULL THEN 1 ELSE 0 END) AS null_ids,
            SUM(CASE WHEN CAST(perform_year AS VARCHAR) IS DISTINCT FROM prov_file_year THEN 1 ELSE 0 END) AS year_file_mismatch
          FROM projects_v GROUP BY 1
        ),
        dups AS (
          SELECT perform_year, COUNT(*) AS n_duplicate_keys
          FROM (
            SELECT perform_year, project_id
            FROM projects_v
            GROUP BY 1, 2
            HAVING COUNT(*) > 1
          )
          GROUP BY 1
        )
        SELECT b.*, COALESCE(d.n_duplicate_keys, 0) AS n_duplicate_keys
        FROM base b LEFT JOIN dups d USING (perform_year)
        ORDER BY 1
        """,
    )
    _write_csv(META_DIR / "project_key_validation.csv", key_rows)
    _write_csv(QUALITY_DIR / "project_key_validation.csv", key_rows)

    link = _fetch(
        con,
        """
        WITH usable AS (
          SELECT * FROM projects_v
          WHERE prev_project_id IS NOT NULL
        )
        SELECT
          (SELECT COUNT(*) FROM projects_v) AS n_rows,
          (SELECT COUNT(DISTINCT project_id) FROM projects_v) AS n_distinct_ids,
          (SELECT COUNT(*) FROM (
              SELECT project_id FROM projects_v
              GROUP BY 1 HAVING COUNT(DISTINCT perform_year) > 1
          )) AS ids_spanning_years,
          (SELECT COUNT(*) FROM usable) AS rows_with_prev_id,
          (SELECT COUNT(*) FROM usable u
            WHERE EXISTS (
              SELECT 1 FROM projects_v p
              WHERE p.project_id = u.prev_project_id
                AND p.perform_year = u.perform_year - 1
            )
          ) AS prev_id_matches_prior_year,
          (SELECT COUNT(*) FROM projects_v
            WHERE umbrella_project_id IS NOT NULL AND umbrella_project_id = project_id
          ) AS umbrella_equals_self,
          (SELECT COUNT(*) FROM projects_v
            WHERE umbrella_project_id IS NOT NULL AND umbrella_project_id <> project_id
          ) AS umbrella_differs
        """,
    )
    flags = _fetch(
        con,
        """
        SELECT continue_flag, lead_role, COUNT(*) AS n
        FROM projects_v
        GROUP BY 1, 2
        ORDER BY n DESC
        LIMIT 40
        """,
    )
    _write_csv(QUALITY_DIR / "continue_and_role_values.csv", flags)

    funding = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n,
          ROUND(SUM(gov_krw)/1e8, 2) AS gov_eok,
          ROUND(SUM(private_krw)/1e8, 2) AS private_eok,
          ROUND(SUM(total_krw)/1e8, 2) AS total_eok,
          ROUND(SUM(entrust_on_project_krw)/1e8, 2) AS entrust_on_project_eok,
          SUM(CASE WHEN gov_krw > total_krw + 1 THEN 1 ELSE 0 END) AS gov_gt_total,
          SUM(CASE WHEN gov_krw IS NULL THEN 1 ELSE 0 END) AS gov_null,
          ROUND(MEDIAN(CASE WHEN date_diff('day', period_start, period_end) > 400 THEN gov_krw/NULLIF(total_krw,0) END), 3) AS median_gov_over_total_multiyear,
          ROUND(MEDIAN(CASE WHEN date_diff('day', period_start, period_end) <= 400 THEN gov_krw/NULLIF(total_krw,0) END), 3) AS median_gov_over_total_single_year,
          SUM(CASE WHEN date_diff('day', period_start, period_end) > 400 THEN 1 ELSE 0 END) AS n_period_over_400d,
          ROUND(AVG(length(content)), 1) AS avg_content_chars,
          ROUND(quantile_cont(length(content), 0.5), 1) AS p50_content_chars
        FROM projects_v
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write_csv(QUALITY_DIR / "funding_by_year.csv", funding)

    weight = _fetch(
        con,
        """
        SELECT perform_year AS year,
          COUNT(*) AS n,
          SUM(CASE WHEN abs(COALESCE(w1,0)+COALESCE(w2,0)+COALESCE(w3,0)-100) < 0.11 THEN 1 ELSE 0 END) AS std_weight_sum_100,
          SUM(CASE WHEN w1 IS NULL AND w2 IS NULL AND w3 IS NULL THEN 1 ELSE 0 END) AS std_weight_all_null,
          SUM(CASE WHEN abs(COALESCE(aw1,0)+COALESCE(aw2,0)+COALESCE(aw3,0)-100) < 0.11 THEN 1 ELSE 0 END) AS app_weight_sum_100,
          SUM(CASE WHEN aw1 IS NULL AND aw2 IS NULL AND aw3 IS NULL THEN 1 ELSE 0 END) AS app_weight_all_null
        FROM projects_v
        GROUP BY 1 ORDER BY 1
        """,
    )
    _write_csv(QUALITY_DIR / "weight_sum_by_year.csv", weight)

    kistep_rows = []
    for year, ministry, metric, value, unit, note in KISTEP:
        if ministry == "ALL":
            got = con.execute(
                "SELECT COUNT(*), SUM(gov_krw)/1e8 FROM projects_v WHERE perform_year = ?",
                [year],
            ).fetchone()
            observed = got[0] if metric == "projects" else got[1]
        else:
            got = con.execute(
                """
                SELECT COUNT(*), SUM(gov_krw)/1e8 FROM projects_v
                WHERE perform_year = ? AND ministry = ?
                """,
                [year, ministry],
            ).fetchone()
            observed = got[0] if metric == "projects" else got[1]
        obs = None if observed is None else (int(observed) if metric == "projects" else round(float(observed), 1))
        diff = None if obs is None else round(obs - value, 1)
        kistep_rows.append(
            {
                "year": year,
                "scope": ministry,
                "metric": metric,
                "kistep_value": value,
                "observed_value": obs,
                "observed_minus_kistep": diff,
                "unit": unit,
                "kistep_note": note,
            }
        )
    _write_csv(QUALITY_DIR / "kistep_comparison.csv", kistep_rows)
    return {"keys": key_rows, "link": link, "funding": funding, "weights": weight, "kistep": kistep_rows, "flags": flags}


def joins(con) -> list[dict]:
    rows = []

    def add(dataset, scope, sql):
        rec = con.execute(sql).fetchone()
        rows.append(
            {
                "dataset": dataset,
                "scope": scope,
                "n_rows": rec[0],
                "matched_project_id_any_year": rec[1],
                "matched_project_id_and_year": rec[2],
                "match_rate_any_year": None if not rec[0] else round(rec[1] / rec[0], 4),
                "match_rate_same_year": None if not rec[0] else round(rec[2] / rec[0], 4),
            }
        )

    if con.execute("SELECT COUNT(*) FROM information_schema.views WHERE table_name='participants_v'").fetchone()[0]:
        add(
            "participants",
            "all",
            """
            WITH ids AS (SELECT DISTINCT project_id FROM projects_v),
            keys AS (SELECT DISTINCT project_id, perform_year FROM projects_v)
            SELECT COUNT(*),
              SUM(CASE WHEN ids.project_id IS NOT NULL THEN 1 ELSE 0 END),
              SUM(CASE WHEN keys.project_id IS NOT NULL THEN 1 ELSE 0 END)
            FROM participants_v t
            LEFT JOIN ids ON t.project_id = ids.project_id
            LEFT JOIN keys ON t.project_id = keys.project_id AND t.perform_year = keys.perform_year
            """,
        )
    for view, label, year_col in (
        ("patents_v", "patents", "project_year"),
        ("publications_v", "publications", "project_year"),
        ("technology_fees_v", "technology_fees", "project_year"),
        ("commercialization_v", "commercialization", "project_year"),
        ("human_resources_v", "human_resources", "project_year"),
        ("research_assets_v", "research_assets", "project_year"),
    ):
        exists = con.execute(
            "SELECT COUNT(*) FROM information_schema.views WHERE table_name = ?",
            [view],
        ).fetchone()[0]
        if not exists:
            continue
        add(
            label,
            "all_outcome_rows",
            f"""
            WITH ids AS (SELECT DISTINCT project_id FROM projects_v),
            keys AS (SELECT DISTINCT project_id, perform_year FROM projects_v)
            SELECT COUNT(*),
              SUM(CASE WHEN ids.project_id IS NOT NULL THEN 1 ELSE 0 END),
              SUM(CASE WHEN keys.project_id IS NOT NULL THEN 1 ELSE 0 END)
            FROM {view} t
            LEFT JOIN ids ON t.project_id = ids.project_id
            LEFT JOIN keys ON t.project_id = keys.project_id AND t.{year_col} = keys.perform_year
            """,
        )
    # Funding inflation if patents are joined before aggregation. 2024 projects only.
    infl = _fetch(
        con,
        """
        SELECT
          (SELECT ROUND(SUM(gov_krw)/1e8, 1) FROM projects_v WHERE perform_year = 2024) AS gov_eok_projects_2024,
          (
            SELECT ROUND(SUM(p.gov_krw)/1e8, 1)
            FROM projects_v p
            JOIN patents_v t
              ON p.project_id = t.project_id AND p.perform_year = t.project_year
            WHERE p.perform_year = 2024
          ) AS gov_eok_after_patent_join_2024
        """,
    )
    for rec in infl:
        rows.append(
            {
                "dataset": "funding_inflation_check",
                "scope": "2024_projects_joined_to_patents_on_id_and_year",
                "n_rows": None,
                "matched_project_id_any_year": rec["gov_eok_projects_2024"],
                "matched_project_id_and_year": rec["gov_eok_after_patent_join_2024"],
                "match_rate_any_year": None,
                "match_rate_same_year": None,
            }
        )
    _write_csv(META_DIR / "join_validation.csv", rows)
    _write_csv(QUALITY_DIR / "join_validation.csv", rows)
    return rows


def write_docs(con, summary: dict, join_rows: list[dict]) -> None:
    notes = sorted((META_DIR / "notes").glob("*.txt"))
    note_excerpt = ""
    for path in notes:
        if "2024" in path.name and "사업과제" not in path.name and "과제정보" in path.name:
            note_excerpt = path.read_text(encoding="utf-8")
            break
    if not note_excerpt:
        for path in notes:
            if "projects_2024" in path.name:
                note_excerpt = path.read_text(encoding="utf-8")
                break

    link = summary["link"][0]
    n = link["n_rows"]
    span_share = round(link["ids_spanning_years"] / link["n_distinct_ids"], 4) if link["n_distinct_ids"] else None
    prev_rate = (
        round(link["prev_id_matches_prior_year"] / link["rows_with_prev_id"], 4) if link["rows_with_prev_id"] else None
    )
    model = f"""# NTIS 데이터 모델

작성 기준: 배포 ZIP 4개의 CRC32 대조와 표준화 Parquet. 식별자는 문자열이다.

## 기준 원본

| 자료 | 기준 ZIP | 이유 |
|---|---|---|
| 사업과제정보, 공동위탁정보 | `20261214-161240767` | `20261214-162934982`와 파일명·CRC32가 동일 |
| 논문, 특허, 기술료, 사업화, 인력양성, 연수지원 | `20261214-163547166` | 통합 ZIP과 CRC32가 동일 |
| 연구개발성과물 | `20261214-162508279` | 다른 ZIP에 없음 |
| 통합 ZIP `20261214-162934982` | 사용하지 않음 | 위 두 ZIP의 바이트 동일 복사본 |

## Grain

| 테이블 | 관측된 행의 의미 | 키 후보 |
|---|---|---|
| projects | 과제수행연도 × 세부과제 1행 | `project_id` + `perform_year` |
| participants | 공동 또는 위탁 참여 1행 | 상위 `project_id` + 연도 + 참여 행. 파일 내 단일 자연키는 확정하지 않음 |
| patents / publications / technology_fees / commercialization / human_resources | 성과 1건이 과제에 연결된 행 | `NTIS_성과ID`가 있으면 그 값, 없으면 관리번호. 같은 성과가 여러 과제에 연결될 수 있음 |
| research_assets | 성과물 유형(시트) × 성과물 행 | 시트마다 식별자 구성이 다름. 공통 연결키는 `과제고유번호` |

2022년 과제 행 수가 KISTEP 조사·분석의 전체 세부과제 수와 맞는지는 `kistep_comparison.csv`에 적었다. 맞다면 이 파일의 행은 총괄과제를 위에 한 번 더 쌓은 구조가 아니라, 주관·협동을 포함한 세부과제 행이다.

## 연도 식별자

전체 과제 행 {n:,}건, 고유 `project_id` {link['n_distinct_ids']:,}개.
둘 이상 연도에 같은 `project_id`가 나타난 식별자는 {link['ids_spanning_years']:,}개 (고유 식별자 대비 {span_share}).

이전과제고유번호가 있는 행 {link['rows_with_prev_id']:,}건 가운데, 직전 연도 같은 번호와 연결되는 행은 {link['prev_id_matches_prior_year']:,}건 (비율 {prev_rate}).

총괄주관과제고유번호가 자기 과제번호와 같은 행 {link['umbrella_equals_self']:,}건, 다른 행 {link['umbrella_differs']:,}건.

같은 번호가 연도를 넘어 유지되지 않으면, 계속과제의 장기 추적은 `이전과제고유번호` 사슬로만 가능하다. 사슬이 비거나 끊기면 다년도 과제를 하나의 실체로 복원할 수 없다.

## 연구비

연도별 투자액은 `정부지원연구개발비(원)` (2001–2021년 원본 헤더 `정부연구비(원)`, 같은 열 위치)이다.
`총연구비_합계(원)`은 총연구기간 금액으로 두고 연도별 투자에 다시 더하지 않는다.
과제 행의 `위탁연구개발비(원)`과 공동위탁 파일의 위탁·공동연구비는 정부연구비에 더하지 않는다.

금액 단위는 원본 헤더의 `(원)`과 자릿수로 본다. 물가지수는 붙이지 않았다.

## 분류

과학기술표준분류 가중치 1–3과 적용분야 가중치 1–3이 있다.
2001–2009년 헤더의 대·중분류는 `구과학기술표준분류*`였다. 열 위치로 2022–2024년 이름에 맞추되, `prov_header_variant`에 그 사실을 남겼다.
제공자 유의문은 2009·2018·2023년 분류 개정이 반영되었고 소분류는 2016년부터 제공된다고 적는다. 공식 대응표가 없으므로 개편 전후 코드를 하나의 분류로 합치지 않는다.

## 지역

`지역`과 `기초자치단체명`은 과제수행기관 소재지이다. 기술이 적용되는 농지가 아니다.
"""
    (DOCS_DIR / "data_model.md").write_text(model, encoding="utf-8")

    fund_md = f"""# 연구비 필드 검증

## 확인된 필드

| 분석용 이름 | 2022–2024 헤더 | 2001–2021 헤더 | 사용 |
|---|---|---|---|
| 당해 정부연구비 후보 | 정부지원연구개발비(원) | 정부연구비(원) | 연도별 정부 R&D 투자액 |
| 민간연구비 | 민간연구비합계(원) | 민간연구비_소계 | 별도 집계 |
| 총연구비 | 총연구비_합계(원) | 총연구비_합계(원) | 총연구기간 금액. 연도별 투자에 합산하지 않음 |
| 과제 행의 위탁연구비 | 위탁연구개발비(원) | 위탁연구비(원) | 정부연구비에 더하지 않음 |
| 공동위탁 파일의 위탁연구비 | 당해연도 위탁연구개발과제연구비(원) | 위탁과제연구비(원) | 2022년 이후 헤더만 '당해연도'를 명시. 정부연구비에 더하지 않음 |
| 공동연구비 지출·수입 | 공동연구비지출금액(원), 공동연구비수입금액(원) | 동일 | 별도. 정부연구비에 더하지 않음 |

헤더만으로 '당해연도'임이 적힌 항목은 2022년 이후 위탁연구비와 기술료의 `당해연도 기술료(원)`, 사업화의 `당해년도매출액(원)`이다.
과제 정부연구비 헤더는 '당해'를 쓰지 않는다. 같은 행에 총연구기간과 총연구비가 따로 있고, 열 위치가 연도별 조사·분석 집행액 자리에 있다.

## 실증 점검

연도별 합계, 정부연구비가 총연구비보다 큰 행, 다년도 과제에서 정부연구비/총연구비의 중앙값은 `funding_by_year.csv`에 있다.

KISTEP 2023년 조사·분석 통계(저장소의 `coverage_by_year.csv`에 옮겨 둔 2022–2023년 수치)와 비교하면 다음과 같다.

{_md_table(summary["kistep"])}

2022년 전체 세부과제 수와 2022–2023년 농식품부·농촌진흥청의 과제 수·집행액이 억원 반올림 오차 안에서 같으면, 이 필드는 조사·분석의 연도별 집행액이다. 그 경우에만 연도별 정부 R&D 투자액으로 쓴다. 총연구비는 여전히 연도 투자액이 아니다.

## 하지 않은 일

공동·위탁 금액을 본과제 정부연구비에 더하지 않았다.
총연구비를 수행기간으로 나누어 연도 금액으로 만들지 않았다.
"""
    (DOCS_DIR / "funding_field_validation.md").write_text(fund_md, encoding="utf-8")
    (META_DIR / "funding_field_validation.md").write_text(fund_md, encoding="utf-8")

    pilot = f"""# 2024년 파일럿 및 전체 구조 검증

이 문서는 2024년 파일로 스키마와 금액을 확인한 뒤, 적재가 끝난 전체 연도 기준으로 다시 계산한 결과이다.

## 2024년 과제 원장에서 확인한 사실

- 데이터 시트 `사업과제정보`는 헤더 1행 + 60,696행, 141열이었다.
- `과제고유번호` + `과제수행연도` 중복키는 2024년에 없었다.
- `과제수행연도`는 파일명의 연도와 달랐던 행이 없었다.
- 정부연구비가 총연구비보다 큰 행은 2024년에 없었다.
- 역할 값은 주관과 협동뿐이었다. 둘을 합친 행 수가 파일의 전체 행 수이다.
- 신규·계속 값은 `신규`와 `계속`이었다.
- 과학기술표준분류 대분류에 `농림수산식품`이 있고, 그 아래 중·소분류로 작물, 원예, 축산, 산림, 수산, 식품, 농업기계가 갈린다.
- 적용분야 `농업, 임업 및 어업`은 한 항목이다. 이 라벨만으로 농업과 임업·어업을 나누지 못한다.
- 요약문 연구내용은 웹 검색 파일럿의 약 228자 절단과 다르다. 대량 배포본의 길이 분포는 `funding_by_year.csv`의 `p50_content_chars`를 본다.

## 연결

성과와 공동위탁은 과제 원장에 붙여 연구비를 합하지 않는다.
2024년 과제에 특허를 과제번호·수행연도로 붙이면 정부연구비 합계가 불어나는지 `join_validation.csv`의 `funding_inflation_check` 행에 적었다.

연결률은 같은 연도만의 성과가 아니라, 성과 행의 `과제수행년도`가 가리키는 과제 행이 원장에 있는지로 계산했다.
성과발생연도와 과제수행연도는 다를 수 있다.

## 제공자 유의문 (2024 과제정보)

```
{note_excerpt.strip()}
```
"""
    (DOCS_DIR / "pilot_2024_report.md").write_text(pilot, encoding="utf-8")

    dict_md = """# NTIS 대량자료 데이터 사전

필드 목록, 결측률, 근사 고유값 수, 비민감 표본값은 `data/ntis/metadata/field_inventory.csv`에 있다.
개인·사업자 식별로 보이는 열의 표본값은 비웠다.

## 유의문에서 확인한 정의

- 자료는 국가연구개발사업 조사·분석 데이터이다.
- 보안과제는 제공되지 않는다.
- 참여연구원 분포, 내역사업명, 총연구기간은 미검증 항목으로 적혀 있다.
- 연구책임자 성명, 전화번호, 전자우편은 제공되지 않는다.
- 연구수행주체의 `중견기업`은 2013년부터 추가되었다.
- 국가과학기술표준분류는 2009·2018·2023년 개편이 반영되었고, 소분류는 2016년부터 제공된다.
- 지역은 2017년부터 기초자치단체까지 조사한다.
- 연구개발성과물은 조사·분석 미검증이며, 수시 입력으로 과거 성과가 나중에 추가될 수 있다.

## 열 이름 변화

과제·공동위탁은 141열·25열로 열 위치가 유지되고 헤더 문구만 바뀐다.
바뀐 문구는 `schema_mapping.csv`와 `schema_changes_by_year.csv`에 연도별로 있다.
성과 자료는 공개된 헤더를 유지하고, 나중에 추가된 열은 그 연도 이후에만 값이 있다.

## 금액 단위

헤더에 `(원)`이 있는 금액은 원으로 읽는다. 분석 표는 억원(원 ÷ 1억)으로 적는다. 명목 금액이다.
"""
    (DOCS_DIR / "ntis_data_dictionary.md").write_text(dict_md, encoding="utf-8")

    inv = f"""# 데이터 인벤토리

## 중복

파일명 109개가 둘 이상의 ZIP에 있고 CRC32가 모두 같았다.
통합본 `20261214-162934982`는 과제 ZIP과 성과 ZIP의 복사본이라 적재하지 않았다.
연구개발성과물 16개 파일만 `20261214-162508279`에만 있다.

기준 원본 목록은 `canonical_source_manifest.csv`이다.

## 연결 검증 요약

{_md_table(join_rows)}

`funding_inflation_check` 행의 두 금액 칸은 연결률이 아니라, 2024년 과제 정부연구비 합계(억원)와 특허를 붙인 뒤의 합계(억원)이다.
"""
    (DOCS_DIR / "data_inventory_report.md").write_text(inv, encoding="utf-8")

    units = """# 관측된 필드와 단위 (대량 배포본)

웹 검색 파일럿 78열 문서(`data/ntis/observed_fields_and_units.md`)는 그대로 둔다.
이 문서는 2026-12-14 조사·분석 배포본에서 확인한 내용이다.

## 과제 행

- 단위: 과제수행연도 × 세부과제.
- 정부연구비: `정부지원연구개발비(원)` 또는 같은 위치의 `정부연구비(원)`. 단위 원.
- 총연구비: `총연구비_합계(원)`. 연도별 투자액으로 쓰지 않음.
- 텍스트: `연구개발과제명-국문`, `요약문_연구목표`, `요약문_연구내용`, `요약문_기대효과`, `요약문_한글키워드`.
- 분류: 과학기술표준분류 1–3 (대·중·소, 가중치), 적용분야 1–3 (가중치).
- 주체: `연구수행주체`, `과제수행기관명(정비)`. 사업자등록번호는 마스킹된 값이 있다.
- 협력 플래그: `공동연구여부_기업/대학/출연연/외국/기타`.
- 계속: `신규계속구분`, `이전과제고유번호`.

## 공동위탁 행

2012년 파일부터 있다. 상위 과제번호로 과제 행과 연결한다.
위탁연구비·공동연구비는 과제 정부연구비와 별도다.

## 성과 행

특허·논문은 2007년 파일부터, 기술료·사업화·인력양성·연수는 연도 범위가 파일 목록보다 짧다.
각 행에 `성과발생년도`, `과제수행년도`, `과제고유번호`가 있다.
특허 파일에는 출원번호·등록번호·출원일·등록일·국가·발명의 명칭이 있다. IPC/CPC 열은 2024년 27개 헤더에 없다.

## 연구개발성과물

시트: 생물자원, 생명정보, 신품종, 화합물, 소프트웨어, 연구보고서, 기술요약정보, 연구시설장비, 표준.
공통으로 `과제고유번호`, `과제수행년도`, `성과발생년도`가 있다. 미검증·수시입력이다.
"""
    (DOCS_DIR / "observed_fields_and_units.md").write_text(units, encoding="utf-8")


def ingestion_validation(con) -> None:
    rows = _fetch(
        con,
        """
        SELECT 'projects' AS dataset, prov_file_year AS year, COUNT(*) AS n_rows,
               COUNT(DISTINCT project_id) AS n_ids,
               ROUND(SUM(gov_krw)/1e8, 1) AS gov_eok
        FROM projects_v GROUP BY 1, 2
        ORDER BY 2
        """,
    )
    extra = []
    for view, label in (
        ("participants_v", "participants"),
        ("patents_v", "patents"),
        ("publications_v", "publications"),
        ("technology_fees_v", "technology_fees"),
        ("commercialization_v", "commercialization"),
        ("human_resources_v", "human_resources"),
        ("research_assets_v", "research_assets"),
    ):
        ok = con.execute(
            "SELECT COUNT(*) FROM information_schema.views WHERE table_name = ?",
            [view],
        ).fetchone()[0]
        if not ok:
            continue
        extra.extend(
            _fetch(
                con,
                f"""
                SELECT '{label}' AS dataset, prov_file_year AS year, COUNT(*) AS n_rows,
                       COUNT(DISTINCT project_id) AS n_ids,
                       NULL AS gov_eok
                FROM {view}
                GROUP BY 1, 2
                ORDER BY 2
                """,
            )
        )
    _write_csv(META_DIR / "ingestion_validation.csv", rows + extra)
    _write_csv(QUALITY_DIR / "ingestion_validation.csv", rows + extra)


def main() -> None:
    ensure_dirs()
    con = connect()
    created = register_views(con)
    print("views", created, flush=True)
    schema_changes()
    field_inventory(con)
    summary = project_and_funding(con)
    join_rows = joins(con)
    ingestion_validation(con)
    write_docs(con, summary, join_rows)
    con.close()
    print("validation written", flush=True)


if __name__ == "__main__":
    main()
