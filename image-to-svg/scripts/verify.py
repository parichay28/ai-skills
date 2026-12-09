#!/usr/bin/env python3
"""Verify a traced SVG against its source raster.

    python3 verify.py out.svg source.png [--width N]

Reports SSIM at 1x / 0.5x / 0.25x, CIEDE2000 percentiles, element census,
and the alignment shift it used. Requires: numpy, scipy, pillow, chrome.
"""
import argparse, json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

try:
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter
except ImportError as e:
    sys.exit(f"missing dependency: {e.name}. pip install numpy scipy pillow")

CANDIDATES = [
    os.environ.get("CHROME"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
    shutil.which("chrome"),
]
CHROME = next((c for c in CANDIDATES if c and os.path.exists(c)), None)


def set_size(svg_text, w, h):
    """Set width/height to exact pixels, whatever their order or quoting."""
    def pat(attr):
        return re.compile(r"""\b%s\s*=\s*(["'])[^"']*\1""" % attr)

    has_w, has_h = pat("width").search(svg_text), pat("height").search(svg_text)
    if has_w and has_h:
        out = pat("width").sub('width="%d"' % w, svg_text, count=1)
        out = pat("height").sub('height="%d"' % h, out, count=1)
        return out, True
    if not has_w and not has_h:
        return re.sub(r"<svg", '<svg width="%d" height="%d"' % (w, h), svg_text, count=1), True
    return svg_text, False


def render(svg, out_png, w, h, tmp_svg):
    """Rewrite the root size to exact pixels, then rasterise."""
    if not CHROME:
        sys.exit("no Chrome binary found; set $CHROME to the executable")
    s = open(svg).read()
    if "viewBox" not in s:
        sys.exit("SVG has no viewBox. Without one, scaling clips the artwork and "
                 "every score will be wrong. Add viewBox=\"0 0 W H\" first.")
    s, changed = set_size(s, w, h)
    if not changed:
        sys.exit("could not rewrite the SVG root size (width/height attributes "
                 "not found in a recognisable form); refusing to measure a render "
                 "at the wrong size")
    open(tmp_svg, "w").write(s)
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", f"--window-size={w},{h}",
                    f"--screenshot={out_png}", "file://" + os.path.abspath(tmp_svg)],
                   check=True, capture_output=True)
    return np.array(Image.open(out_png).convert("RGB")).astype(np.float64)


def ssim(a, b, sigma=1.5, K1=0.01, K2=0.03, L=255.0):
    from scipy.ndimage import gaussian_filter
    C1, C2 = (K1 * L) ** 2, (K2 * L) ** 2
    out = []
    for c in range(3):
        x, y = a[..., c], b[..., c]
        mx, my = gaussian_filter(x, sigma), gaussian_filter(y, sigma)
        sxx = gaussian_filter(x * x, sigma) - mx * mx
        syy = gaussian_filter(y * y, sigma) - my * my
        sxy = gaussian_filter(x * y, sigma) - mx * my
        out.append((((2 * mx * my + C1) * (2 * sxy + C2))
                    / ((mx * mx + my * my + C1) * (sxx + syy + C2))).mean())
    return float(np.mean(out))


def lab(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T
    t = xyz / np.array([0.95047, 1.0, 1.08883])
    d = 6 / 29
    f = np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def de00(l1, l2):
    L1, a1, b1 = l1[..., 0], l1[..., 1], l1[..., 2]
    L2, a2, b2 = l2[..., 0], l2[..., 1], l2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1 = np.degrees(np.arctan2(b1, a1p)) % 360
    h2 = np.degrees(np.arctan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lb, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hsum = h1 + h2
    hb = np.where(np.abs(h1 - h2) > 180, (hsum + 360) / 2, hsum / 2)
    hb = np.where((np.abs(h1 - h2) > 180) & (hsum >= 360), (hsum - 360) / 2, hb)
    hb = np.where(C1p * C2p == 0, hsum, hb)
    T = (1 - 0.17 * np.cos(np.radians(hb - 30)) + 0.24 * np.cos(np.radians(2 * hb))
         + 0.32 * np.cos(np.radians(3 * hb + 6)) - 0.20 * np.cos(np.radians(4 * hb - 63)))
    dTh = 30 * np.exp(-(((hb - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25.0 ** 7))
    Sl = 1 + (0.015 * (Lb - 50) ** 2) / np.sqrt(20 + (Lb - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dTh)) * Rc
    return np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2
                   + Rt * (dC / Sc) * (dH / Sh))


# Deterministic structural rules. These do not depend on rendering or on any
# threshold: either the file is made of vector geometry or it is not.
ALLOWED = {"svg", "g", "path", "defs", "clipPath", "linearGradient",
           "radialGradient", "stop", "title", "desc", "mask", "use",
           # vector primitives: legitimate geometry, not a raster escape hatch
           "rect", "circle", "ellipse", "line", "polyline", "polygon"}
FORBIDDEN = {"image", "foreignObject", "script", "use", "style", "text",
             "tspan", "pattern", "filter"}
PATH_GRAMMAR = re.compile(r"^[MmLlHhVvCcSsQqTtAaZz0-9eE.,+\-\s]*$")
EXTERNAL = re.compile(r"""(?:href|src)\s*=\s*["'](?!#)[^"']*["']""")


def vector_check(path):
    """Structural proof that the file is vector geometry, not a wrapped bitmap."""
    raw = open(path, encoding="utf-8").read()
    problems = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        return {"ok": False, "problems": [f"not well-formed XML: {e}"]}

    elements, invalid_paths = {}, 0
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        elements[tag] = elements.get(tag, 0) + 1
        if tag == "path":
            d = el.get("d", "")
            if not d or not PATH_GRAMMAR.match(d):
                invalid_paths += 1

    unknown = sorted(set(elements) - ALLOWED)
    forbidden = sorted(set(elements) & FORBIDDEN)
    if forbidden:
        problems.append("forbidden elements: " + ", ".join(forbidden))
    if unknown:
        problems.append("unexpected elements: " + ", ".join(unknown))
    if invalid_paths:
        problems.append(f"{invalid_paths} path(s) with non-numeric geometry")
    for token in ("base64", "data:", "xlink:href", "url(http"):
        if token in raw:
            problems.append(f"contains {token!r}")
    if EXTERNAL.search(raw):
        problems.append("external reference")
    # "is it vector" and "is it a trace" are different claims: primitives are
    # still vector, so a missing <path> is reported, not counted as a defect.
    return {"ok": not problems, "problems": problems, "elements": elements,
            "invalid_paths": invalid_paths,
            "has_paths": elements.get("path", 0) > 0}


def best_shift(a, b, r=40):
    best = None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            m = ((np.roll(np.roll(a, dy, 0), dx, 1) - b) ** 2).mean()
            if best is None or m < best[0]:
                best = (m, dx, dy)
    return best[1], best[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svg"); ap.add_argument("source")
    ap.add_argument("--width", type=int, default=None,
                    help="render width in px (default: the source's own width)")
    args = ap.parse_args()

    src = Image.open(args.source)
    if src.mode in ("RGBA", "LA") or (src.mode == "P" and "transparency" in src.info):
        print("warning: source has an alpha channel. The comparison flattens it to "
              "RGB, so a black or white backdrop baked into the SVG will not be "
              "detected here. Check the SVG visually.", file=sys.stderr)
    W, H = src.size
    target = args.width or W
    scale = target / W
    w, h = target, int(round(H * scale))
    tmp = "/tmp/_verify.svg"
    got = render(args.svg, "/tmp/_verify.png", w, h, tmp)
    ref = np.array(Image.open(args.source).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float64)

    dx, dy = best_shift(got, ref)
    if abs(dx) >= 40 or abs(dy) >= 40:
        print("warning: alignment hit the search boundary (40 px). The offset is "
              "larger than the search range; the score is unreliable.",
              file=sys.stderr)
    got = np.roll(np.roll(got, dy, 0), dx, 1)

    d = de00(lab(got), lab(ref))
    res = {
        "size": f"{w}x{h}",
        "shift": [dx, dy],
        "ssim_1x": round(ssim(got, ref), 4),
        "de00_median": round(float(np.median(d)), 2),
        "de00_p99": round(float(np.percentile(d, 99)), 1),
        "pct_de_under_3": round(float((d < 3).mean() * 100), 1),
    }
    def down(img, f):
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        return np.array(im.resize((w // f, h // f), Image.LANCZOS)).astype(np.float64)
    res["ssim_half"] = round(ssim(down(got, 2), down(ref, 2)), 4)
    res["ssim_quarter"] = round(ssim(down(got, 4), down(ref, 4)), 4)

    s = open(args.svg).read()
    res["census"] = {t: len(re.findall(rf"<{t}[\s>/]", s))
                     for t in ("path", "g", "image", "text", "style", "defs")}
    for bad in ("base64", "data:", "xlink:href"):
        res["census"][bad] = s.count(bad)

    print(json.dumps(res, indent=1))
    res["vector"] = vector_check(args.svg)

    c = res["census"]
    ok = (res["vector"]["ok"] and res["vector"]["has_paths"]
          and res["ssim_1x"] >= 0.955 and res["ssim_quarter"] >= 0.98
          and res["de00_median"] < 2
          and c["image"] == 0 and c["base64"] == 0 and c["data:"] == 0
          and c["text"] == 0 and c["style"] == 0 and c["xlink:href"] == 0)
    if not ok:
        reasons = []
        if res["ssim_1x"] < 0.955:
            reasons.append("SSIM@1x below 0.955 (check the viewBox and the shift)")
        if res["ssim_quarter"] < 0.98:
            reasons.append("SSIM@1/4 below 0.98")
        if res["de00_median"] >= 2:
            reasons.append("colour difference above 2")
        if not res["vector"]["ok"]:
            reasons.extend(res["vector"]["problems"])
        if not res["vector"]["has_paths"]:
            reasons.append("no <path> elements; this is not a trace")
        print("VERDICT: fail — " + "; ".join(reasons), file=sys.stderr)
    else:
        print("VERDICT: pass", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
