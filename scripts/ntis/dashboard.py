"""Standalone HTML dashboard from aggregate CSVs. No microdata."""

from __future__ import annotations

import base64
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ntislib import DASH_DIR, FIG_DIR, TABLE_DIR, ensure_dirs  # noqa: E402


def _read(name: str) -> list[dict]:
    path = TABLE_DIR / name
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    ensure_dirs()
    payload = {
        "investment": _read("investment_by_year.csv"),
        "ministry": _read("ministry_investment_A.csv"),
        "buckets": _read("tech_bucket_by_year.csv"),
        "performers": _read("performer_A_by_year.csv"),
        "collab": _read("collaboration_A_by_year.csv"),
        "outcomes": _read("outcomes_A_by_occurrence_year.csv"),
        "labor": _read("labor_saving_trends.csv"),
        "population": _read("population_comparison.csv"),
    }
    # Embed figures. The IDE preview does not load ../figures from the HTML file.
    figure_html = []
    for path in sorted(FIG_DIR.glob("*.png")):
        uri = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
        figure_html.append(f'<img src="{uri}" alt="{path.name}"/>')
    figures_block = "\n".join(figure_html)
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<title>한국 농업 R&D 탐색 대시보드</title>
<style>
body {{ font-family: "Apple SD Gothic Neo", sans-serif; margin: 24px; color: #1c1c1c; background: #f7f6f3; }}
h1 {{ font-size: 1.4rem; }}
h2 {{ font-size: 1.05rem; margin-top: 1.6rem; }}
.note {{ color: #444; font-size: 0.85rem; max-width: 900px; }}
select {{ margin-right: 8px; }}
table {{ border-collapse: collapse; background: white; font-size: 0.82rem; }}
td, th {{ border: 1px solid #ddd; padding: 4px 8px; text-align: right; }}
th {{ background: #eef3ee; text-align: left; }}
img {{ display: block; width: min(980px, 100%); height: auto; background: white; border: 1px solid #e5e5e5; margin: 12px 0; }}
.grid {{ display: block; }}
</style>
</head>
<body>
<h1>한국 농업혁신 시스템 — NTIS 탐색 대시보드</h1>
<p class="note">집계표만 담았다. 과제 원문, 기관 식별자, 개인정보는 없다. 금액은 명목 억원이다.
부처 중심은 농촌진흥청·농림축산식품부·파일상 농림수산식품부이다. 기술 중심은 과학기술표준분류 주분류가 농업 생산 또는 농업기계인 과제이다.
보안과제는 원천 미제공이다. 분류 개편(2009·2018·2023) 전후 기술버킷은 같은 코드가 아니다.</p>
<label>연도 <select id="year"></select></label>
<h2>선택한 연도</h2>
<table id="snap"></table>
<h2>Data coverage · Investment</h2>
<div class="grid" id="figs">
{figures_block}
</div>
<script id="data" type="application/json">{json.dumps(payload, ensure_ascii=False)}</script>
<script>
const data = JSON.parse(document.getElementById('data').textContent);
const years = (data.investment || []).map(r => r.year);
const sel = document.getElementById('year');
years.forEach(y => {{ const o = document.createElement('option'); o.value = y; o.textContent = y; sel.appendChild(o); }});
if (years.length) sel.value = years[years.length - 1];
function num(v) {{ const n = Number(v); return Number.isFinite(n) ? n.toLocaleString('ko-KR') : ''; }}
function draw() {{
  const y = sel.value;
  const inv = (data.investment || []).find(r => r.year === y) || {{}};
  const lab = (data.labor || []).find(r => r.year === y) || {{}};
  const rows = [
    ['전체 과제 수', num(inv.n_national)],
    ['전체 정부연구비(억원)', num(inv.gov_national_eok)],
    ['부처 중심 과제 수', num(inv.n_a)],
    ['부처 중심 정부연구비(억원)', num(inv.gov_a_eok)],
    ['부처 중심 비중', inv.share_a],
    ['기술 중심 정부연구비(억원)', num(inv.gov_b_strict_eok)],
    ['노동절감 목적 키워드(억원)', num(lab.gov_purpose_eok)],
    ['공식 농업기계 분류(억원)', num(lab.gov_class_mech_eok)]
  ];
  document.getElementById('snap').innerHTML = '<tr><th>지표</th><th>값</th></tr>' +
    rows.map(r => '<tr><td style="text-align:left">'+r[0]+'</td><td>'+ (r[1] ?? '') +'</td></tr>').join('');
}}
sel.onchange = draw;
draw();
</script>
</body>
</html>
"""
    out = DASH_DIR / "index.html"
    out.write_text(html, encoding="utf-8")
    print("dashboard", out, flush=True)


if __name__ == "__main__":
    main()
