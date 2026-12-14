#!/usr/bin/env python3
"""Probe NTIS OpenAPI without/with key (env NTIS_API_KEY).

Usage:
  .venv/bin/python scripts/wp4_probe_openapi.py
  NTIS_API_KEY=... .venv/bin/python scripts/wp4_probe_openapi.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

import requests

OUT = Path(__file__).resolve().parents[1] / "data" / "ntis" / "pilot"
ENDPOINT = "https://www.ntis.go.kr/rndopen/openApi/pjtSearch/project"


def call(apprv_key: str | None, srwr: str = "농업") -> dict:
    params = {
        "SRWR": srwr,
        "collection": "project",
        "searchFd": "BI",
        "displayCnt": "1",
        "startPosition": "1",
    }
    if apprv_key:
        params["apprvKey"] = apprv_key
    r = requests.get(
        ENDPOINT,
        params=params,
        timeout=30,
        headers={"User-Agent": "agri-innovation-policy/wp4"},
    )
    return {
        "url": r.url,
        "status_code": r.status_code,
        "content_type": r.headers.get("content-type"),
        "body_head": r.text[:500],
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    key = os.environ.get("NTIS_API_KEY") or os.environ.get("NTIS_APPRV_KEY")
    results = {
        "no_key": call(None),
        "with_env_key": call(key) if key else {"skipped": "NTIS_API_KEY not set"},
    }
    path = OUT / "api_probe_results.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
