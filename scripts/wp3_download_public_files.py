"""WP3: 공개(로그인 불필요) 보조 자료 다운로드.

- 농림축산식품부 「2025 농림축산식품 주요통계」 PDF (공공누리 출처표시)
- 법무부 「2025 출입국·외국인정책 통계연보」 통계표 엑셀 zip + 용어설명 PDF

첨부파일 URL은 게시글 페이지에서 실행 시점에 다시 읽는다(게시판 첨부 ID가 바뀔 수 있음).
사용법: python scripts/wp3_download_public_files.py [--outroot data/agriculture/raw]
"""
import argparse
import os
import re
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

POSTS = [
    # (subdir, 게시글 URL, 첨부 링크 텍스트 정규식)
    ("mafra_main_stats", "https://www.mafra.go.kr/bbs/home/789/576210/artclView.do", r"주요통계"),
    ("moj_immigration", "https://moj.go.kr/bbs/immigration/228/607939/artclView.do", r"(엑셀|용어)"),
]


def ext_from_magic(b):
    if b.startswith(b"%PDF"):
        return ".pdf"
    if b.startswith(b"PK"):
        return ".zip"
    return ".bin"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outroot", default="data/agriculture/raw")
    args = ap.parse_args()
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (research data collection; WP3)"
    for sub, post, pat in POSTS:
        r = s.get(post, timeout=60)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        links = [(a.get_text(strip=True), urljoin(post, a["href"]))
                 for a in soup.find_all("a", href=True)
                 if "download.do" in a["href"] and re.search(pat, a.get_text())]
        os.makedirs(os.path.join(args.outroot, sub), exist_ok=True)
        for i, (title, url) in enumerate(links):
            d = s.get(url, timeout=300)
            d.raise_for_status()
            name = f"{sub}_{i}{ext_from_magic(d.content[:4])}"
            path = os.path.join(args.outroot, sub, name)
            with open(path, "wb") as f:
                f.write(d.content)
            print(f"{sub}\t{name}\t{len(d.content)}\t{title[:60]}\t{url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
