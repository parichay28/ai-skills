#!/usr/bin/env python3
"""Download the eval fixtures from Wikimedia Commons and record provenance.

    python3 evals/scripts/fetch_samples.py

Each file is fetched through the Commons API at a bounded width, so the corpus is
reproducible and the licence travels with it in SOURCES.md.
"""
import json
import os
import urllib.parse
import urllib.request

EVALS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(EVALS, "samples")
os.makedirs(OUT, exist_ok=True)
UA = "image-to-svg-eval/1.0 (local test fixtures; contact: local)"

# name -> Commons file title, and what the fixture is meant to exercise
CASES = {
    "logo-flat": ("File:The Free Press Logo - black.jpg",
                  "Flat black logo on white. Should trace near-exactly."),
    "diagram": ("File:Landsat 6 Diagram (technical line drawing).png",
                "Technical line drawing with labels. Thin strokes, fine detail."),
    "emblem": ("File:Coat of arms of Nicolas Rosell.jpg",
               "Detailed flat-colour crest. Many small shapes, one ink plus three colours."),
    "poster": ("File:Emil Cardinaux - Poster Vulpera Tarasp, Suisse.jpg",
               "Flat-colour vintage poster saved as JPEG. Realistic commercial case."),
    "photo": ("File:Earle Nelson, portrait photograph, 1900.jpg",
              "Photo, negative control. The skill should refuse to promise fidelity."),
}


def api(title, width=1400):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata",
        "iiurlwidth": width,
    })
    req = urllib.request.Request(f"https://commons.wikimedia.org/w/api.php?{q}",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    page = next(iter(data["query"]["pages"].values()))
    if "imageinfo" not in page:
        raise SystemExit(f"no imageinfo for {title}")
    return page["imageinfo"][0]


def main():
    rows = []
    for name, (title, purpose) in CASES.items():
        ii = api(title)
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "unknown")
        artist = md.get("Artist", {}).get("value", "")
        url = (ii.get("thumburl") or ii["url"]).split("?")[0]
        original = ii["url"].split("?")[0]
        ext = os.path.splitext(urllib.parse.unquote(original))[1].lower() or ".jpg"
        path = os.path.join(OUT, f"{name}{ext}")

        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req) as r, open(path, "wb") as f:
            f.write(r.read())

        kb = os.path.getsize(path) // 1024
        print(f"{name:10} {ii['width']}x{ii['height']}  {kb:>5} KB  {lic}")
        rows.append((name, os.path.basename(path), title, lic, ii["descriptionurl"], purpose, artist))

    with open(os.path.join(EVALS, "SOURCES.md"), "w") as f:
        f.write("# Eval fixtures\n\nDownloaded from Wikimedia Commons. Licences as recorded\n")
        f.write("by the Commons API on fetch; attribution is preserved here.\n\n")
        f.write("| fixture | what it exercises | licence | source |\n|---|---|---|---|\n")
        for name, fname, title, lic, page, purpose, _ in rows:
            f.write(f"| `{fname}` | {purpose} | {lic} | [{title}]({page}) |\n")


if __name__ == "__main__":
    main()
