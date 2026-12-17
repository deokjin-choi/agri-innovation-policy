"""Shared paths, dataset routing, and cell normalization for the NTIS bulk build.

Column positions for project and participant files are stable across years
(141 and 25 columns). Header *labels* change. Canonical names follow the
2022–2024 headers. Original labels are preserved in schema_mapping.csv.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "ntis" / "raw" / "bulk_20261214"
META_DIR = ROOT / "data" / "ntis" / "metadata"
PARQUET_DIR = ROOT / "data" / "ntis" / "parquet"
STAGING_DIR = ROOT / "data" / "ntis" / "staging"
DB_PATH = ROOT / "data" / "ntis" / "db" / "ntis.duckdb"
MART_DIR = ROOT / "data" / "ntis" / "mart" / "agriculture"
LOG_DIR = ROOT / "data" / "ntis" / "logs"
DOCS_DIR = ROOT / "docs" / "ntis"
OUT_DIR = ROOT / "outputs" / "ntis"
QUALITY_DIR = OUT_DIR / "data_quality"
EDA_DIR = OUT_DIR / "agriculture_eda"
FIG_DIR = EDA_DIR / "figures"
TABLE_DIR = EDA_DIR / "tables"
DASH_DIR = EDA_DIR / "dashboards"

ZIP_PROJECTS = "20261214-161240767"
ZIP_ASSETS = "20261214-162508279"
ZIP_COMBO = "20261214-162934982"
ZIP_OUTCOMES = "20261214-163547166"

# 2024 사업과제정보 header, positions 0..140. Do not reorder.
PROJECT_CANONICAL = [
    "과제수행연도",
    "사업명",
    "사업구분",
    "부처명",
    "신규계속구분코드",
    "신규계속구분",
    "이전(기관)연구개발과제번호",
    "이전과제고유번호",
    "내역사업명",
    "(기관)연구개발과제번호",
    "과제고유번호",
    "총괄주관(기관)연구개발과제번호",
    "총괄주관과제고유번호",
    "연구개발과제명-국문",
    "총연구기간-시작연월일",
    "총연구기간-종료연월일",
    "총괄주관/주관구분",
    "연구수행주체코드",
    "연구수행주체",
    "지역코드",
    "지역",
    "기초자치단체코드",
    "기초자치단체명",
    "과학기술표준분류코드1-대",
    "과학기술표준분류1-대",
    "과학기술표준분류코드1-중",
    "과학기술표준분류1-중",
    "과학기술표준분류코드1-소",
    "과학기술표준분류1-소",
    "과학기술표준분류가중치1",
    "과학기술표준분류코드2-대",
    "과학기술표준분류2-대",
    "과학기술표준분류코드2-중",
    "과학기술표준분류2-중",
    "과학기술표준분류코드2-소",
    "과학기술표준분류2-소",
    "과학기술표준분류가중치2",
    "과학기술표준분류코드3-대",
    "과학기술표준분류3-대",
    "과학기술표준분류코드3-중",
    "과학기술표준분류3-중",
    "과학기술표준분류코드3-소",
    "과학기술표준분류3-소",
    "과학기술표준분류가중치3",
    "중점과학기술분류코드-대",
    "중점과학기술분류-대",
    "중점과학기술분류코드-중",
    "중점과학기술분류-중",
    "중점과학기술분류코드-소",
    "중점과학기술분류-소",
    "국가전략기술코드-전략기술",
    "국가전략기술-전략기술",
    "국가전략기술코드-세부중점기술",
    "국가전략기술-세부중점기술",
    "적용분야코드1",
    "적용분야1",
    "적용분야가중치1",
    "적용분야코드2",
    "적용분야2",
    "적용분야가중치2",
    "적용분야코드3",
    "적용분야3",
    "적용분야가중치3",
    "녹색기술분류코드",
    "녹색기술분류",
    "6T관련기술코드-대",
    "6T관련기술-대",
    "6T관련기술코드-중",
    "6T관련기술-중",
    "6T관련기술코드-소",
    "6T관련기술-소",
    "경제사회목적코드",
    "경제사회목적",
    "(2014~2017)국가전략기술코드-대",
    "(2014~2017)국가전략기술-대",
    "(2014~2017)국가전략기술코드-중",
    "(2014~2017)국가전략기술-중",
    "(2014~2017)국가전략기술코드-소",
    "(2014~2017)국가전략기술-소",
    "요약문_연구목표",
    "요약문_연구내용",
    "요약문_기대효과",
    "요약문_한글키워드",
    "요약문_영문키워드",
    "당해연구기간-시작연월일",
    "당해연구기간-종료연월일",
    "대표전문기관",
    "과제관리기관",
    "과제수행기관명(정비)",
    "과제수행기관사업자등록번호(정비)",
    "연구개발단계코드(변경)",
    "연구개발단계(변경)",
    "세부과제지원유형코드",
    "세부과제지원유형명",
    "정부지원연구개발비(원)",
    "인건비_현금",
    "인건비_현물",
    "직접비_현금",
    "직접비_현물",
    "간접비",
    "위탁연구개발비(원)",
    "물건비",
    "민간연구비_지방정부_현금",
    "민간연구비_지방정부_현물",
    "민간연구비_대학_현금",
    "민간연구비_대학_현물",
    "민간연구비_대기업_현금",
    "민간연구비_대기업_현물",
    "민간연구비_중견기업_현금",
    "민간연구비_중견기업_현물",
    "민간연구비_중소기업_현금",
    "민간연구비_중소기업_현물",
    "민간연구비_기업_현금",
    "민간연구비_기업_현물",
    "민간연구비_기타_현금",
    "민간연구비_기타_현물",
    "민간연구비합계(원)",
    "총연구비_현금",
    "총연구비_현물",
    "총연구비_합계(원)",
    "공동연구여부_기업",
    "공동연구여부_대학",
    "공동연구여부_출연연",
    "공동연구여부_외국",
    "공동연구여부_기타",
    "참여연구원_성별_남",
    "참여연구원_성별_여",
    "참여연구원_학위_박사",
    "참여연구원_학위_석사",
    "참여연구원_학위_학사이하",
    "참여연구원_전공_이학",
    "참여연구원_전공_공학",
    "참여연구원_전공_농학",
    "참여연구원_전공_의학",
    "참여연구원_전공_인문",
    "참여연구원_전공_기타",
    "연구책임자소속기관명(정비)",
    "연구책임자사업자번호(정비)",
    "연구책임자성별",
    "연구책임자전공",
    "연구책임자학위",
]

PARTICIPANT_CANONICAL = [
    "과제수행연도",
    "사업명",
    "부처명",
    "공동위탁구분",
    "상위과제(기관)연구개발과제번호",
    "상위과제고유번호",
    "공동위탁과제번호",
    "위탁과제명",
    "참여형태코드",
    "참여형태",
    "참여국가코드",
    "참여국가",
    "수행기관명(정비)",
    "수행기관사업자등록번호(정비)",
    "연구수행주체코드",
    "연구수행주체",
    "지역코드",
    "지역",
    "기초자치단체코드",
    "기초자치단체명",
    "총연구기간-시작연월일",
    "총연구기간-종료연월일",
    "당해연도 위탁연구개발과제연구비(원)",
    "공동연구비지출금액(원)",
    "공동연구비수입금액(원)",
]

PROV_COLS = [
    "prov_zip_id",
    "prov_file",
    "prov_sheet",
    "prov_row",
    "prov_file_year",
    "prov_crc32",
    "prov_header_variant",
    "prov_asset_type",
]

MONEY_PROJECT = [
    "정부지원연구개발비(원)",
    "인건비_현금",
    "인건비_현물",
    "직접비_현금",
    "직접비_현물",
    "간접비",
    "위탁연구개발비(원)",
    "물건비",
    "민간연구비_지방정부_현금",
    "민간연구비_지방정부_현물",
    "민간연구비_대학_현금",
    "민간연구비_대학_현물",
    "민간연구비_대기업_현금",
    "민간연구비_대기업_현물",
    "민간연구비_중견기업_현금",
    "민간연구비_중견기업_현물",
    "민간연구비_중소기업_현금",
    "민간연구비_중소기업_현물",
    "민간연구비_기업_현금",
    "민간연구비_기업_현물",
    "민간연구비_기타_현금",
    "민간연구비_기타_현물",
    "민간연구비합계(원)",
    "총연구비_현금",
    "총연구비_현물",
    "총연구비_합계(원)",
]

PII_NAME_RE = re.compile(
    r"성명|저자|기탁자|저작자|창작참여|제안자|전화|전자우편|이메일|주민|사업자"
)

YEAR_RE = re.compile(r"(20\d{2}|19\d{2})년")


def ensure_dirs() -> None:
    for p in (
        META_DIR,
        PARQUET_DIR,
        STAGING_DIR,
        DB_PATH.parent,
        MART_DIR,
        LOG_DIR,
        DOCS_DIR,
        QUALITY_DIR,
        FIG_DIR,
        TABLE_DIR,
        DASH_DIR,
        META_DIR / "notes",
        META_DIR / "headers",
    ):
        p.mkdir(parents=True, exist_ok=True)


def zip_id_from_name(name: str) -> str:
    return name.split()[0]


def file_year(inner_name: str) -> str | None:
    m = YEAR_RE.search(inner_name)
    return m.group(1) if m else None


def classify_inner(inner_name: str) -> tuple[str | None, str | None]:
    """Return (dataset, asset_or_kind)."""
    if inner_name.endswith("사업과제정보.xlsx"):
        return "projects", None
    if "공동위탁정보" in inner_name:
        return "participants", None
    if "국내(외)특허" in inner_name or inner_name.endswith("특허.xlsx"):
        return "patents", None
    if "SCI" in inner_name or "논문" in inner_name:
        return "publications", None
    if "기술료" in inner_name:
        return "technology_fees", None
    if "사업화" in inner_name:
        return "commercialization", None
    if "인력양성" in inner_name:
        return "human_resources", "workforce"
    if "연수지원" in inner_name:
        return "human_resources", "training"
    if "연구개발성과물" in inner_name:
        return "research_assets", "multi"
    return None, None


def canonical_zip_for(dataset: str) -> str:
    if dataset in ("projects", "participants"):
        return ZIP_PROJECTS
    if dataset == "research_assets":
        return ZIP_ASSETS
    return ZIP_OUTCOMES


def is_note_sheet(sheet_name: str) -> bool:
    return any(k in sheet_name for k in ("유의", "주의", "다운로드"))


def header_variant(dataset: str, year: str) -> str:
    y = int(year)
    if dataset == "projects":
        if y <= 2009:
            return "projects_header_2001_2009"
        if y <= 2021:
            return "projects_header_2010_2021"
        return "projects_header_2022_2024"
    if dataset == "participants":
        if y <= 2021:
            return "participants_header_2012_2021"
        return "participants_header_2022_2024"
    return f"{dataset}_header_as_published"


def canonical_headers(dataset: str, original: list[str]) -> tuple[list[str], str]:
    """Map to canonical names. Returns (names, method).

    Projects and participants are position-mapped only when the width matches
    the canonical schema. Any other width is refused so columns cannot shift
    silently. Other datasets keep published header labels.
    """
    if dataset == "projects":
        if len(original) != len(PROJECT_CANONICAL):
            raise ValueError(
                f"project sheet width {len(original)} != {len(PROJECT_CANONICAL)}"
            )
        return list(PROJECT_CANONICAL), "position"
    if dataset == "participants":
        if len(original) != len(PARTICIPANT_CANONICAL):
            raise ValueError(
                f"participant sheet width {len(original)} != {len(PARTICIPANT_CANONICAL)}"
            )
        return list(PARTICIPANT_CANONICAL), "position"
    names = []
    seen: dict[str, int] = {}
    for i, raw in enumerate(original):
        base = raw.strip() if raw else f"unnamed_{i}"
        if not base:
            base = f"unnamed_{i}"
        n = seen.get(base, 0)
        seen[base] = n + 1
        names.append(base if n == 0 else f"{base}__{n+1}")
    return names, "original_name"


def cell_to_str(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        if abs(value) < 1e15 and value.is_integer():
            return str(int(value))
        return format(value, ".12g")
    if isinstance(value, datetime):
        if value.hour == 0 and value.minute == 0 and value.second == 0:
            return value.strftime("%Y-%m-%d")
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).replace("\u00a0", " ").strip()
    return text or None


def row_is_empty(values: list[str | None]) -> bool:
    return all(v is None for v in values)


def dedupe_headers(headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for i, raw in enumerate(headers):
        base = (raw or "").strip() or f"unnamed_{i}"
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append(base if n == 0 else f"{base}__{n+1}")
    return out
