#!/usr/bin/env python3
"""Downloads the live glitchn.net into _site/, file by file, and checks each one.

glitchn.net publishes offline-files.txt: one line per public file, "sha256  path".
Every file is downloaded and its fingerprint checked against that list, so the offline
copy is exactly what the site serves. Prints the list's own fingerprint on the last line
(the build uses it to skip work when nothing changed).

Usage:  python3 build/fetch-site.py [--fingerprint-only]
"""
import concurrent.futures
import os
import hashlib
import io
import shutil
import sys
import tarfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

SITE_URL = os.environ.get("GLITCHN_SITE_URL", "https://www.glitchn.net/")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
HEADERS = {"User-Agent": "glitchn-offline-builder (+https://github.com/seth-thorn/glitchn-offline)"}


def get(url, tries=4):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
                return r.read()
        except Exception as e:  # network hiccup: wait and try again
            if attempt == tries - 1:
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(2 * (attempt + 1))


def main():
    manifest = get(SITE_URL + "offline-files.txt")
    fingerprint = hashlib.sha256(manifest).hexdigest()
    if "--fingerprint-only" in sys.argv:
        print(fingerprint)
        return
    entries = []
    for line in manifest.decode().splitlines():
        if line.strip():
            digest, path = line.split(None, 1)
            entries.append((digest, path.strip()))
    if OUT.exists():
        shutil.rmtree(OUT)

    # Pages, scripts and lesson data come in one archive, exactly as built: Cloudflare can rewrite
    # pages on the way out (it hides email addresses, for example), but not an archive.
    OUT.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(get(SITE_URL + "offline-text.tar.gz")), mode="r:gz") as tar:
        tar.extractall(OUT, filter="data")

    def fetch(entry):
        digest, path = entry
        dest = OUT / path
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == digest:
            return dest.stat().st_size
        data = get(SITE_URL + urllib.parse.quote(path))
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f"{path}: fingerprint does not match (the site may be mid-deploy; try again)")
        dest = OUT / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return len(data)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        total = sum(pool.map(fetch, entries))
    print(f"fetch-site: {len(entries)} files, {total / 1e6:.0f} MB")
    print(fingerprint)


if __name__ == "__main__":
    main()
