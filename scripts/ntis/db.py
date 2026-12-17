"""DuckDB connection and views over the canonical Parquet layout."""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ntislib import DB_PATH, PARQUET_DIR, STAGING_DIR, ensure_dirs  # noqa: E402


def _glob(relative: str) -> str | None:
    paths = list(PARQUET_DIR.glob(relative))
    if not paths:
        return None
    # DuckDB glob, not pathlib.
    return (PARQUET_DIR / relative).as_posix()


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    ensure_dirs()
    (STAGING_DIR / "duckdb_tmp").mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=read_only)
    con.execute("SET preserve_insertion_order=false")
    con.execute("SET memory_limit='12GB'")
    con.execute("SET threads=4")
    con.execute(f"SET temp_directory='{(STAGING_DIR / 'duckdb_tmp').as_posix()}'")
    return con


def register_views(con: duckdb.DuckDBPyConnection) -> list[str]:
    created = []
    specs = {
        "projects": "projects/year=*/data.parquet",
        "participants": "participants/year=*/data.parquet",
        "patents": "patents/year=*/data.parquet",
        "publications": "publications/year=*/data.parquet",
        "technology_fees": "technology_fees/year=*/data.parquet",
        "commercialization": "commercialization/year=*/data.parquet",
        "human_resources": "human_resources/*/year=*/data.parquet",
        "research_assets": "research_assets/*/year=*/data.parquet",
    }
    for name, pattern in specs.items():
        if not list(PARQUET_DIR.glob(pattern)):
            continue
        path = (PARQUET_DIR / pattern).as_posix()
        con.execute(
            f"""
            CREATE OR REPLACE VIEW {name} AS
            SELECT * FROM read_parquet('{path}', hive_partitioning=true, union_by_name=true)
            """
        )
        created.append(name)
    _register_typed(con, created)
    return created


def _register_typed(con: duckdb.DuckDBPyConnection, created: list[str]) -> None:
    if "projects" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW projects_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행연도" AS INTEGER) AS perform_year,
              prov_file_year,
              prov_header_variant,
              prov_zip_id,
              trim("부처명") AS ministry,
              "사업명" AS program_name,
              "내역사업명" AS subprogram_name,
              "사업구분" AS program_type,
              "신규계속구분" AS continue_flag,
              "신규계속구분코드" AS continue_code,
              NULLIF("이전과제고유번호", '') AS prev_project_id,
              NULLIF("총괄주관과제고유번호", '') AS umbrella_project_id,
              "(기관)연구개발과제번호" AS org_project_no,
              "연구개발과제명-국문" AS title,
              "총괄주관/주관구분" AS lead_role,
              "연구수행주체" AS performer_type,
              "연구수행주체코드" AS performer_code,
              "지역" AS region_name,
              "기초자치단체명" AS local_name,
              "과학기술표준분류1-대" AS cls1_major,
              "과학기술표준분류1-중" AS cls1_mid,
              "과학기술표준분류1-소" AS cls1_minor,
              "과학기술표준분류코드1-중" AS cls1_mid_code,
              "과학기술표준분류코드1-소" AS cls1_minor_code,
              TRY_CAST("과학기술표준분류가중치1" AS DOUBLE) AS w1,
              "과학기술표준분류2-대" AS cls2_major,
              "과학기술표준분류2-중" AS cls2_mid,
              "과학기술표준분류2-소" AS cls2_minor,
              TRY_CAST("과학기술표준분류가중치2" AS DOUBLE) AS w2,
              "과학기술표준분류3-대" AS cls3_major,
              "과학기술표준분류3-중" AS cls3_mid,
              "과학기술표준분류3-소" AS cls3_minor,
              TRY_CAST("과학기술표준분류가중치3" AS DOUBLE) AS w3,
              "적용분야1" AS app1,
              "적용분야2" AS app2,
              "적용분야3" AS app3,
              TRY_CAST("적용분야가중치1" AS DOUBLE) AS aw1,
              TRY_CAST("적용분야가중치2" AS DOUBLE) AS aw2,
              TRY_CAST("적용분야가중치3" AS DOUBLE) AS aw3,
              "연구개발단계(변경)" AS rd_stage,
              TRY_CAST("정부지원연구개발비(원)" AS DOUBLE) AS gov_krw,
              TRY_CAST("민간연구비합계(원)" AS DOUBLE) AS private_krw,
              TRY_CAST("총연구비_합계(원)" AS DOUBLE) AS total_krw,
              TRY_CAST("위탁연구개발비(원)" AS DOUBLE) AS entrust_on_project_krw,
              "공동연구여부_기업" AS collab_firm,
              "공동연구여부_대학" AS collab_univ,
              "공동연구여부_출연연" AS collab_gri,
              "공동연구여부_외국" AS collab_foreign,
              "공동연구여부_기타" AS collab_other,
              "과제수행기관명(정비)" AS org_name,
              "과제수행기관사업자등록번호(정비)" AS org_bizno,
              "요약문_연구목표" AS objective,
              "요약문_연구내용" AS content,
              "요약문_한글키워드" AS keywords_ko,
              "요약문_기대효과" AS expected_effect,
              TRY_CAST("총연구기간-시작연월일" AS DATE) AS period_start,
              TRY_CAST("총연구기간-종료연월일" AS DATE) AS period_end,
              TRY_CAST("당해연구기간-시작연월일" AS DATE) AS year_period_start,
              TRY_CAST("당해연구기간-종료연월일" AS DATE) AS year_period_end
            FROM projects
            """
        )
    if "participants" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW participants_v AS
            SELECT
              "상위과제고유번호" AS project_id,
              TRY_CAST("과제수행연도" AS INTEGER) AS perform_year,
              trim("부처명") AS ministry,
              "공동위탁구분" AS joint_type,
              "연구수행주체" AS performer_type,
              "수행기관명(정비)" AS org_name,
              "수행기관사업자등록번호(정비)" AS org_bizno,
              "참여형태" AS participation_form,
              "위탁과제명" AS entrusted_title,
              TRY_CAST("당해연도 위탁연구개발과제연구비(원)" AS DOUBLE) AS entrust_krw,
              TRY_CAST("공동연구비지출금액(원)" AS DOUBLE) AS joint_out_krw,
              TRY_CAST("공동연구비수입금액(원)" AS DOUBLE) AS joint_in_krw,
              prov_file_year,
              prov_header_variant
            FROM participants
            """
        )
    if "patents" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW patents_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              "NTIS_성과ID" AS ntis_outcome_id,
              "세부성과관리번호" AS outcome_mgmt_no,
              NULLIF(trim("출원번호"), '') AS application_no,
              NULLIF(trim("등록번호"), '') AS register_no,
              "출원/등록 구분" AS right_type,
              "출원/등록 국가" AS country,
              "출원/등록 국가코드" AS country_code,
              "발명의 명칭" AS title,
              "출원/등록 기관" AS applicant_org,
              TRY_CAST("출원일자" AS DATE) AS application_date,
              TRY_CAST("등록일자" AS DATE) AS grant_date,
              TRY_CAST("기여율(확정)" AS DOUBLE) AS contribution_pct,
              "공개유무" AS disclosure_flag,
              "성과발생부처" AS outcome_ministry,
              prov_file_year
            FROM patents
            """
        )
    if "publications" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW publications_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              "NTIS_성과ID" AS ntis_outcome_id,
              "논문명" AS title,
              "학술지명" AS journal,
              "DOI/url" AS doi,
              "SCI여부(입력시)" AS sci_flag_raw,
              TRY_CAST("기여율(확정)" AS DOUBLE) AS contribution_pct,
              "성과발생부처" AS outcome_ministry,
              prov_file_year
            FROM publications
            """
        )
    if "technology_fees" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW technology_fees_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              "NTIS_성과ID" AS ntis_outcome_id,
              "기술실시계약명" AS contract_name,
              TRY_CAST("당해연도 기술료(원)" AS DOUBLE) AS fee_krw,
              TRY_CAST("정부납부 기술료(원)" AS DOUBLE) AS fee_to_gov_krw,
              "성과발생부처" AS outcome_ministry,
              prov_file_year
            FROM technology_fees
            """
        )
    if "commercialization" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW commercialization_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              "NTIS_성과ID" AS ntis_outcome_id,
              "사업화명" AS title,
              "사업화형태" AS commercial_form,
              "업체명" AS firm_name,
              TRY_CAST("당해년도매출액(원)" AS DOUBLE) AS sales_krw,
              TRY_CAST("고용창출인원수(명)" AS DOUBLE) AS jobs,
              "성과발생부처" AS outcome_ministry,
              prov_file_year
            FROM commercialization
            """
        )
    if "human_resources" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW human_resources_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              "NTIS_성과ID" AS ntis_outcome_id,
              prov_asset_type AS hr_kind,
              prov_file_year
            FROM human_resources
            """
        )
    if "research_assets" in created:
        con.execute(
            """
            CREATE OR REPLACE VIEW research_assets_v AS
            SELECT
              "과제고유번호" AS project_id,
              TRY_CAST("과제수행년도" AS INTEGER) AS project_year,
              TRY_CAST("성과발생년도" AS INTEGER) AS outcome_year,
              prov_asset_type AS asset_type,
              prov_file_year
            FROM research_assets
            """
        )
