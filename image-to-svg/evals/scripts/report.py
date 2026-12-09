#!/usr/bin/env python3
"""Generate evals/report.html from a completed run.

    python3 evals/scripts/report.py            # after run.py
    python3 evals/scripts/report.py --open     # then open it

The report is self-contained in structure but references the fixture and SVG
files by relative path, so it works when served from this folder or opened
locally.
"""
import argparse
import datetime
import json
import os
import subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # evals/
BASELINE = os.path.join(HERE, "baseline.json")
OUT = os.path.join(HERE, "output")
SAMPLES = os.path.join(HERE, "samples")
DEST = os.path.join(OUT, "report.html")

NOTES = {
    "logo-flat": "Flat black type on white. The easy case.",
    "diagram": "Technical line drawing with small labels.",
    "poster": "Flat-colour poster from a JPEG, with paper texture.",
    "emblem": "Detailed flat-colour crest with small shapes.",
    "photo": "Photograph. Expected to be refused.",
}


def find_sample(name):
    """Return the fixture's filename, or None."""
    for ext in (".png", ".jpg", ".jpeg"):
        f = name + ext
        if os.path.exists(os.path.join(SAMPLES, f)):
            return f
    return None


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


from PIL import Image  # noqa: E402


def panel_img(svg_path, label, name, tag, src_name):
    """Embed the SVG itself. No raster substitute: what you see is the file."""
    size = os.path.getsize(svg_path)
    return (f"<figure><img src='{src_name}' alt='{label}' loading=lazy>"
            f"<figcaption>{label} · {human(size)}</figcaption></figure>")


def row(name, d):
    fname = find_sample(name)
    src = "../samples/" + fname if fname else None
    fs_src = os.path.join(SAMPLES, fname) if fname else None
    w, h = Image.open(fs_src).size if fs_src else (0, 0)
    src_bytes = os.path.getsize(fs_src) if fs_src else 0

    comp = os.path.join(OUT, name + ".svg")
    raw = os.path.join(OUT, name + ".uncompressed.svg")

    if d.get("action") == "refused" or not os.path.exists(comp):
        left = f"<img src='{src}' alt='{name} original'>" if src else ""
        soft = d.get("soft_gradient")
        detail = f" at {soft:.0f}% soft gradient" if soft is not None else ""
        right = ("<div class='refused'><strong>No SVG.</strong> Classified as a "
                 f"photograph{detail}. Tracing it would posterise the image.</div>")
        return (f"<section><h2>{name}</h2><p class=note>{NOTES.get(name,'')}</p>"
                f"<div class=pair><figure>{left}<figcaption>original</figcaption></figure>"
                f"<figure>{right}<figcaption>output</figcaption></figure></div>"
                f"<dl><div><dt>verdict</dt><dd>refused (expected)</dd></div>"
                f"<div><dt>input</dt><dd>{w}×{h}, {human(src_bytes)}</dd></div></dl></section>")

    ssim = d.get("ssim_1x", 0)
    cls = "good" if ssim >= 0.95 else ("ok" if ssim >= 0.88 else "weak")
    raw_ssim = d.get("raw_ssim_1x")
    cost = f"{raw_ssim - ssim:+.4f}" if raw_ssim is not None else "—"
    svgo = (f"{human(d['raw_bytes'])} → {human(os.path.getsize(comp))} "
            f"({d.get('svgo_saving', 0):.0f}% saved, {d.get('compress_seconds', 0):.0f}s)")

    panels = f"""<div class=triple>
      <figure><img src='{src}' alt='{name} original' loading=lazy>
        <figcaption>original · {human(src_bytes)}</figcaption></figure>
      {panel_img(raw, "traced", name, "uncompressed", name + ".uncompressed.svg") if os.path.exists(raw) else ''}
      {panel_img(comp, "compressed", name, "compressed", name + ".svg")}
    </div>"""

    stats = f"""<dl>
      <div><dt>SSIM 1× · traced</dt><dd>{raw_ssim if raw_ssim is not None else '—'}</dd></div>
      <div><dt>SSIM 1× · compressed</dt><dd class='{cls}'>{ssim:.4f}</dd></div>
      <div><dt>cost of compression</dt><dd>{cost}</dd></div>
      <div><dt>ΔE00 median</dt><dd>{d.get('de00_median', 0):.2f}</dd></div>
      <div><dt>paths</dt><dd>{d.get('raw_paths') or '—'} → {d.get('paths', 0):,}</dd></div>
      <div><dt>size</dt><dd>{human(src_bytes)} → {human(d.get('raw_bytes', 0))} → {human(os.path.getsize(comp))}</dd></div>
      <div><dt>svgo</dt><dd>{svgo}</dd></div>
      <div><dt>time</dt><dd>{d.get('seconds', 0):.0f}s</dd></div>
    </dl>"""
    return f"<section><h2>{name}</h2><p class=note>{NOTES.get(name,'')}</p>{panels}{stats}</section>"


CSS = """
:root{color-scheme:light}
*{box-sizing:border-box}
body{font:15px/1.5 -apple-system,system-ui,sans-serif;margin:0;padding:24px;color:#16181d;background:#fafafa}
main{max-width:1100px;margin:0 auto}
h1{font-size:26px;margin:0 0 2px}
.sub{color:#6b7280;margin:0 0 24px;font-size:14px}
section{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px;margin:0 0 18px}
h2{font-size:17px;margin:0 0 2px;text-transform:none}
.note{color:#6b7280;margin:0 0 14px;font-size:13px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:0 0 14px}
.triple{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:0 0 14px}
figure{margin:0;min-width:0}
figure img{width:100%;height:auto;border:1px solid #e5e7eb;border-radius:8px;background:#fff;display:block}
figcaption{font-size:12px;color:#6b7280;margin-top:6px}
.refused{border:1px dashed #d8b4fe;background:#faf5ff;color:#5b21b6;border-radius:8px;padding:16px;font-size:14px;height:100%}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin:0}
dl div{background:#f9fafb;border-radius:8px;padding:8px 10px}
dt{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#6b7280}
dd{margin:2px 0 0;font-variant-numeric:tabular-nums;font-weight:600}
dd.good{color:#047857}
.warn{background:#fef3c7;border:1px solid #fcd34d;color:#92400e;border-radius:8px;padding:8px 10px;font-size:13px;margin:0 0 12px}dd.ok{color:#b45309}dd.weak{color:#b91c1c}
table{width:100%;border-collapse:collapse;font-size:14px;margin:0 0 24px;background:#fff;border:1px solid #e5e7eb;border-radius:12px;overflow:hidden}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid #f1f3f5}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#6b7280}
tr:last-child td{border-bottom:0}
td.num{font-variant-numeric:tabular-nums}
@media(max-width:820px){.triple{grid-template-columns:1fr}}
@media(max-width:640px){.pair{grid-template-columns:1fr}}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(BASELINE):
        raise SystemExit("no baseline.json; run `python3 evals/scripts/run.py --update` first")
    raw = json.load(open(BASELINE))
    meta = raw.pop("_meta", {})
    data = raw

    passed = sum(1 for d in data.values() if d.get("ok") or d.get("action") == "refused")
    try:
        when = datetime.datetime.fromisoformat(meta.get("generated_at", "")).strftime("%d %b %Y, %H:%M")
    except (ValueError, TypeError):
        when = "date unknown"
    rows = "".join(row(n, d) for n, d in data.items())

    def summary_row(n, d):
        svg = os.path.join(OUT, n + ".svg")
        refused = d.get("action") == "refused"
        size = human(os.path.getsize(svg)) if os.path.exists(svg) else "—"
        if refused:
            status = "refused (expected)"
            ssim_s, paths_s = "—", "—"
        else:
            status = ("pass" if d.get("ok") else
                      ("known limitation" if d.get("known_issue") else "below gate"))
            ssim_s = f"{d.get('ssim_1x', 0):.4f}"
            paths_s = f"{d.get('paths', 0):,}"
        mark = ""
        return (f"<tr><td>{n}</td><td class=num>{ssim_s}</td>"
                f"<td class=num>{paths_s}</td><td class=num>{size}{mark}</td>"
                f"<td>{status}</td></tr>")

    summary = "".join(summary_row(n, d) for n, d in data.items())

    html = f"""<!doctype html><meta charset=utf-8>
<meta name=viewport content='width=device-width,initial-scale=1'>
<title>image-to-svg — eval report</title><style>{CSS}</style>
<main>
<h1>image-to-svg — eval report</h1>
<p class=sub>{len(data)} fixtures · {passed} passing · {when}<br>
{meta.get("vtracer", "")} · {meta.get("svgo", "")}</p>
<table><thead><tr><th>fixture</th><th>SSIM 1×</th><th>paths</th><th>svg size</th><th>status</th></tr></thead>
<tbody>{summary}</tbody></table>
{rows}
</main>"""
    open(DEST, "w").write(html)
    print(f"wrote {DEST}  ({len(html)//1024} KB)")
    if args.open:
        subprocess.run(["open", DEST])


if __name__ == "__main__":
    main()
