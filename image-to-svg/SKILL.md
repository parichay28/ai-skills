---
name: image-to-svg
description: Convert a JPEG or PNG into a vector SVG of paths and verify it against the source. Covers setup, tracing, compression and why a correct conversion can look broken. Use for raster-to-vector or large-format print.
---

# Raster to vector

Deliverable: a vector file of `<path>` elements, no embedded bitmap, font
reference or hand-drawn approximation, verified against the source. Text is
outlined; rebuild for editable text.

## Setup

Commands are macOS with Homebrew; on other platforms install the same tools and use the asset names below.

```bash
# 1. vtracer — release binary, not in Homebrew
mkdir -p ~/.local/bin
curl -L -o /tmp/vtracer.tar.gz \
  https://github.com/visioncortex/vtracer/releases/latest/download/vtracer-aarch64-apple-darwin.tar.gz
tar -xzf /tmp/vtracer.tar.gz -C ~/.local/bin vtracer
export PATH="$HOME/.local/bin:$PATH"   # add to your shell profile

# 2. svgo (v4 or newer)
npm i -g svgo

# 3. Python deps for scripts/verify.py; --user targets the running interpreter.
#    If PEP 668 blocks it, use a venv.
python3 -m pip install --user numpy scipy pillow

# 4. ImageMagick for denoising; librsvg for PDF output
brew install imagemagick librsvg
```

Pattern: `vtracer-<arch>-<os>[-musl].tar.gz`; Windows
`vtracer-x86_64-pc-windows-msvc.zip`; Intel macOS `x86_64-apple-darwin`.

Check:

```bash
vtracer --version && svgo --version && magick -version | head -1 && \
python3 -c "import numpy, scipy, PIL; print('deps ok')"
```

`verify.py` needs Chrome: `$CHROME`, else the macOS app path
`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`, else Chrome or
Chromium on `PATH`.

## Prepare the source

Run in the output directory with the asset as `source.png`; Pillow reads content,
not extension. Classify first: colour count misses scans, so measure gradient
softness too.

```bash
mkdir -p build
python3 - <<'PY'
import numpy as np
from PIL import Image
from scipy.ndimage import sobel

im = Image.open("source.png")
if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
    im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))   # the colour it will sit on
    im = Image.alpha_composite(bg, im)
im = im.convert("RGB")

counts = im.getcolors(maxcolors=1_000_000)
print("colours:", len(counts) if counts else ">1,000,000")

g = np.asarray(im.convert("L"), dtype=float)
mag = np.hypot(sobel(g, 0), sobel(g, 1))
print("soft gradient: %.0f%%" % (((mag > 12) & (mag < 90)).mean() * 100))
PY
```

| reading | meaning |
|---|---|
| soft gradient above ~60% | photograph. Tracing posterises it; report and stop |
| 30–60% | texture-heavy: scan, engraving, JPEG grain. Threshold a scan to two colours first; trace with `--simplify 1.5 --filter-speckle 6`; expect 0.90–0.97, not 0.99 |
| under 30%, few colours | flat art or line work |

Denoise into a new file, never over `source.png`: `verify.py` measures against it,
and a median filter invents colours. Denoise for JPEG blocking only.

```bash
cp source.png build/clean.png                    # default
# or, when JPEG artefacts are visible:
magick source.png -statistic median 3 build/clean.png
```

The tracer fits curves to region boundaries, more accurately on a large smooth
image. Supersample from the cleaned copy, capped at 20 megapixels: time grows with
the factor squared. 3× is the default; beyond it size grows faster than accuracy.
The 20 MP cap drops it to 2× or 1× for larger sources, and lower factors cost
accuracy. Detail below roughly one source pixel is unrecoverable at any factor.

```bash
python3 - <<'PY'
from PIL import Image
im = Image.open("build/clean.png").convert("RGB")
factor = 3
while (im.width * factor) * (im.height * factor) > 20_000_000 and factor > 1:
    factor -= 1
im.resize((im.width * factor, im.height * factor), Image.LANCZOS).save("build/up3x.png")
print("supersampled", factor, "x")
PY
```

## Trace

```bash
vtracer -i build/up3x.png -o build/trace.svg \
  --clustering color-cluster --mode spline \
  --filter-speckle 3 --color-precision 8 --gradient-step 3 \
  --simplify 0.45 --path-precision 1 --optimize 2
```

**Flat artwork needs looser colour settings**: at the defaults, every anti-aliased
edge becomes its own fill layer. Use 16/6 (gradient-step/color-precision) for flat
art under ~5,000 colours with soft gradient under 30%, 24/5 for one-ink; the
defaults suit local gradients and illustrations.
`REFERENCE.md` has the measured trade-off.

**Compression always runs**: above roughly 120,000 paths SVGO can take many
minutes or time out. Reduce the trace: 2× or 1×, higher `--simplify` and
`--filter-speckle`. Never ship uncompressed.

## Add the viewBox

vtracer writes `width` and `height` but no `viewBox`, so anything that scales the
image clips it; `verify.py` refuses to score a file without one.

```bash
python3 - <<'PY'
import re
from PIL import Image
W, H = Image.open("build/up3x.png").size
CW, CH = Image.open("build/clean.png").size
s = open("build/trace.svg").read()
s = re.sub(r'width="\d+"\s+height="\d+"',
           f'viewBox="0 0 {W} {H}" width="{CW}" height="{CH}"',
           s, count=1)
open("build/trace.svg", "w").write(s)
PY
```

The viewBox stays in supersampled units for sub-pixel precision; `width`/`height`
are the source's pixel size, replaced with inches at delivery.

## Compress and verify

```bash
cp build/trace.svg out.uncompressed.svg                          # fidelity ceiling
svgo -i build/trace.svg -o out.svg --precision 0 --multipass     # what ships

python3 /path/to/image-to-svg/scripts/verify.py out.svg source.png
python3 /path/to/image-to-svg/scripts/verify.py out.uncompressed.svg source.png
```

Run both. The gap is compression cost: under a point on the eval fixtures,
and large only when the trace was too detailed to compress cheaply. Keep
the uncompressed file to re-derive at original precision.

`verify.py` prints SSIM at full, half and quarter scale, CIEDE2000 percentiles, an
element census and the pixel offset it applied. Point it at `source.png`, never
`build/clean.png`.

Judge against the artwork class:

| artwork | SSIM @1× | SSIM @¼ |
|---|---|---|
| Flat logo or icon | ≥ 0.985 | ≥ 0.98 |
| Technical line art | ≥ 0.930 | ≥ 0.98 |
| Poster, textured scan or crest | ≥ 0.900 | ≥ 0.93 |

ΔE00 median < 2. Census: no `image`, `text`, `style`, base64/`data:`, `xlink:href`,
external references or elements outside `verify.py`'s allowlist. Its built-in pass
line (0.955/0.98) is a default, not the class gate; `evals/scripts/run.py` gates
SSIM @1× and path count on the traced fixtures, and exits non-zero when a case fails.

An exact match is not achievable — a raster edge is a half-pixel transition, a path
edge is hard — so reduced-scale figures say more.

## Failure modes

| symptom | cause |
|---|---|
| `verify.py` exits, no score | missing `viewBox`; add one |
| Score far below the class, image correct | wrong `viewBox` (source pixels instead of supersampled) |
| ~0.5 with doubled edges | a few pixels of offset; `verify.py` reports it |
| Black rectangle behind the artwork | alpha flattened during preparation |
| Flat areas slightly off-colour | gradient collapsed by `--color-precision` or `--gradient-step` |
| Solid rectangles over the artwork | background traced as geometry |
| Thin strokes missing | `--filter-speckle` too high |
| Corners visibly rounded | `--simplify` too high |
| Path count changed sharply after an edit | a different resampler was used |
| Preview looks fine | a thumbnail proves only that the file is not blank |

## Special cases

**Isolating one element.** Crop with a margin and flood-fill from its border for an
alpha mask: only border-connected background is removed; interior light areas stay
opaque. Composite onto the intended background and trace, then clip the group to
the crop box and translate it. A plain colour threshold fails with two backgrounds,
leaving solid blocks over the artwork; overlapping crops leak, so define clear
zones and clip every group.

**Editing text in a finished trace.** Find the same glyph elsewhere — same face,
weight and size — and scale it to the target width. Rebuild the background from a
plane fitted to surrounding pixels plus grain from an empty area; a flat fill shows
as a rectangle. Re-trace the whole image so all paths come from one run.
