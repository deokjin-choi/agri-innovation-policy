"""Run the NTIS bulk pipeline.

Examples
--------
python scripts/ntis/run_pipeline.py --all
python scripts/ntis/run_pipeline.py --phase inventory
python scripts/ntis/run_pipeline.py --phase pilot
python scripts/ntis/run_pipeline.py --phase ingestion
python scripts/ntis/run_pipeline.py --phase agriculture
python scripts/ntis/run_pipeline.py --phase eda
python scripts/ntis/run_pipeline.py --phase labor-saving
python scripts/ntis/run_pipeline.py --phase report
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = ROOT / ".venv" / "bin" / "python"
HERE = Path(__file__).resolve().parent
LOG = ROOT / "data" / "ntis" / "logs"
META = ROOT / "data" / "ntis" / "metadata"


def _run(script: str, extra: list[str] | None = None) -> None:
    cmd = [str(PY), str(HERE / script), *(extra or [])]
    print("+", " ".join(cmd), flush=True)
    t0 = time.time()
    subprocess.run(cmd, check=True)
    print(f"  finished {script} in {time.time()-t0:.1f}s", flush=True)


def write_environment() -> None:
    LOG.mkdir(parents=True, exist_ok=True)
    META.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(ROOT)
    info = {
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "disk_total_gb": round(usage.total / 1e9, 1),
        "disk_free_gb": round(usage.free / 1e9, 1),
        "venv": str(PY),
        "note": "원본 ZIP은 수정하지 않는다. Parquet·DuckDB·마트는 gitignore.",
    }
    (LOG / "environment.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    (META / "environment.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--phase", default="")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    phase = "all" if args.all or not args.phase else args.phase
    write_environment()
    force = ["--force"] if args.force else []
    if phase in ("all", "inventory"):
        _run("ingest.py", ["--inventory-only"])
    if phase in ("all", "pilot"):
        _run("ingest.py", ["--years", "2024", *force])
        _run("validate.py")
    if phase in ("all", "ingestion"):
        _run("ingest.py", force)
        _run("validate.py")
    if phase in ("all", "agriculture", "eda", "labor-saving"):
        _run("analyze.py")
    if phase in ("all", "report", "eda"):
        _run("figures.py")
        _run("dashboard.py")
        _run("report.py")
    if phase == "labor-saving":
        # analyze.py already writes labor outputs; report refresh is optional
        pass
    print("pipeline phase", phase, "done", flush=True)


if __name__ == "__main__":
    main()
