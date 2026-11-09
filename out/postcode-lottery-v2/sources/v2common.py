"""
v2common.py - small shared helpers for the postcode-lottery-v2 fetch scripts.

Each fetch script in this folder:
  - prints the licence line found on the publisher's page (verbatim),
  - downloads raw files, unmodified, to data/raw/<source>/ and records each file's
    address and publish date in data/raw/<source>/_sources.json,
  - writes clean CSVs to data/processed/<source>/,
  - prints a coverage / reconciliation check.

Downloaded files are untrusted data. Run these scripts with `/usr/bin/python3 -I`
(isolated mode); every script sets sys.path itself, so nothing is ever imported from a
data folder or from the current directory.
"""

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

PROJECT = Path(__file__).resolve().parents[3]
RAW = PROJECT / "data" / "raw"
PROCESSED = PROJECT / "data" / "processed"

# A generic browser-like User-Agent (files.digital.nhs.uk refuses some bare clients).
HEADERS = {"User-Agent": "Mozilla/5.0 (research script)"}


def raw_dir(source):
    path = RAW / source
    path.mkdir(parents=True, exist_ok=True)
    return path


def processed_dir(source):
    path = PROCESSED / source
    path.mkdir(parents=True, exist_ok=True)
    return path


def get(url, timeout=300, tries=4):
    """requests.get with retries on connection errors, 429 and 5xx."""
    for attempt in range(1, tries + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=timeout)
            if (response.status_code < 500 and response.status_code != 429) or attempt == tries:
                response.raise_for_status()
                return response
            wait = response.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 120) if wait.isdigit() else 10 * attempt)
        except requests.exceptions.ConnectionError:
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def soup(url):
    return BeautifulSoup(get(url, timeout=60).text, "html.parser")


def page_text(url):
    return re.sub(r"\s+", " ", soup(url).get_text(" ")).strip()


def links(url):
    """(text, absolute url) for every link on a page."""
    return [(a.get_text(" ", strip=True), requests.compat.urljoin(url, a["href"]))
            for a in soup(url).find_all("a", href=True)]


def licence_lines(url, pattern=r"Open Government Licen[cs]e", text=None, limit=4, exact=False):
    """Print, verbatim, every sentence on `url` that mentions the licence (or, with
    exact=True, just the text matching `pattern`). Returns them."""
    text = text if text is not None else page_text(url)
    found = []
    for m in re.finditer(pattern, text, re.I):
        if exact:
            if m.group(0).strip() not in found:
                found.append(m.group(0).strip())
            continue
        start = max(text.rfind(". ", 0, m.start()) + 2, m.start() - 300, 0)
        end = text.find(". ", m.end())
        end = len(text) if end == -1 else min(end + 1, m.end() + 300)
        sentence = text[start:end].strip()
        if sentence not in found:
            found.append(sentence)
    print(f"\nLICENCE: {url}")
    for line in found[:limit]:
        print(f'  "{line}"')
    if not found:
        print("  (no licence statement found on this page)")
    return found


def download(url, source, name, published, note=None, refresh=False):
    """Save `url` unmodified as data/raw/<source>/<name> (unless it is already there from
    the same address) and record {url, published, fetched} in _sources.json."""
    folder = raw_dir(source)
    path = folder / name
    manifest_path = folder / "_sources.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    entry = manifest.get(name, {})
    if refresh or not path.exists() or path.stat().st_size == 0 or entry.get("url") != url:
        print(f"  downloading {name}")
        path.write_bytes(get(url).content)
        entry = {"url": url, "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    else:
        print(f"  already have {name}")
    entry["published"] = published
    if note:
        entry["note"] = note
    manifest[name] = entry
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return path


def heading(title):
    print("\n" + "=" * 72 + f"\n{title}\n" + "=" * 72)
