"""Inventory NTIS bulk ZIPs and write canonical Parquet.

ZIP 20261214-162934982 is a byte-identical superset of the project ZIP and the
outcome ZIP (CRC32). It is inventoried and not ingested.

Identifiers stay strings. Project and participant columns are renamed by
position onto the 2022–2024 labels. Original labels are written to
schema_mapping.csv.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import time
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from python_calamine import CalamineWorkbook

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ntislib import (  # noqa: E402
    LOG_DIR,
    META_DIR,
    PARQUET_DIR,
    PROV_COLS,
    RAW_DIR,
    ZIP_COMBO,
    canonical_headers,
    canonical_zip_for,
    cell_to_str,
    classify_inner,
    ensure_dirs,
    file_year,
    header_variant,
    is_note_sheet,
    row_is_empty,
    zip_id_from_name,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def list_zip_entries() -> list[dict]:
    rows = []
    for path in sorted(RAW_DIR.glob("*.zip")):
        zid = zip_id_from_name(path.name)
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                dataset, kind = classify_inner(info.filename)
                rows.append(
                    {
                        "zip_id": zid,
                        "zip_name": path.name,
                        "zip_bytes": path.stat().st_size,
                        "inner_name": info.filename,
                        "uncompressed_bytes": info.file_size,
                        "compressed_bytes": info.compress_size,
                        "crc32": f"{info.CRC:08x}",
                        "zip_date": f"{info.date_time[0]:04d}-{info.date_time[1]:02d}-{info.date_time[2]:02d}",
                        "file_year": file_year(info.filename) or "",
                        "dataset": dataset or "",
                        "kind": kind or "",
                    }
                )
    return rows


def choose_canonical(entries: list[dict]) -> list[dict]:
    by_name: dict[str, list[dict]] = defaultdict(list)
    for row in entries:
        by_name[row["inner_name"]].append(row)

    decisions = []
    for inner, group in sorted(by_name.items()):
        crcs = {g["crc32"] for g in group}
        sizes = {g["uncompressed_bytes"] for g in group}
        dataset = group[0]["dataset"]
        preferred = canonical_zip_for(dataset) if dataset else ""
        identical = len(crcs) == 1 and len(sizes) == 1
        chosen = None
        if identical and preferred:
            for g in group:
                if g["zip_id"] == preferred:
                    chosen = g
                    break
        reason = ""
        if not identical:
            reason = "CRC_OR_SIZE_MISMATCH_NOT_MERGED"
        elif chosen is None:
            reason = "NO_PREFERRED_ZIP"
        else:
            reason = "crc32_identical" if len(group) > 1 else "unique_file"
        for g in group:
            is_canon = chosen is not None and g["zip_id"] == chosen["zip_id"]
            decisions.append(
                {
                    **g,
                    "n_copies": len(group),
                    "crc_identical_across_zips": identical,
                    "is_canonical": is_canon,
                    "canonical_zip_id": chosen["zip_id"] if chosen else "",
                    "decision": reason if is_canon or chosen is None else "duplicate_of_canonical",
                }
            )
    return decisions


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def append_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    fields = list(rows[0].keys())
    with path.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new:
            w.writeheader()
        w.writerows(rows)


def load_manifest() -> dict:
    path = META_DIR / "processing_manifest.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"created_at": utc_now(), "files": {}, "phases": {}}


def save_manifest(manifest: dict) -> None:
    manifest["updated_at"] = utc_now()
    path = META_DIR / "processing_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def parquet_path(dataset: str, year: str, sheet: str, kind: str | None) -> Path:
    if dataset == "research_assets":
        safe = sheet.replace("/", "_")
        return PARQUET_DIR / dataset / safe / f"year={year}" / "data.parquet"
    if dataset == "human_resources" and kind:
        return PARQUET_DIR / dataset / kind / f"year={year}" / "data.parquet"
    return PARQUET_DIR / dataset / f"year={year}" / "data.parquet"


def extract_notes(wb: CalamineWorkbook) -> list[tuple[str, str]]:
    notes = []
    for name in wb.sheet_names:
        if not is_note_sheet(name):
            continue
        sheet = wb.get_sheet_by_name(name)
        lines = []
        for row in sheet.iter_rows():
            cells = []
            for cell in row:
                text = cell_to_str(cell)
                if text:
                    cells.append(text)
            if cells:
                lines.append(" ".join(cells))
        notes.append((name, "\n".join(lines)))
    return notes


def data_sheets(wb: CalamineWorkbook, dataset: str) -> list[str]:
    sheets = [s for s in wb.sheet_names if not is_note_sheet(s)]
    if dataset == "research_assets":
        return sheets
    if len(sheets) == 1:
        return sheets
    # Prefer the sheet whose name matches the dataset content.
    preferred = {
        "projects": "사업과제정보",
        "participants": "공동위탁정보",
        "patents": "국내(외)특허",
        "publications": "SCI(E)논문",
        "technology_fees": "기술료",
        "commercialization": "사업화",
        "human_resources": None,
    }.get(dataset)
    if preferred and preferred in sheets:
        return [preferred]
    return sheets


def header_row(sheet) -> tuple[int, list[str]]:
    for i, row in enumerate(sheet.iter_rows()):
        labels = [cell_to_str(c) or "" for c in row]
        nonempty = [x for x in labels if x]
        if len(nonempty) >= 5:
            # Trim trailing empties but keep internal blanks.
            while labels and labels[-1] == "":
                labels.pop()
            return i, labels
        if i >= 5:
            break
    raise ValueError(f"no header row in sheet {sheet.name}")


def write_parquet(
    sheet,
    header_index: int,
    columns: list[str],
    dest: Path,
    prov: dict,
) -> tuple[int, dict[str, int]]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".parquet.tmp")
    if tmp.exists():
        tmp.unlink()
    all_cols = columns + PROV_COLS
    schema = pa.schema([(c, pa.string()) for c in all_cols])
    writer = pq.ParquetWriter(tmp, schema, compression="zstd")
    batch = {c: [] for c in all_cols}
    n = 0
    type_counts: dict[str, int] = defaultdict(int)
    width = len(columns)

    def flush() -> None:
        if not batch[all_cols[0]]:
            return
        writer.write_table(pa.table(batch, schema=schema))
        for key in batch:
            batch[key].clear()

    for excel_i, row in enumerate(sheet.iter_rows()):
        if excel_i <= header_index:
            continue
        if n < 200:
            for cell in row:
                type_counts[type(cell).__name__] += 1
        values = [cell_to_str(row[j]) if j < len(row) else None for j in range(width)]
        if row_is_empty(values):
            continue
        for j, name in enumerate(columns):
            batch[name].append(values[j])
        batch["prov_zip_id"].append(prov["zip_id"])
        batch["prov_file"].append(prov["file"])
        batch["prov_sheet"].append(prov["sheet"])
        batch["prov_row"].append(str(excel_i + 1))
        batch["prov_file_year"].append(prov["year"])
        batch["prov_crc32"].append(prov["crc32"])
        batch["prov_header_variant"].append(prov["variant"])
        batch["prov_asset_type"].append(prov.get("asset_type") or "")
        n += 1
        if n % 8000 == 0:
            flush()
    flush()
    writer.close()
    if n == 0:
        tmp.unlink(missing_ok=True)
        return 0, type_counts
    tmp.replace(dest)
    return n, type_counts


def ingest_entries(
    canonical_rows: list[dict],
    years: set[str] | None,
    datasets: set[str] | None,
    inventory_only: bool,
    force: bool,
) -> None:
    ensure_dirs()
    manifest = load_manifest()
    errors: list[dict] = []
    sheet_rows: list[dict] = []
    schema_rows: list[dict] = []

    targets = [
        r
        for r in canonical_rows
        if r["is_canonical"] and r["dataset"] and (not years or r["file_year"] in years) and (not datasets or r["dataset"] in datasets)
    ]
    print(f"canonical files to open: {len(targets)} inventory_only={inventory_only}", flush=True)
    log_path = LOG_DIR / "ingest.jsonl"

    for idx, row in enumerate(targets, start=1):
        key = f"{row['zip_id']}|{row['inner_name']}|{row['crc32']}"
        zip_path = RAW_DIR / row["zip_name"]
        t0 = time.time()
        status = {"key": key, "started_at": utc_now()}
        print(f"[{idx}/{len(targets)}] {row['inner_name']}", flush=True)
        try:
            with zipfile.ZipFile(zip_path) as zf:
                info = zf.getinfo(row["inner_name"])
                raw = zf.read(info)
            sha = hashlib.sha256(raw).hexdigest()
            wb = CalamineWorkbook.from_filelike(io.BytesIO(raw))
            notes = extract_notes(wb)
            note_dir = META_DIR / "notes"
            for note_name, text in notes:
                safe = f"{row['dataset']}_{row['file_year']}_{note_name}".replace("/", "_")
                (note_dir / f"{safe}.txt").write_text(text, encoding="utf-8")

            sheets = data_sheets(wb, row["dataset"])
            file_records = []
            for sheet_name in sheets:
                sheet = wb.get_sheet_by_name(sheet_name)
                h_i, original = header_row(sheet)
                try:
                    canon, method = canonical_headers(row["dataset"], original)
                except ValueError as exc:
                    errors.append(
                        {
                            "zip_id": row["zip_id"],
                            "inner_name": row["inner_name"],
                            "sheet": sheet_name,
                            "error": str(exc),
                            "at": utc_now(),
                        }
                    )
                    sheet_rows.append(
                        {
                            "zip_id": row["zip_id"],
                            "inner_name": row["inner_name"],
                            "dataset": row["dataset"],
                            "file_year": row["file_year"],
                            "sheet": sheet_name,
                            "header_row_excel": "",
                            "n_rows_reported": sheet.height,
                            "n_cols": len(original),
                            "note_sheets": "|".join(n for n, _ in notes),
                            "status": "schema_mismatch",
                            "error": str(exc),
                        }
                    )
                    continue
                variant = header_variant(row["dataset"], row["file_year"])
                asset = sheet_name if row["dataset"] == "research_assets" else (row["kind"] or "")
                kind = row["kind"] or None
                dest = parquet_path(row["dataset"], row["file_year"], sheet_name, kind if row["dataset"] == "human_resources" else None)
                mapping = []
                for pos, (src, dst) in enumerate(zip(original, canon)):
                    mapping.append(
                        {
                            "dataset": row["dataset"],
                            "file_year": row["file_year"],
                            "sheet": sheet_name,
                            "position": pos,
                            "original_name": src,
                            "canonical_name": dst,
                            "mapping_method": method,
                            "header_variant": variant,
                            "names_differ": src != dst,
                        }
                    )
                schema_rows.extend(mapping)
                header_dump = {
                    "dataset": row["dataset"],
                    "file_year": row["file_year"],
                    "sheet": sheet_name,
                    "original": original,
                    "canonical": canon,
                    "method": method,
                    "variant": variant,
                }
                hpath = META_DIR / "headers" / f"{row['dataset']}_{row['file_year']}_{sheet_name}.json".replace("/", "_")
                hpath.write_text(json.dumps(header_dump, ensure_ascii=False, indent=2), encoding="utf-8")

                prev = manifest["files"].get(key + "|" + sheet_name)
                already = (
                    not force
                    and prev
                    and prev.get("status") == "ok"
                    and prev.get("sha256") == sha
                    and dest.exists()
                    and not inventory_only
                )
                written = prev.get("rows_written") if already else None
                type_counts = {}
                if inventory_only:
                    file_status = "inventory_only"
                elif already:
                    file_status = "skipped_existing"
                else:
                    prov = {
                        "zip_id": row["zip_id"],
                        "file": row["inner_name"],
                        "sheet": sheet_name,
                        "year": row["file_year"],
                        "crc32": row["crc32"],
                        "variant": variant,
                        "asset_type": asset,
                    }
                    written, type_counts = write_parquet(sheet, h_i, canon, dest, prov)
                    file_status = "ok" if written else "empty"
                sheet_rows.append(
                    {
                        "zip_id": row["zip_id"],
                        "inner_name": row["inner_name"],
                        "dataset": row["dataset"],
                        "file_year": row["file_year"],
                        "sheet": sheet_name,
                        "header_row_excel": h_i + 1,
                        "n_rows_reported": max(sheet.height - (h_i + 1), 0),
                        "n_cols": len(canon),
                        "note_sheets": "|".join(n for n, _ in notes),
                        "parquet": str(dest.relative_to(PARQUET_DIR.parent.parent.parent)) if dest.exists() else "",
                        "rows_written": written if written is not None else "",
                        "sha256": sha,
                        "status": file_status,
                        "error": "",
                    }
                )
                manifest["files"][key + "|" + sheet_name] = {
                    "status": "ok" if file_status in ("ok", "skipped_existing", "inventory_only") else file_status,
                    "sha256": sha,
                    "rows_written": written,
                    "parquet": str(dest) if dest.exists() else "",
                    "finished_at": utc_now(),
                    "type_counts_first_rows": type_counts,
                    "dataset": row["dataset"],
                    "file_year": row["file_year"],
                    "sheet": sheet_name,
                }
                file_records.append(file_status)
            wb.close()
            del raw
            status.update(
                {
                    "status": "ok",
                    "elapsed_sec": round(time.time() - t0, 2),
                    "sheets": file_records,
                    "sha256": sha,
                }
            )
        except Exception as exc:
            status.update({"status": "error", "error": repr(exc), "elapsed_sec": round(time.time() - t0, 2)})
            errors.append(
                {
                    "zip_id": row["zip_id"],
                    "inner_name": row["inner_name"],
                    "sheet": "",
                    "error": repr(exc),
                    "at": utc_now(),
                }
            )
            print(f"  ERROR {exc}", flush=True)
        with log_path.open("a", encoding="utf-8") as lf:
            lf.write(json.dumps({"at": utc_now(), **row, **status}, ensure_ascii=False) + "\n")
        save_manifest(manifest)
        print(f"  {status.get('status')} {status.get('elapsed_sec')}s", flush=True)

    # Sheet inventory is rewritten from this run plus any previous rows for files not in scope.
    prev_sheet = META_DIR / "sheet_inventory.csv"
    previous = []
    if prev_sheet.exists() and (years or datasets):
        with prev_sheet.open(encoding="utf-8-sig", newline="") as f:
            previous = list(csv.DictReader(f))
        touched = {(r["inner_name"], r["sheet"]) for r in sheet_rows}
        previous = [r for r in previous if (r.get("inner_name"), r.get("sheet")) not in touched]
    write_csv(prev_sheet, previous + sheet_rows)
    schema_path = META_DIR / "schema_mapping.csv"
    prev_schema = []
    if schema_path.exists() and (years or datasets):
        with schema_path.open(encoding="utf-8-sig", newline="") as f:
            prev_schema = list(csv.DictReader(f))
        touched = {
            (r["dataset"], str(r["file_year"]), r["sheet"], str(r["position"])) for r in schema_rows
        }
        prev_schema = [
            r
            for r in prev_schema
            if (r.get("dataset"), str(r.get("file_year")), r.get("sheet"), str(r.get("position"))) not in touched
        ]
    elif schema_path.exists() and not years and not datasets:
        prev_schema = []
    write_csv(schema_path, prev_schema + schema_rows)
    write_csv(META_DIR / "processing_errors.csv", errors)
    if errors:
        print(f"errors: {len(errors)}", flush=True)


def write_inventory_tables(entries: list[dict], decisions: list[dict]) -> None:
    ensure_dirs()
    write_csv(META_DIR / "zip_entries.csv", entries)
    write_csv(META_DIR / "duplicate_source_analysis.csv", decisions)
    canon = []
    for d in decisions:
        if d["is_canonical"]:
            canon.append(
                {
                    "dataset": d["dataset"],
                    "file_year": d["file_year"],
                    "inner_name": d["inner_name"],
                    "canonical_zip_id": d["zip_id"],
                    "crc32": d["crc32"],
                    "uncompressed_bytes": d["uncompressed_bytes"],
                    "n_copies": d["n_copies"],
                    "decision": d["decision"],
                    "kind": d["kind"],
                }
            )
    write_csv(META_DIR / "canonical_source_manifest.csv", canon)
    file_inv = []
    for d in decisions:
        file_inv.append(
            {
                "zip_id": d["zip_id"],
                "inner_name": d["inner_name"],
                "file_year": d["file_year"],
                "dataset": d["dataset"],
                "uncompressed_bytes": d["uncompressed_bytes"],
                "crc32": d["crc32"],
                "is_canonical": d["is_canonical"],
                "canonical_zip_id": d["canonical_zip_id"],
                "crc_identical_across_zips": d["crc_identical_across_zips"],
                "decision": d["decision"],
            }
        )
    write_csv(META_DIR / "file_inventory.csv", file_inv)
    mismatches = [d for d in decisions if not d["crc_identical_across_zips"] and d["n_copies"] > 1]
    if mismatches:
        print("WARNING crc mismatches", len(mismatches))
    else:
        dup_names = len({d["inner_name"] for d in decisions if d["n_copies"] > 1})
        print(f"duplicate filenames with identical CRC32: {dup_names}")
        print(f"canonical files: {sum(1 for d in decisions if d['is_canonical'])}")
        print(f"combo zip excluded from ingest: {ZIP_COMBO}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", default="", help="Comma-separated years. Empty = all.")
    parser.add_argument("--datasets", default="", help="Comma-separated dataset names.")
    parser.add_argument("--inventory-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    years = {y.strip() for y in args.years.split(",") if y.strip()} or None
    datasets = {d.strip() for d in args.datasets.split(",") if d.strip()} or None
    t0 = time.time()
    entries = list_zip_entries()
    decisions = choose_canonical(entries)
    write_inventory_tables(entries, decisions)
    ingest_entries(decisions, years, datasets, args.inventory_only, args.force)
    print(f"done in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
