#!/usr/bin/env python3
"""Builds glitchn.zim: the whole glitchn.net site in one file for Kiwix, so it works with no internet.

Usage (from this repository's root):
    python3 build/fetch-site.py      # downloads the live glitchn.net into _site/
    python3 build/build-zim.py       # makes _offline/ and glitchn.zim from it

Needs:  pip install libzim

What changes for the offline copy (the online site is untouched):
  - Google Fonts are replaced by the copies in build/fonts/.
  - Things that only work online are left out: the Glitch'n radio (SoundCloud),
    the Vimeo video on the About page, and the offline page with its links (class only-online).
Open the result with the free Kiwix app (kiwix.org), or test it on a computer with
    kiwix-serve --port 8080 glitchn.zim    then open http://localhost:8080
"""
import datetime
import mimetypes
import os
import re
import shutil
import sys
from pathlib import Path

from libzim.writer import Creator, FileProvider, Hint, Item, StringProvider

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
OUT = ROOT / "_offline"
ZIM = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "glitchn.zim")
FONTS = ROOT / "build" / "fonts"

LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,"
         "U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
LATIN_EXT = ("U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,"
             "U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF")

# family, file stem, weight, style, extra descriptors
FACES = [("Manrope", f"manrope-{{s}}-{w}-normal", str(w), "normal", "") for w in (400, 500, 600, 700)]
FACES += [("Archivo", "archivo-{s}-wdth-normal", "100 900", "normal", "font-stretch: 62% 125%;")]
FACES += [("Atkinson Hyperlegible", f"atkinson-hyperlegible-{{s}}-{w}-normal", str(w), "normal", "") for w in (400, 700)]
FACES += [("IBM Plex Mono", f"ibm-plex-mono-{{s}}-{w}-normal", str(w), "normal", "") for w in (500, 600)]
FACES += [("Arimo", f"arimo-{{s}}-700-{st}", "700", st, "") for st in ("normal", "italic")]


def fonts_css():
    out = []
    for fam, stem, weight, style, extra in FACES:
        for subset, rng in (("latin", LATIN), ("latin-ext", LATIN_EXT)):
            name = stem.format(s=subset) + ".woff2"
            assert (FONTS / name).exists(), name
            out.append(f"@font-face {{ font-family: '{fam}'; font-style: {style}; font-weight: {weight}; {extra}"
                       f" font-display: swap; src: url(fonts/{name}) format('woff2'); unicode-range: {rng}; }}")
    return "\n".join(out) + "\n"


GOOGLE_FONTS = re.compile(r'\s*<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>')
GOOGLE_CSS = re.compile(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/css2[^"]*">')
RADIO = re.compile(r'\s*<script src="(\.\./)*radio/radio\.js[^"]*"[^>]*></script>')
ONLY_ONLINE = re.compile(r'\s*<p class="[^"]*\bonly-online\b[^"]*">.*?</p>', re.S)  # links to the offline page
VIMEO = re.compile(r'<div class="vid"><iframe src="https://player\.vimeo\.com/[^<]*</iframe></div>')


def offline_copy():
    if not SITE.exists():
        sys.exit("No _site/ folder. Run: python3 build/fetch-site.py")
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SITE, OUT)
    (OUT / "_redirects").unlink(missing_ok=True)
    (OUT / "offline-files.txt").unlink(missing_ok=True)
    shutil.rmtree(OUT / "radio", ignore_errors=True)
    shutil.rmtree(OUT / "offline", ignore_errors=True)  # the download page is for the online site only
    (OUT / "fonts").mkdir()
    for f in FONTS.glob("*.woff2"):
        shutil.copy(f, OUT / "fonts" / f.name)
    (OUT / "fonts.css").write_text(fonts_css())
    for page in OUT.rglob("*.html"):
        html = page.read_text()
        depth = len(page.relative_to(OUT).parts) - 1
        up = "../" * depth
        html = GOOGLE_FONTS.sub("", html)
        html = GOOGLE_CSS.sub(f'<link rel="stylesheet" href="{up}fonts.css">', html, count=1)
        html = GOOGLE_CSS.sub("", html)
        html = RADIO.sub("", html)
        html = ONLY_ONLINE.sub("", html)
        if VIMEO.search(html):
            html = VIMEO.sub("", html)
            html = html.replace("</head>", "<style>.support { grid-template-columns: minmax(0, 420px); }</style>\n</head>", 1)
        page.write_text(html)
    # The lesson player loads the radio itself; leave that out too.
    player = OUT / "player" / "player.js"
    js = player.read_text()
    js2 = re.sub(r"\s*\{ const r = document\.createElement\('script'\); r\.src = new URL\('\.\./radio/radio\.js[^\n]*\}", "", js)
    assert js2 != js, "radio loader not found in player.js"
    player.write_text(js2)


def title_of(path):
    if path.suffix != ".html":
        return ""
    m = re.search(r"<title>(.*?)</title>", path.read_text(), re.S)
    return m.group(1).strip() if m else ""


class Entry(Item):
    def __init__(self, path, full):
        super().__init__()
        self.path, self.full = path, full

    def get_path(self):
        return self.path

    def get_title(self):
        return title_of(self.full)

    def get_mimetype(self):
        ext = self.full.suffix.lower()
        known = {".js": "application/javascript", ".json": "application/json", ".woff2": "font/woff2",
                 ".svg": "image/svg+xml", ".mp4": "video/mp4", ".webp": "image/webp", ".css": "text/css"}
        return known.get(ext) or mimetypes.guess_type(self.full.name)[0] or "application/octet-stream"

    def get_contentprovider(self):
        return FileProvider(str(self.full))

    def get_hints(self):
        front = self.full.suffix == ".html"
        return {Hint.FRONT_ARTICLE: front, Hint.COMPRESS: self.full.suffix not in (".mp4", ".jpg", ".png", ".woff2")}


def illustration():
    """48x48 PNG for the Kiwix library, drawn from the logo."""
    icon = ROOT / "build" / "icon-48.png"
    return icon.read_bytes()


def build():
    offline_copy()
    if ZIM.exists():
        ZIM.unlink()
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != ".DS_Store")
    with Creator(str(ZIM)).config_indexing(True, "eng") as zim:
        zim.set_mainpath("index.html")
        zim.add_illustration(illustration(), 48)
        today = datetime.date.today().isoformat()
        for key, value in {
            "Name": "glitchn_mul_all", "Title": "Glitch'n", "Language": "eng,spa",
            "Description": "Free circuit-building lessons: build sound circuits from logic chips, offline.",
            "LongDescription": "Glitch'n teaches electronics through sound. Every lesson, video, photo and chip map from glitchn.net, in English and Spanish, to use with no internet.",
            "Creator": "Glitch'n, Arizona State University", "Publisher": "Glitch'n", "Date": today,
            "Tags": "electronics;music;education;_videos:yes;_pictures:yes", "Source": "https://www.glitchn.net/",
        }.items():
            zim.add_metadata(key, value)
        for f in files:
            zim.add_item(Entry(str(f.relative_to(OUT)), f))
    size = ZIM.stat().st_size / 1e6
    print(f"build-zim: {ZIM.name} ready ({len(files)} files, {size:.0f} MB)")


if __name__ == "__main__":
    build()
