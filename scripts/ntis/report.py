"""Check that the exploratory report inputs exist.

The Korean narrative is maintained in docs/ntis/agriculture_innovation_eda_report.md.
This script does not overwrite it. It records which tables and figures are present.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "outputs" / "ntis" / "agriculture_eda" / "tables"
FIGS = ROOT / "outputs" / "ntis" / "agriculture_eda" / "figures"
DOCS = ROOT / "docs" / "ntis"
REPORT = DOCS / "agriculture_innovation_eda_report.md"

REQUIRED_TABLES = [
    "investment_by_year.csv",
    "population_comparison.csv",
    "labor_saving_trends.csv",
    "funding_outcome_intensity_A.csv",
    "collaboration_A_by_year.csv",
    "patent_identifier_quality.csv",
]
REQUIRED_DOCS = [
    "agriculture_innovation_eda_report.md",
    "agriculture_population_rules.md",
    "labor_saving_candidate_rules.md",
    "government_rd_variable_feasibility.md",
    "patent_linkage_feasibility.md",
    "external_data_requirements.md",
    "research_model_feasibility.md",
    "data_model.md",
    "funding_field_validation.md",
]


def main() -> None:
    missing = []
    for name in REQUIRED_TABLES:
        if not (TABLES / name).exists():
            missing.append(f"tables/{name}")
    for name in REQUIRED_DOCS:
        if not (DOCS / name).exists():
            missing.append(f"docs/{name}")
    figures = sorted(p.name for p in FIGS.glob("*.png")) if FIGS.exists() else []
    if len(figures) < 16:
        missing.append(f"figures:{len(figures)}")
    stamp = {
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "narrative_report": str(REPORT.relative_to(ROOT)),
        "narrative_overwritten": False,
        "n_figures": len(figures),
        "figures": figures,
        "missing": missing,
    }
    out = ROOT / "outputs" / "ntis" / "agriculture_eda" / "report_manifest.json"
    out.write_text(json.dumps(stamp, ensure_ascii=False, indent=2), encoding="utf-8")
    if missing:
        raise SystemExit("report inputs missing: " + ", ".join(missing))
    print("report inputs ok", len(figures), "figures")


if __name__ == "__main__":
    main()
