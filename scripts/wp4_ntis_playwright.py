#!/usr/bin/env python3
"""NTIS Excel collection via local Chrome + Playwright persistent profile.

Uses the real NTIS UI (export dialog → download button) and
playwright expect_download / save_as. Does not reconstruct Excel HTTP calls.

Commands:
  login     Open Chrome; researcher logs in once; session is reused.
  status    Report login state for the persistent profile.
  verify    Small search download + local file validation.
  download  One search/download job (ministry × year × keyword).
  collect   Staged jobs (MAFRA/RDA, multi-year) after verify succeeds.

Profile (gitignored): data/private/ntis_browser_profile/
Outputs: data/ntis/pilot/playwright/  and  data/ntis/raw/playwright/
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIR = ROOT / "data" / "private" / "ntis_browser_profile"
PILOT_DIR = ROOT / "data" / "ntis" / "pilot" / "playwright"
RAW_DIR = ROOT / "data" / "ntis" / "raw" / "playwright"
LOG_PATH = ROOT / "data" / "ntis" / "pilot" / "playwright" / "run_log.jsonl"

NTIS_HOME = "https://www.ntis.go.kr/"
SEARCH_BASE = "https://www.ntis.go.kr/ThSearchProjectList.do"

# 논문작성 등 일반 연구 목적 코드 (UI select)
DEFAULT_PURPOSE = "26001"
DEFAULT_USE_NAME = "농업혁신정책연구_파일럿수집"


@dataclass
class Job:
    name: str
    year: int
    ministry: str | None
    search_word: str
    out_name: str
    dest: str = "pilot"  # pilot | raw


VERIFY_JOB = Job(
    name="verify_mechanization_2024",
    year=2024,
    ministry=None,
    search_word="농업 기계화",
    out_name="verify_mechanization_2024.xls",
    dest="pilot",
)

STAGE_JOBS: list[Job] = [
    Job("mafra_2024", 2024, "농림축산식품부", "연구", "mafra_2024_연구.xls", "raw"),
    Job("rda_2024", 2024, "농촌진흥청", "연구", "rda_2024_연구.xls", "raw"),
    Job("mafra_2023", 2023, "농림축산식품부", "연구", "mafra_2023_연구.xls", "raw"),
    Job("rda_2023", 2023, "농촌진흥청", "연구", "rda_2023_연구.xls", "raw"),
    Job("mafra_2022", 2022, "농림축산식품부", "연구", "mafra_2022_연구.xls", "raw"),
    Job("rda_2022", 2022, "농촌진흥청", "연구", "rda_2022_연구.xls", "raw"),
]


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _log(event: dict[str, Any]) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": _now(), **event}, ensure_ascii=False) + "\n")


def search_url(year: int, search_word: str, ministry: str | None = None) -> str:
    params: list[tuple[str, str]] = [
        ("searchWord", search_word),
        ("dbt", "project"),
        ("subPjt", "N"),
        ("searchCategory", "project"),
        ("navigation1[0]", str(year)),
    ]
    if ministry:
        params.append(("navigation4[0]", ministry))
    return f"{SEARCH_BASE}?{urlencode(params, quote_via=quote)}"


def launch_context(playwright, *, headless: bool = False):
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return playwright.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR),
        channel="chrome",
        headless=headless,
        accept_downloads=True,
        viewport={"width": 1400, "height": 900},
        locale="ko-KR",
        args=["--disable-blink-features=AutomationControlled"],
    )


def is_logged_in(page) -> bool:
    try:
        login_yn = page.locator("#loginYn").first
        if login_yn.count():
            val = login_yn.get_attribute("value") or ""
            if val == "1":
                return True
            if val == "0":
                return False
    except Exception:
        pass
    text = page.content()
    if "로그아웃" in text:
        return True
    if re.search(r">로그인<", text) and "로그아웃" not in text:
        return False
    # Fallback: userId field
    try:
        uid = page.locator("#userId").first
        if uid.count():
            v = uid.get_attribute("value") or ""
            if v.strip():
                return True
    except Exception:
        pass
    return False


def wait_for_login(page, timeout_sec: int = 600) -> bool:
    """Poll until researcher completes login in the visible Chrome window."""
    deadline = time.time() + timeout_sec
    print(
        f"[login] Chrome 창에서 NTIS에 로그인해 주세요. "
        f"최대 {timeout_sec}초 대기합니다…",
        flush=True,
    )
    page.goto(NTIS_HOME, wait_until="domcontentloaded")
    while time.time() < deadline:
        try:
            if is_logged_in(page):
                print("[login] 로그인 확인됨.", flush=True)
                return True
        except Exception:
            pass
        # Also try search page which always has loginYn
        if "ntis.go.kr" not in (page.url or ""):
            try:
                page.goto(NTIS_HOME, wait_until="domcontentloaded")
            except Exception:
                pass
        time.sleep(2)
    print("[login] 시간 초과 — 로그인되지 않음.", flush=True)
    return False


def ensure_login(page, *, timeout_sec: int = 600) -> bool:
    page.goto(NTIS_HOME, wait_until="domcontentloaded")
    page.wait_for_timeout(800)
    if is_logged_in(page):
        print("[login] 기존 세션 재사용.", flush=True)
        return True
    return wait_for_login(page, timeout_sec=timeout_sec)


def _dismiss_js_dialogs(page) -> None:
    def _handler(dialog):
        try:
            dialog.accept()
        except Exception:
            pass

    page.on("dialog", _handler)


def _fill_download_dialog(page, *, end_row: int | None = None) -> dict[str, Any]:
    """Open export layer and fill purpose / consents for realtime download."""
    info: dict[str, Any] = {}

    # Open dialog
    export_btn = page.locator("#exportData")
    export_btn.wait_for(state="visible", timeout=30000)
    export_btn.click()
    page.wait_for_timeout(1200)

    # Prefer 전체 대상 if present (radioChoiceY), else keep 선택 with list checks
    if page.locator("#radioChoiceY").count():
        page.locator("#radioChoiceY").check(force=True)
        page.wait_for_timeout(300)
    if page.locator("#layerChoiceAll").count():
        page.locator("#layerChoiceAll").check(force=True)
        page.wait_for_timeout(300)

    # Range (may be hidden for project <10k; set via JS anyway)
    total = page.locator("#totalCnt").get_attribute("value") or "0"
    info["totalCnt"] = total
    end = end_row if end_row is not None else int(total or 0)
    if end <= 0:
        raise RuntimeError("검색 결과가 0건이거나 totalCnt를 읽지 못함")
    page.evaluate(
        """([start, end]) => {
          const s = document.getElementById('layerStartRow');
          const e = document.getElementById('layerEndRow');
          const s2 = document.getElementById('startRow');
          const e2 = document.getElementById('endRow');
          if (s) s.value = String(start);
          if (e) e.value = String(end);
          if (s2) s2.value = String(start);
          if (e2) e2.value = String(end);
        }""",
        [1, end],
    )
    info["endRow"] = end

    # 항목: 전체
    if page.locator("#layerItemTotal").count():
        page.locator("#layerItemTotal").check(force=True)

    # 연구(활용)명
    if page.locator("#layerRschPrctuseNm").count():
        page.locator("#layerRschPrctuseNm").fill(DEFAULT_USE_NAME)

    # 요청 목적
    if page.locator("#layerRqstPurpCd").count():
        page.locator("#layerRqstPurpCd").select_option(DEFAULT_PURPOSE)

    # 동의 / 서약
    for sel in (
        "#layerResultSubmitY",
        "input[name*='layerResultSubmit'][value='Y']",
        "#layerPledgeY",
        "input[name*='layerPledge'][value='Y']",
    ):
        loc = page.locator(sel)
        if loc.count():
            try:
                loc.first.check(force=True)
            except Exception:
                pass

    # Ensure field checkboxes exist (loaded async)
    page.wait_for_timeout(800)
    n_items = page.locator("input[name*='itemList']").count()
    info["itemListCount"] = n_items
    if n_items == 0:
        # Re-trigger field load by toggling export
        raise RuntimeError("다운로드 항목 체크박스가 로드되지 않음")

    return info


def download_current_search(
    page,
    dest: Path,
    *,
    end_row: int | None = None,
    timeout_ms: int = 300_000,
) -> Path:
    """Click UI download on current search results page; save to dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    _dismiss_js_dialogs(page)

    info = _fill_download_dialog(page, end_row=end_row)
    _log({"event": "download_dialog_ready", **info, "dest": str(dest)})

    btn = page.locator("#layerBtnDownload").first
    btn.wait_for(state="visible", timeout=15000)

    with page.expect_download(timeout=timeout_ms) as dl_info:
        btn.click()
        # Some flows show timing alert first
        page.wait_for_timeout(500)

    download = dl_info.value
    suggested = download.suggested_filename or dest.name
    tmp = dest.with_suffix(dest.suffix + ".partial")
    download.save_as(str(tmp))
    tmp.replace(dest)
    _log(
        {
            "event": "download_saved",
            "path": str(dest),
            "suggested": suggested,
            "bytes": dest.stat().st_size,
            **info,
        }
    )
    return dest


def validate_xls(path: Path) -> dict[str, Any]:
    import pandas as pd

    size = path.stat().st_size
    out: dict[str, Any] = {
        "path": str(path),
        "bytes": size,
        "ok": False,
        "sheets": [],
        "error": None,
    }
    if size < 1000:
        out["error"] = "file too small"
        return out
    try:
        # NTIS exports are often xls (BIFF) with multiple sheets
        xl = pd.ExcelFile(path)
        out["sheets"] = list(xl.sheet_names)
        profiles = []
        for sheet in xl.sheet_names[:4]:
            df = xl.parse(sheet, dtype=str)
            sample_cols = [str(c) for c in list(df.columns)[:12]]
            # Detect ellipsis truncation in object cells
            ellipsis_n = 0
            for col in df.columns:
                s = df[col].dropna().astype(str)
                ellipsis_n += int(s.str.contains("…|\\.\\.\\.", regex=True).sum())
            profiles.append(
                {
                    "sheet": sheet,
                    "rows": int(len(df)),
                    "cols": int(df.shape[1]),
                    "columns_head": sample_cols,
                    "ellipsis_cells": ellipsis_n,
                }
            )
        out["profiles"] = profiles
        out["ok"] = any(p["rows"] > 0 for p in profiles)
    except Exception as e:
        out["error"] = str(e)
    return out


def run_job(page, job: Job, *, end_row: int | None = None) -> dict[str, Any]:
    url = search_url(job.year, job.search_word, job.ministry)
    out_dir = PILOT_DIR if job.dest == "pilot" else RAW_DIR
    dest = out_dir / job.out_name
    print(f"[job] {job.name}: {url}", flush=True)
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(1500)

    # Wait for result count
    try:
        page.wait_for_selector("#totalCnt, .search-result, .result-count", timeout=30000)
    except Exception:
        pass

    total = page.locator("#totalCnt").get_attribute("value") if page.locator("#totalCnt").count() else None
    print(f"[job] totalCnt={total}", flush=True)
    if total == "0" or total is None:
        # Empty keyword quirk: try alternate
        _log({"event": "job_zero_results", "job": asdict(job), "url": url})
        return {"job": asdict(job), "ok": False, "error": "zero_or_missing_totalCnt", "url": url}

    try:
        path = download_current_search(page, dest, end_row=end_row)
        validation = validate_xls(path)
        result = {"job": asdict(job), "ok": validation.get("ok"), "url": url, "validation": validation}
        _log({"event": "job_done", **result})
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        return result
    except Exception as e:
        # Screenshot for diagnosis
        shot = PILOT_DIR / f"fail_{job.name}.png"
        try:
            page.screenshot(path=str(shot), full_page=True)
        except Exception:
            shot = None
        result = {
            "job": asdict(job),
            "ok": False,
            "url": url,
            "error": str(e),
            "screenshot": str(shot) if shot else None,
        }
        _log({"event": "job_failed", **result})
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        return result


def cmd_login(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = launch_context(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        ok = ensure_login(page, timeout_sec=args.timeout)
        if ok:
            # Touch a search page to persist cookies
            page.goto(search_url(2024, "농업 기계화"), wait_until="domcontentloaded")
            page.wait_for_timeout(1000)
            print("[login] 프로필에 세션 저장됨:", PROFILE_DIR, flush=True)
        ctx.close()
        return 0 if ok else 1


def cmd_status(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = launch_context(p, headless=args.headless)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(NTIS_HOME, wait_until="domcontentloaded")
        page.wait_for_timeout(800)
        logged = is_logged_in(page)
        print(json.dumps({"logged_in": logged, "url": page.url, "profile": str(PROFILE_DIR)}, ensure_ascii=False))
        ctx.close()
        return 0 if logged else 1


def cmd_verify(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    PILOT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = launch_context(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not ensure_login(page, timeout_sec=args.timeout):
            ctx.close()
            return 1
        # Small cap for first proof if --max set
        end = args.max if args.max else None
        result = run_job(page, VERIFY_JOB, end_row=end)
        ctx.close()
        report = PILOT_DIR / "verify_report.json"
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0 if result.get("ok") else 1


def cmd_download(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    job = Job(
        name=args.name or f"{args.ministry or 'all'}_{args.year}",
        year=args.year,
        ministry=args.ministry,
        search_word=args.search_word,
        out_name=args.out or f"{args.ministry or 'all'}_{args.year}_{args.search_word}.xls",
        dest=args.dest,
    )
    with sync_playwright() as p:
        ctx = launch_context(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not ensure_login(page, timeout_sec=args.timeout):
            ctx.close()
            return 1
        result = run_job(page, job, end_row=args.max)
        ctx.close()
        return 0 if result.get("ok") else 1


def cmd_collect(args: argparse.Namespace) -> int:
    from playwright.sync_api import sync_playwright

    # Require prior verify success unless --force
    verify_report = PILOT_DIR / "verify_report.json"
    if not args.force:
        if not verify_report.exists():
            print("verify_report.json 없음 — 먼저 `verify`를 실행하세요.", flush=True)
            return 2
        prev = json.loads(verify_report.read_text(encoding="utf-8"))
        if not prev.get("ok"):
            print("verify 실패 상태 — --force 없이 collect 중단.", flush=True)
            return 2

    jobs = STAGE_JOBS[: args.limit] if args.limit else STAGE_JOBS
    results = []
    with sync_playwright() as p:
        ctx = launch_context(p, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not ensure_login(page, timeout_sec=args.timeout):
            ctx.close()
            return 1
        for i, job in enumerate(jobs):
            print(f"\n=== collect {i+1}/{len(jobs)} {job.name} ===", flush=True)
            results.append(run_job(page, job, end_row=args.max))
            # Respect rate limits
            time.sleep(args.sleep)
        ctx.close()

    out = RAW_DIR / "collect_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    ok_n = sum(1 for r in results if r.get("ok"))
    print(f"[collect] {ok_n}/{len(results)} ok → {out}", flush=True)
    return 0 if ok_n == len(results) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    login = sub.add_parser("login", help="Open Chrome for manual NTIS login")
    login.add_argument("--timeout", type=int, default=600)
    login.set_defaults(func=cmd_login)

    status = sub.add_parser("status", help="Check whether profile is logged in")
    status.add_argument("--headless", action="store_true")
    status.set_defaults(func=cmd_status)

    verify = sub.add_parser("verify", help="Small download proof")
    verify.add_argument("--timeout", type=int, default=600)
    verify.add_argument("--max", type=int, default=None, help="Cap rows (e.g. 20)")
    verify.set_defaults(func=cmd_verify)

    dl = sub.add_parser("download", help="Single ministry/year download")
    dl.add_argument("--year", type=int, required=True)
    dl.add_argument("--ministry", default=None)
    dl.add_argument("--search-word", default="연구")
    dl.add_argument("--name", default=None)
    dl.add_argument("--out", default=None)
    dl.add_argument("--dest", choices=["pilot", "raw"], default="pilot")
    dl.add_argument("--max", type=int, default=None)
    dl.add_argument("--timeout", type=int, default=600)
    dl.set_defaults(func=cmd_download)

    col = sub.add_parser("collect", help="Staged MAFRA/RDA multi-year collect")
    col.add_argument("--timeout", type=int, default=600)
    col.add_argument("--max", type=int, default=None)
    col.add_argument("--limit", type=int, default=None, help="Only first N stage jobs")
    col.add_argument("--sleep", type=float, default=8.0, help="Pause between jobs (sec)")
    col.add_argument("--force", action="store_true")
    col.set_defaults(func=cmd_collect)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    PILOT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
