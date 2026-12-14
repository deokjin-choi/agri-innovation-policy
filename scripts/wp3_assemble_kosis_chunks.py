"""Reassemble KOSIS CSV extracts exported from the KOSIS web UI in chunks.

KOSIS refuses scripted calls to its internal download endpoints ("직접 URL 생성 호출
방식은 제공하지 않습니다"), so WP3 exported tables through the regular web UI
(대용량 다운로드, CSV, all periods) inside a browser session. Each export was
gzip-compressed and base64-encoded in the page, then pulled out in chunks of at
most 24,000 characters. Each chunk is a JSON string {"m": meta, "k": idx, "d": b64}
saved to a text file. This script concatenates the chunks, verifies the chunk
count, decompresses and writes a UTF-8 CSV.

For a reproducible re-download use scripts/wp3_kosis_openapi.py (requires a free
KOSIS OpenAPI key in the KOSIS_API_KEY environment variable).

Usage:
    python wp3_assemble_kosis_chunks.py OUT.csv CHUNK_FILE [CHUNK_FILE ...]
"""
import base64
import gzip
import json
import sys


def load_chunk(path):
    raw = open(path, encoding="utf-8").read()
    start = raw.find("{")
    outer, _ = json.JSONDecoder().raw_decode(raw[start:])
    value = outer["result"]["value"] if "result" in outer else outer
    if isinstance(value, str):
        value = json.loads(value[value.find("{"):])
    return value


def main(out, paths):
    chunks = sorted((load_chunk(p) for p in paths), key=lambda c: c["k"])
    meta = chunks[0]["m"]
    if len(chunks) != meta["chunks"] or [c["k"] for c in chunks] != list(range(meta["chunks"])):
        raise SystemExit(f"chunk mismatch: have {[c['k'] for c in chunks]}, expected {meta['chunks']}")
    b64 = "".join(c["d"] for c in chunks)
    if len(b64) != meta["b64"]:
        raise SystemExit(f"length mismatch {len(b64)} != {meta['b64']}")
    data = gzip.decompress(base64.b64decode(b64))
    with open(out, "wb") as fh:
        fh.write(data)
    n = data.decode("utf-8").count("\n") + 1
    print(f"{out}: {len(data)} bytes, {n} lines, meta={meta}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
