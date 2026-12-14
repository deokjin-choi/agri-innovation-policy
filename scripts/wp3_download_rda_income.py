"""WP3: download RDA 농산물소득조사 publications from 농사로 경영자료실 (public, no login).

Source list page: https://www.nongsaro.go.kr/portal/ps/pst/pstb/pstbc/mngmtDtaLst.ps?menuId=PS03213
Each post (nttSn) has one or more attachments served by /portal/bsFileDownload.do?ep=<token>.
Tokens are read from the post page at run time; nothing is hard-coded except post IDs.

Usage:
    python scripts/wp3_download_rda_income.py            # default selection below
    python scripts/wp3_download_rda_income.py 788 795    # specific nttSn values
"""
import os
import re
import sys
import time
from urllib.parse import unquote

import requests
from bs4 import BeautifulSoup

BASE = "https://www.nongsaro.go.kr"
LIST = BASE + "/portal/ps/pst/pstb/pstbc/mngmtDtaLst.ps"
DETAIL = BASE + "/portal/ps/pst/pstb/pstbc/mngmtDtaDtl.ps"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "agriculture", "raw", "rda_income_yearbooks")

# nttSn -> label. Yearbooks (전국) for 2003, 2005, 2010, 2015, 2020, 2024, 2025 and the
# 1977-2018 crop-level 생산비 time series compiled by RDA.
DEFAULT = {
    "780": "timeseries_1977_2018",
    "788": "yearbook_2003",
    "790": "yearbook_2005",
    "795": "yearbook_2010",
    "800": "yearbook_2015",
    "803": "yearbook_2020",
    "842": "yearbook_2024",
    "848": "yearbook_2025",
}


def list_posts(session, pages=40):
    """Return [(nttSn, title)] for posts whose title mentions 소득자료."""
    posts = []
    for page in range(1, pages + 1):
        r = session.get(LIST, params={"menuId": "PS03213", "pageIndex": page}, timeout=30)
        rows = BeautifulSoup(r.text, "lxml").select("table tbody tr")
        if not rows:
            break
        for tr in rows:
            a = tr.find("a")
            m = re.search(r"fncDtl\('(\d+)'\)", (a.get("onclick") or "") if a else "")
            text = tr.get_text(" ", strip=True)
            if m and "소득자료" in text.replace(" ", ""):
                posts.append((m.group(1), text))
    return posts


def attachments(session, ntt):
    r = session.get(DETAIL, params={"menuId": "PS03213", "nttSn": ntt}, timeout=30)
    soup = BeautifulSoup(r.text, "lxml")
    out = []
    for a in soup.find_all("a", href=True):
        if "bsFileDownload.do" in a["href"]:
            out.append(BASE + a["href"])
    return out


def filename(resp, fallback):
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*?=(?:UTF-8'')?\"*([^\";]+)", cd)
    if not m:
        return fallback
    name = m.group(1)
    for enc in ("utf-8", "euc-kr"):
        try:
            return unquote(name.encode("latin-1", "surrogateescape").decode(enc))
        except (UnicodeDecodeError, UnicodeEncodeError):
            continue
    return unquote(name)


def main(ids):
    os.makedirs(OUT, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (research data collection; WP3)"
    for ntt in ids:
        label = DEFAULT.get(ntt, f"post_{ntt}")
        for i, url in enumerate(attachments(s, ntt)):
            r = s.get(url, timeout=300)
            r.raise_for_status()
            name = filename(r, f"{label}_{i}.bin")
            ext = {b"%PDF": ".pdf", b"PK\x03\x04": ".zip"}.get(r.content[:4], os.path.splitext(name)[1])
            path = os.path.join(OUT, f"{label}_{i}{ext}")
            with open(path, "wb") as fh:
                fh.write(r.content)
            print(f"{ntt}\t{label}\t{len(r.content)}\t{os.path.basename(path)}\t{name}")
            time.sleep(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        for ntt, title in list_posts(requests.Session()):
            print(ntt, title)
    else:
        main(sys.argv[1:] or list(DEFAULT))
