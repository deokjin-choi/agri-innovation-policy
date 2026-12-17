"""Figures for the agricultural R&D exploratory analysis.

Each figure states the population, period, unit, and source. Nominal won.
Missing inputs are recorded in figures_skipped.md instead of being invented.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ntislib import DOCS_DIR, FIG_DIR, TABLE_DIR, ensure_dirs  # noqa: E402

SOURCE = "NTIS 조사·분석 배포자료(2026-12-14 신청). 명목 억원."
BUCKET_KO = {
    "agri": "작물·축산·농생물",
    "machinery": "농공·농업기계",
    "forest": "산림",
    "fishery": "수산",
    "food": "식품",
    "bundle_other": "미분화·기타",
    "missing": "분류없음",
    "non_agri": "비농업 주분류",
}
COLORS = {
    "agri": "#2f6f4e",
    "machinery": "#c47b2b",
    "forest": "#6b8f71",
    "fishery": "#3d7ea6",
    "food": "#b85c38",
    "bundle_other": "#8d8d8d",
    "missing": "#d0d0d0",
    "non_agri": "#444444",
}


def _font() -> None:
    for path in (
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    ):
        if Path(path).exists():
            font_manager.fontManager.addfont(path)
            name = font_manager.FontProperties(fname=path).get_name()
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 120


def _read(name: str) -> list[dict]:
    path = TABLE_DIR / name
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _f(row, key):
    v = row.get(key)
    if v is None or v == "":
        return None
    return float(v)


def _years(rows, key="year"):
    return [int(float(r[key])) for r in rows]


def _finish(fig, path: Path, note: str) -> None:
    fig.text(0.01, 0.01, note, fontsize=7, color="#333333", wrap=True)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def fig_investment(rows):
    if not rows:
        return "investment_by_year.csv 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.plot(years, [_f(r, "gov_national_eok") for r in rows], label="전체 국가 R&D", color="#222222")
    ax.plot(years, [_f(r, "gov_a_eok") for r in rows], label="부처 중심", color="#2f6f4e")
    ax.plot(years, [_f(r, "gov_b_strict_eok") for r in rows], label="기술 중심", color="#c47b2b")
    ax.set_title("전체 국가 R&D와 농업 R&D 정부연구비")
    ax.set_ylabel("억원 (명목)")
    ax.set_xlabel("과제수행연도")
    ax.legend(fontsize=8)
    ax.set_xlim(min(years), max(years))
    _finish(
        fig,
        FIG_DIR / "01_investment_national_and_agriculture.png",
        f"기간 {min(years)}–{max(years)}. 전체, 부처 중심, 기술 중심. {SOURCE} 기술 중심은 중분류가 갈라지는 2006년 전부터는 0이다.",
    )
    return None


def fig_share(rows):
    if not rows:
        return "share 입력 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, [100 * (_f(r, "share_a") or 0) for r in rows], label="부처 중심 / 전체", color="#2f6f4e")
    ax.plot(years, [100 * (_f(r, "share_b_strict") or 0) for r in rows], label="기술 중심 / 전체", color="#c47b2b")
    ax.set_title("전체 국가 R&D 대비 농업 R&D 정부연구비 비중")
    ax.set_ylabel("퍼센트")
    ax.set_xlabel("과제수행연도")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "02_agriculture_share_of_national.png",
        f"분모는 이 배포본의 전체 세부과제 정부연구비이다. 보안과제는 제공되지 않는다. {SOURCE}",
    )
    return None


def fig_ministry(rows):
    if not rows:
        return "ministry 입력 없음"
    years = sorted({int(float(r["year"])) for r in rows})
    ministries = sorted({r["ministry"] for r in rows})
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bottom = [0.0] * len(years)
    idx = {y: i for i, y in enumerate(years)}
    for m in ministries:
        vals = [0.0] * len(years)
        for r in rows:
            if r["ministry"] == m:
                vals[idx[int(float(r["year"]))]] = _f(r, "gov_eok") or 0
        ax.bar(years, vals, bottom=bottom, label=m, width=0.8)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_title("부처별 농업 R&D 정부연구비 (부처 중심)")
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "03_ministry_A_investment.png",
        f"부처 중심 = 농촌진흥청 + 농림축산식품부 + 파일상 농림수산식품부(2001–2012 라벨). 산림청·해수부는 제외. {SOURCE}",
    )
    return None


def _stacked_buckets(rows, title, path, note):
    if not rows:
        return "bucket 입력 없음"
    years = sorted({int(float(r["year"])) for r in rows})
    order = ["agri", "machinery", "food", "forest", "fishery", "bundle_other", "missing", "non_agri"]
    present = [b for b in order if any(r["bucket"] == b for r in rows)]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    bottom = [0.0] * len(years)
    idx = {y: i for i, y in enumerate(years)}
    for b in present:
        vals = [0.0] * len(years)
        for r in rows:
            if r["bucket"] == b:
                vals[idx[int(float(r["year"]))]] = _f(r, "gov_eok") or 0
        ax.bar(years, vals, bottom=bottom, color=COLORS.get(b, "#999999"), label=BUCKET_KO.get(b, b), width=0.8)
        bottom = [x + y for x, y in zip(bottom, vals)]
    ax.set_title(title)
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=7, ncol=2)
    _finish(fig, path, note)
    return None


def fig_heatmap(rows):
    if not rows:
        return "heatmap 입력 없음"
    years = sorted({int(float(r["year"])) for r in rows})
    order = ["agri", "machinery", "food", "forest", "fishery", "bundle_other"]
    totals = {y: 0.0 for y in years}
    cell = {(int(float(r["year"])), r["bucket"]): _f(r, "gov_eok") or 0 for r in rows}
    for y, b in cell:
        if b in order:
            totals[y] += cell[(y, b)]
    import numpy as np

    mat = []
    for b in order:
        mat.append([0 if not totals[y] else 100 * cell.get((y, b), 0) / totals[y] for y in years])
    data = np.array(mat)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    im = ax.imshow(data, aspect="auto", cmap="YlGn")
    ax.set_yticks(range(len(order)), [BUCKET_KO[b] for b in order])
    ax.set_xticks(range(len(years)), [str(y)[2:] for y in years], fontsize=7)
    ax.set_title("연도 × 기술버킷 정부연구비 비중")
    fig.colorbar(im, ax=ax, label="해당 연도 농업계열 대분류 대비 %")
    _finish(
        fig,
        FIG_DIR / "05_tech_share_heatmap.png",
        "농업계열 대분류 안의 비중. 기술 중심은 작물·축산·농업기계이다. 식품·산림·수산·미분화는 모집단 밖이다. "
        "2009·2018·2023 분류 개편으로 버킷 경계가 완전히 같지는 않다. 미분화·기타의 감소는 분류가 세분된 효과일 수 있다. " + SOURCE,
    )
    return None


def fig_performer(rows):
    if not rows:
        return "performer 없음"
    years = sorted({int(float(r["year"])) for r in rows})
    # keep top types
    totals = {}
    for r in rows:
        totals[r["performer_type"] or "(없음)"] = totals.get(r["performer_type"] or "(없음)", 0) + (_f(r, "gov_eok") or 0)
    types = [t for t, _ in sorted(totals.items(), key=lambda kv: -kv[1])]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bottom = [0.0] * len(years)
    idx = {y: i for i, y in enumerate(years)}
    for t in types:
        vals = [0.0] * len(years)
        for r in rows:
            if (r["performer_type"] or "(없음)") == t:
                vals[idx[int(float(r["year"]))]] = _f(r, "gov_eok") or 0
        share_base = None
        ax.bar(years, vals, bottom=bottom, label=t, width=0.8)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_title("수행주체별 정부연구비 (부처 중심)")
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=7, ncol=2)
    _finish(fig, FIG_DIR / "06_performer_share_A.png", "부처 중심. 중견기업은 유의문상 2013년부터 구분. " + SOURCE)
    return None


def fig_heatmap_actor(rows):
    if not rows:
        return "actor heatmap 없음"
    buckets = []
    actors = []
    for r in rows:
        if r["bucket"] not in buckets:
            buckets.append(r["bucket"])
        if r["performer_type"] not in actors:
            actors.append(r["performer_type"])
    import numpy as np

    mat = np.zeros((len(buckets), len(actors)))
    for r in rows:
        i = buckets.index(r["bucket"])
        j = actors.index(r["performer_type"])
        mat[i, j] = _f(r, "gov_eok") or 0
    fig, ax = plt.subplots(figsize=(10, 4.8))
    im = ax.imshow(mat, aspect="auto", cmap="YlOrBr")
    ax.set_yticks(range(len(buckets)), [BUCKET_KO.get(b, b) for b in buckets], fontsize=8)
    ax.set_xticks(range(len(actors)), actors, rotation=30, ha="right", fontsize=8)
    ax.set_title("기술버킷 × 수행주체 정부연구비 (A, 2018–2024 합)")
    fig.colorbar(im, ax=ax, label="억원")
    _finish(fig, FIG_DIR / "07_bucket_performer_heatmap.png", "부처 중심, 과제수행연도 2018–2024 합산. 명목. " + SOURCE)
    return None


def fig_stage(rows):
    if not rows:
        return "stage 없음"
    years = sorted({int(float(r["year"])) for r in rows})
    stages = sorted({r["rd_stage"] or "(없음)" for r in rows})
    fig, ax = plt.subplots(figsize=(10, 5))
    bottom = [0.0] * len(years)
    idx = {y: i for i, y in enumerate(years)}
    for s in stages:
        vals = [0.0] * len(years)
        for r in rows:
            if (r["rd_stage"] or "(없음)") == s:
                vals[idx[int(float(r["year"]))]] = _f(r, "gov_eok") or 0
        ax.bar(years, vals, bottom=bottom, label=s, width=0.8)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_title("연구개발단계별 정부연구비 (부처 중심)")
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "08_stage_A.png",
        "2022년 이후 헤더는 연구개발단계(변경)이다. 이전 헤더 연구개발단계와 같은 열 위치. " + SOURCE,
    )
    return None


def fig_firm(rows):
    if not rows:
        return "collab 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, [100 * (_f(r, "share_firm_performer") or 0) for r in rows], label="기업이 연구수행주체")
    ax.plot(years, [100 * (_f(r, "share_firm_involved") or 0) for r in rows], label="기업 수행·플래그·참여 중 하나")
    ax.plot(years, [100 * (_f(r, "share_flag_firm_null") or 0) for r in rows], label="기업 협력 플래그 결측", color="#999999")
    ax.set_title("기업 수행 및 참여 비중 (부처 중심)")
    ax.set_ylabel("과제 수 비중 (%)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "09_firm_involvement_A.png",
        "기업 = 대기업·중견·중소. 플래그 결측이 큰 연도는 참여 비중을 협력 없음으로 읽지 않음. 공동위탁 파일은 2012년부터. " + SOURCE,
    )
    return None


def fig_collab(rows):
    if not rows:
        return "collab 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, [100 * (_f(r, "share_with_participant_rows") or 0) for r in rows], label="공동위탁 행이 있는 과제")
    ax.plot(years, [100 * (_f(r, "share_univ_firm") or 0) for r in rows], label="대학·기업이 함께 관측")
    ax.plot(years, [100 * (_f(r, "share_gri_firm") or 0) for r in rows], label="출연연·기업이 함께 관측")
    ax.set_title("농업 R&D 협력 구조 (부처 중심)")
    ax.set_ylabel("과제 수 비중 (%)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "10_collaboration_A.png",
        "공동위탁 정보가 없는 과제를 협력이 없는 과제로 두지 않음. 2012년 이전 참여 행 비중 0은 파일 부재이다. " + SOURCE,
    )
    return None


def fig_outcomes(rows):
    if not rows:
        return "outcomes 없음"
    # focus types
    keep = {
        "patent",
        "publication",
        "technology_fee",
        "commercialization",
        "asset_신품종",
        "asset_소프트웨어",
        "asset_생물자원",
    }
    labels = {
        "patent": "특허 연결",
        "publication": "논문 연결",
        "technology_fee": "기술료",
        "commercialization": "사업화",
        "asset_신품종": "신품종",
        "asset_소프트웨어": "SW",
        "asset_생물자원": "생물자원",
    }
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for key, label in labels.items():
        sub = [r for r in rows if r["outcome_type"] == key]
        if not sub:
            continue
        ax.plot(_years(sub), [_f(r, "n_links") for r in sub], label=label)
    ax.set_title("성과 유형별 발생 추이 (부처 중심에 연결된 행)")
    ax.set_ylabel("과제-성과 연결 건수")
    ax.legend(fontsize=7, ncol=2)
    _finish(
        fig,
        FIG_DIR / "11_outcomes_A.png",
        "가로축은 성과발생연도. 고유 성과 수가 아니라 연결 건수. 유형을 합쳐 하나의 혁신지표로 만들지 않음. " + SOURCE,
    )
    return None


def fig_outcome_bucket(rows):
    if not rows:
        return "outcome bucket 없음"
    types = ["patent", "publication", "commercialization", "technology_fee"]
    buckets = []
    for r in rows:
        if r["outcome_type"] in types and r["bucket"] not in buckets:
            buckets.append(r["bucket"])
    import numpy as np

    mat = np.zeros((len(buckets), len(types)))
    for r in rows:
        if r["outcome_type"] not in types or r["bucket"] not in buckets:
            continue
        mat[buckets.index(r["bucket"]), types.index(r["outcome_type"])] = _f(r, "n_links") or 0
    fig, ax = plt.subplots(figsize=(8, 4.8))
    im = ax.imshow(mat, aspect="auto", cmap="BuPu")
    ax.set_yticks(range(len(buckets)), [BUCKET_KO.get(b, b) for b in buckets], fontsize=8)
    ax.set_xticks(range(len(types)), ["특허", "논문", "사업화", "기술료"])
    ax.set_title("기술버킷별 성과 연결 건수")
    fig.colorbar(im, ax=ax, label="연결 건수")
    _finish(
        fig,
        FIG_DIR / "12_outcomes_by_bucket.png",
        "농업계열 대분류, 2016–2024 연결 건수 합. 고유 건수와 다름. 기술 중심은 작물·축산·농업기계이다. " + SOURCE,
    )
    return None


def fig_mech(rows):
    if not rows:
        return "labor trends 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, [_f(r, "gov_class_mech_eok") for r in rows], label="공식 분류 농업기계·자동화", color="#c47b2b")
    ax.plot(years, [_f(r, "gov_means_eok") for r in rows], label="기술수단 키워드", color="#3d7ea6")
    ax.plot(years, [_f(r, "gov_purpose_eok") for r in rows], label="노동절감 목적 키워드", color="#2f6f4e")
    ax.set_title("농업기계화·자동화 및 노동절감 후보 정부연구비")
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "13_mechanization_investment.png",
        "분모는 부처 중심 또는 기술 중심. 키워드 집합은 후보이다. 수단 키워드가 있다고 노동절감 목적으로 두지 않음. " + SOURCE,
    )
    return None


def fig_labor(rows):
    if not rows:
        return "labor 없음"
    years = _years(rows)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(years, [_f(r, "gov_purpose_eok") for r in rows], label="목적만 포함한 목적 집합")
    ax.plot(years, [_f(r, "gov_means_eok") for r in rows], label="수단 집합")
    ax.plot(years, [_f(r, "gov_both_eok") for r in rows], label="목적 ∩ 수단")
    ax.plot(years, [_f(r, "gov_class_mech_eok") for r in rows], label="공식 분류")
    ax.set_title("노동절감형 후보 집합별 정부연구비")
    ax.set_ylabel("억원 (명목)")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "14_labor_saving_sets.png",
        "같은 과제가 여러 집합에 들어갈 수 있어 금액을 더하면 안 된다. " + SOURCE,
    )
    return None


def fig_population(rows):
    if not rows:
        return "population 없음"
    # latest year and a mid year as grouped bars of definitions — use full-period sum? 
    # Show 2024 and 2015 if present, else last year.
    want = [y for y in (2015, 2024) if any(int(float(r["year"])) == y for r in rows)]
    if not want:
        want = [int(float(rows[-1]["year"]))]
    metrics = [
        ("gov_a_eok", "부처 중심"),
        ("gov_b_strict_eok", "기술 중심"),
        ("gov_a_and_b_eok", "둘 다"),
        ("gov_a_only_eok", "부처만"),
        ("gov_b_only_eok", "기술만"),
    ]
    import numpy as np

    fig, ax = plt.subplots(figsize=(10, 5.2))
    x = np.arange(len(metrics))
    width = 0.35
    for i, year in enumerate(want):
        row = next(r for r in rows if int(float(r["year"])) == year)
        vals = [_f(row, k) or 0 for k, _ in metrics]
        ax.bar(x + (i - 0.5) * width, vals, width=width, label=str(year))
    ax.set_xticks(x, [lab for _, lab in metrics], rotation=20, ha="right")
    ax.set_ylabel("억원 (명목)")
    ax.set_title("농업 R&D 모집단 정의별 정부연구비")
    ax.legend()
    _finish(
        fig,
        FIG_DIR / "15_population_definitions.png",
        "고정한 두 모집단과 그 겹침. 식품·산림·수산과 문장 키워드는 넣지 않았다. " + SOURCE,
    )
    return None


def fig_population_venn(rows=None):
    """Two circles: each circle is one population, the regions are the overlap."""
    if rows is None:
        rows = _read("population_comparison.csv")
    row = next((r for r in rows if int(float(r["year"])) == 2024), None)
    if row is None:
        return "2024 population 없음"

    def eok(key):
        return f"{round(_f(row, key) or 0):,}"

    def n(key):
        return f"{int(float(row[key])):,}"

    fig = plt.figure(figsize=(10.8, 7.0))
    ax = fig.add_axes([0.03, 0.14, 0.94, 0.74])
    ax.set_xlim(0, 12)
    ax.set_ylim(0.0, 8.8)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(
        "두 모집단은 원 전체이고, 칸은 그 겹침이다  ·  2024년",
        fontsize=13,
        color="#222222",
        pad=8,
    )

    left_xy, right_xy, radius = (4.55, 3.85), (7.45, 3.85), 2.55
    ax.add_patch(
        plt.Circle(
            left_xy, radius, facecolor="#2f6f4e", edgecolor="#1e4a34",
            linewidth=1.8, alpha=0.32, zorder=1,
        )
    )
    ax.add_patch(
        plt.Circle(
            right_xy, radius, facecolor="#c47b2b", edgecolor="#8a5418",
            linewidth=1.8, alpha=0.32, zorder=1,
        )
    )

    ax.text(2.85, 7.45, "부처 중심", ha="center", va="center", fontsize=13, color="#1e4a34", fontweight="bold")
    ax.text(
        2.85, 6.98, f"원 전체  {eok('gov_a_eok')}억 · {n('n_a')}건",
        ha="center", va="center", fontsize=8, color="#1e4a34",
    )
    ax.text(9.15, 7.45, "기술 중심", ha="center", va="center", fontsize=13, color="#8a5418", fontweight="bold")
    ax.text(
        9.15, 6.98, f"원 전체  {eok('gov_b_strict_eok')}억 · {n('n_b_strict')}건",
        ha="center", va="center", fontsize=8, color="#8a5418",
    )

    ax.text(3.25, 4.25, "부처만", ha="center", va="center", fontsize=12, color="#1e4a34", fontweight="bold")
    ax.text(
        3.25, 3.85,
        "농진청·농식품부\n분류는 생산·기계 아님\n"
        f"{eok('gov_a_only_eok')}억 · {n('n_a_only')}건",
        ha="center", va="top", fontsize=8, color="#1e4a34", linespacing=1.45,
    )
    ax.text(6.0, 4.35, "둘 다", ha="center", va="center", fontsize=13, color="#222222", fontweight="bold")
    ax.text(
        6.0, 3.95,
        "부처도 해당\n분류도 해당\n"
        f"{eok('gov_a_and_b_eok')}억 · {n('n_a_and_b')}건",
        ha="center", va="top", fontsize=8, color="#222222", linespacing=1.45,
    )
    ax.text(8.75, 4.25, "기술만", ha="center", va="center", fontsize=12, color="#8a5418", fontweight="bold")
    ax.text(
        8.75, 3.85,
        "분류는 생산·기계\n부처는 과기부 등\n"
        f"{eok('gov_b_only_eok')}억 · {n('n_b_only')}건",
        ha="center", va="top", fontsize=8, color="#8a5418", linespacing=1.45,
    )

    ax.text(
        6.0, 0.78,
        "부처 중심  =  부처만  +  둘 다          기술 중심  =  둘 다  +  기술만",
        ha="center", va="center", fontsize=10, color="#222222",
    )
    ax.text(
        6.0, 0.28,
        "왼쪽 원: 소관이 농촌진흥청·농림축산식품부     오른쪽 원: 주분류가 작물·축산·농업기계     원 밖은 어느 모집단에도 넣지 않음",
        ha="center", va="center", fontsize=8, color="#333333",
    )

    path = FIG_DIR / "17_population_venn.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return None


MACHINERY_MIDS = {"농공 기술", "농업기계학", "농업기계/설비", "농업·식품 기계·설비"}
CROSS_ERAS = (
    (2006, 2009, "2006–2009"),
    (2010, 2017, "2010–2017"),
    (2018, 2022, "2018–2022"),
    (2023, 2024, "2023–2024"),
)


def fig_cross_ministry(rows):
    if not rows:
        return "cross_ministry_share_by_mid.csv 없음"
    others = sorted({r["cls1_mid"] for r in rows if r["cls1_mid"] not in MACHINERY_MIDS})
    palette = [
        "#2f6f4e", "#3d7ea6", "#6b4c9a", "#b85c38", "#1d4e89",
        "#6b8f71", "#8a6a2f", "#5c6b73", "#9a4d6b", "#444444",
    ]
    color = {name: palette[i % len(palette)] for i, name in enumerate(others)}
    for name in MACHINERY_MIDS:
        color[name] = "#c47b2b"

    fig, axes = plt.subplots(4, 1, figsize=(11.2, 11.6), sharey=True)
    for ax, (y0, y1, title) in zip(axes, CROSS_ERAS):
        subset = [r for r in rows if y0 <= int(float(r["year"])) <= y1]
        mids = sorted({r["cls1_mid"] for r in subset}, key=lambda m: (m in MACHINERY_MIDS, m))
        for mid in mids:
            pts = sorted(
                (r for r in subset if r["cls1_mid"] == mid),
                key=lambda r: int(float(r["year"])),
            )
            xs = [int(float(r["year"])) for r in pts]
            ys = [100 * float(r["other_share"]) for r in pts]
            ax.plot(
                xs, ys,
                color=color[mid],
                lw=2.5 if mid in MACHINERY_MIDS else 1.35,
                marker="o",
                ms=3.6,
                label=mid,
                zorder=3 if mid in MACHINERY_MIDS else 2,
            )
        ax.set_title(title, fontsize=11)
        ax.set_xlim(y0 - 0.4, y1 + 0.4)
        ax.set_xticks(range(y0, y1 + 1))
        ax.tick_params(axis="x", labelsize=7)
        ax.grid(axis="y", color="#ececec", lw=0.7)
        ax.set_ylim(0, 70)
        ax.legend(
            fontsize=7.5,
            frameon=False,
            loc="center left",
            bbox_to_anchor=(1.01, 0.5),
        )
    for ax in axes:
        ax.set_ylabel("부처 밖 비중 (%)")
    fig.suptitle("기술 중분류별 농업 담당 부처 밖 정부연구비 비중", fontsize=13, y=0.995)
    fig.subplots_adjust(left=0.07, right=0.72, hspace=0.38, top=0.94, bottom=0.08)
    path = FIG_DIR / "18_cross_ministry_share.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.text(
        0.07, 0.015,
        "주황은 기계 계열이다. 이름표가 바뀌면 선은 끊긴다. 분모는 그 중분류가 주분류인 정부연구비, "
        "분자는 농촌진흥청·농림축산식품부·파일상 농림수산식품부가 아닌 금액이다. "
        "다부처·범부처 사업·산림청·식약처는 분자에 들어간다. " + SOURCE,
        fontsize=7, color="#333333",
    )
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return None


# Official concordance is absent. These are same-field renames, not a statistical match.
# 농.원예작물 and 농생물.화학 mix two later fields, so they stay out.
FIELD_OF_MID = {
    "식량작물과학": "식량작물",
    "원예작물과학": "원예·특용",
    "원예특용작물과학": "원예·특용",
    "축산": "축산",
    "동물자원과학": "축산",
    "수의학.수의과학": "수의",
    "수의과학": "수의",
    "농생물학": "농생물·작물보호",
    "농생물학/작물보호": "농생물·작물보호",
    "농화학": "농화학",
    "농수축산물 위생/품질관리": "품질·안전",
    "농수축산물 안전": "품질·안전",
    "농수축산물 품질·안전 관리": "품질·안전",
    "농업환경생태": "농업환경",
    "농공 기술": "농업기계",
    "농업기계학": "농업기계",
    "농업기계/설비": "농업기계",
    "농업·식품 기계·설비": "농업기계",
}
FIELD_EXCLUDED_MIDS = {"농.원예작물", "농생물.화학"}
FIELD_ORDER = [
    "식량작물", "원예·특용", "축산", "수의", "농생물·작물보호",
    "농화학", "품질·안전", "농업환경", "농업기계",
]
FIELD_COLOR = {
    "식량작물": "#2f6f4e",
    "원예·특용": "#6b8f71",
    "축산": "#3d7ea6",
    "수의": "#6b4c9a",
    "농생물·작물보호": "#1d4e89",
    "농화학": "#b85c38",
    "품질·안전": "#8a6a2f",
    "농업환경": "#3f8f7a",
    "농업기계": "#c47b2b",
}


def _harmonized_fields(rows):
    unknown = sorted({
        r["cls1_mid"] for r in rows
        if r["cls1_mid"] not in FIELD_OF_MID and r["cls1_mid"] not in FIELD_EXCLUDED_MIDS
    })
    if unknown:
        return None, "묶지 않은 중분류: " + ", ".join(unknown)
    pooled = {}
    for r in rows:
        field = FIELD_OF_MID.get(r["cls1_mid"])
        if field is None:
            continue
        year = int(float(r["year"]))
        slot = pooled.setdefault(field, {}).setdefault(year, {
            "n": 0, "total": 0.0, "other": 0.0, "labels": [],
        })
        slot["n"] += int(float(r["n"]))
        slot["total"] += float(r["gov_total_eok"])
        slot["other"] += float(r["gov_other_eok"])
        slot["labels"].append(r["cls1_mid"])
    out = []
    for field in FIELD_ORDER:
        for year in sorted(pooled.get(field, {})):
            slot = pooled[field][year]
            share = slot["other"] / slot["total"] if slot["total"] else None
            out.append({
                "year": year,
                "field": field,
                "n": slot["n"],
                "gov_total_eok": round(slot["total"], 2),
                "gov_other_eok": round(slot["other"], 2),
                "other_share": None if share is None else round(share, 4),
                "source_mids": "|".join(slot["labels"]),
            })
    path = TABLE_DIR / "cross_ministry_share_by_field.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    return out, None


def fig_cross_ministry_harmonized(rows):
    if not rows:
        return "cross_ministry_share_by_mid.csv 없음"
    pooled, err = _harmonized_fields(rows)
    if err:
        return err
    fig, ax = plt.subplots(figsize=(11.4, 5.8))
    for field in FIELD_ORDER:
        pts = [r for r in pooled if r["field"] == field]
        xs = [r["year"] for r in pts]
        ys = [100 * r["other_share"] for r in pts]
        ax.plot(
            xs, ys,
            color=FIELD_COLOR[field],
            lw=2.6 if field == "농업기계" else 1.45,
            marker="o",
            ms=3.4,
            label=field,
            zorder=3 if field == "농업기계" else 2,
        )
    ax.set_xlim(2005.5, 2024.5)
    ax.set_xticks(range(2006, 2025))
    ax.tick_params(axis="x", labelsize=7, labelrotation=45)
    ax.set_ylim(0, 70)
    ax.set_ylabel("부처 밖 비중 (%)")
    ax.set_title("통합 분야별 농업 담당 부처 밖 정부연구비 비중")
    ax.grid(axis="y", color="#ececec", lw=0.7)
    ax.legend(fontsize=8, frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(left=0.08, right=0.78, bottom=0.16, top=0.90)
    path = FIG_DIR / "19_cross_ministry_share_harmonized.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.text(
        0.08, 0.02,
        "같은 분야의 이름표는 한 선이다. 2006–2009년 농.원예작물·농생물.화학은 두 분야가 섞여 넣지 않았다. "
        "농업환경은 2018년부터 있다. " + SOURCE,
        fontsize=7, color="#333333",
    )
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return None


def fig_coverage(join_rows, cov_rows):
    # join file may live in quality dir
    from ntislib import QUALITY_DIR

    path = QUALITY_DIR / "join_validation.csv"
    rows = []
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["dataset"] != "funding_inflation_check"]
    if not rows:
        return "join_validation 없음"
    labels = [r["dataset"] for r in rows]
    same = [100 * float(r["match_rate_same_year"] or 0) for r in rows]
    anyy = [100 * float(r["match_rate_any_year"] or 0) for r in rows]
    import numpy as np

    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(labels))
    ax.bar(x - 0.15, same, width=0.3, label="과제번호+수행연도")
    ax.bar(x + 0.15, anyy, width=0.3, label="과제번호만")
    ax.set_xticks(x, labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("연결률 (%)")
    ax.set_ylim(0, 100)
    ax.set_title("과제-성과·공동위탁 연결률")
    ax.legend(fontsize=8)
    _finish(
        fig,
        FIG_DIR / "16_linkage_and_coverage.png",
        "분모는 성과·참여 행. 2024년 성과만 2024년 과제에 붙인 비율이 아니다. 금액 칸의 팽창 점검은 표 참고. " + SOURCE,
    )
    return None


def main() -> None:
    ensure_dirs()
    _font()
    skipped = []
    inv = _read("investment_by_year.csv")
    for fn in (fig_investment, fig_share):
        msg = fn(inv)
        if msg:
            skipped.append(msg)
    msg = fig_ministry(_read("ministry_investment_A.csv"))
    if msg:
        skipped.append(msg)
    buckets = _read("tech_bucket_by_year.csv")
    msg = _stacked_buckets(
        buckets,
        "기술분류 버킷별 농업계열 R&D 정부연구비",
        FIG_DIR / "04_tech_portfolio_buckets.png",
        "농업계열 대분류 안을 보여 준다. 기술 중심은 작물·축산·농업기계 층이다. 식품·산림·수산·미분화는 이 그림에 있어도 기술 중심에 넣지 않는다. " + SOURCE,
    )
    if msg:
        skipped.append(msg)
    msg = fig_heatmap(buckets)
    if msg:
        skipped.append(msg)
    for fn, name in (
        (fig_performer, "performer_A_by_year.csv"),
        (fig_heatmap_actor, "bucket_by_performer_A_2018_2024.csv"),
        (fig_stage, "stage_A_by_year.csv"),
        (fig_firm, "collaboration_A_by_year.csv"),
        (fig_collab, "collaboration_A_by_year.csv"),
        (fig_outcomes, "outcomes_A_by_occurrence_year.csv"),
        (fig_outcome_bucket, "outcomes_by_bucket_project_years_2016_2024.csv"),
        (fig_mech, "labor_saving_trends.csv"),
        (fig_labor, "labor_saving_trends.csv"),
        (fig_population, "population_comparison.csv"),
        (fig_population_venn, "population_comparison.csv"),
        (fig_cross_ministry, "cross_ministry_share_by_mid.csv"),
        (fig_cross_ministry_harmonized, "cross_ministry_share_by_mid.csv"),
    ):
        msg = fn(_read(name))
        if msg:
            skipped.append(f"{name}: {msg}")
    msg = fig_coverage([], [])
    if msg:
        skipped.append(msg)
    note = DOCS_DIR / "figures_skipped.md"
    if skipped:
        note.write_text("# 만들지 않은 그림\n\n" + "\n".join(f"- {s}" for s in skipped) + "\n", encoding="utf-8")
    else:
        n_png = len(list(FIG_DIR.glob("*.png")))
        note.write_text(
            f"# 그림\n\n{n_png}개 그림을 생성했다. 임의 데이터는 쓰지 않았다.\n",
            encoding="utf-8",
        )
    print("figures", len(list(FIG_DIR.glob('*.png'))), "skipped", skipped, flush=True)


if __name__ == "__main__":
    main()
