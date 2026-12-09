---
name: image-to-svg
description: Convert a JPEG or PNG into a vector SVG composed of paths, then verify it against the source. Covers setup, trace settings, supersampling, compression, and the measurement errors that make a correct conversion look broken. Use when converting a raster asset to vector, preparing artwork for large-format print, or checking whether an existing "SVG" is genuinely vector.
---

# Raster to vector

The deliverable is a vector file made of `<path>` elements. No embedded bitmap, no
font references, no hand-drawn approximation. Verify it against the source before
handing it over.

## Choose the approach

| requirement | approach |
|---|---|
| Matches the source, scales to any size, will be compared against it | Trace |
| Text and shapes must stay editable | Rebuild, or trace and hand off to a designer |
| Photograph, or gradients across large areas | Tracing flattens them; report this before starting |

A trace is not editable like a design file. A rebuild will not match the source.
Neither approach satisfies both requirements.

## Setup

First run on a new machine needs four things: the tracer, the compressor, the
Python dependencies, and a Chrome binary for measurement. The commands below are
macOS with Homebrew; the table after them covers other platforms.

```bash
# 1. vtracer — release binary, not in Homebrew
mkdir -p ~/.local/bin
curl -L -o /tmp/vtracer.tar.gz \
  https://github.com/visioncortex/vtracer/releases/latest/download/vtracer-aarch64-apple-darwin.tar.gz
tar -xzf /tmp/vtracer.tar.gz -C ~/.local/bin vtracer
export PATH="$HOME/.local/bin:$PATH"   # add to your shell profile

# 2. svgo — the compressor (v4 or newer; v3 enables plugins this skill assumes are off)
npm i -g svgo

# 3. Python dependencies for scripts/verify.py
#    --user targets the interpreter that runs the script; plain `pip` may hit
#    PEP 668 (externally-managed-environment) or a different Python
python3 -m pip install --user numpy scipy pillow

# 4. ImageMagick is used for denoising; librsvg/ghostscript for PDF and EPS output
brew install imagemagick librsvg ghostscript
```

The asset name follows `vtracer-<arch>-<os>[-musl].tar.gz`; Windows is
`vtracer-x86_64-pc-windows-msvc.zip`. On Intel macOS use `x86_64-apple-darwin`.

Confirm the toolchain:

```bash
vtracer --version && svgo --version && magick -version | head -1 && \
python3 -c "import numpy, scipy, PIL; print('deps ok')"
```

`verify.py` also needs Chrome. It uses `$CHROME` if set, then
`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`, then any Chrome on
`PATH`; the first two are macOS locations.

## Prepare the source

Run from the directory that will hold the output, with the asset saved there as
`source.png`. Any format works: Pillow reads the content, not the extension.

Classify the artwork before touching it. Colour count alone misses scans, so
measure gradient softness too: flat art is either flat or a hard edge, while a
photograph is mostly gentle transition.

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
| 30–60% | texture-heavy: scan, engraving, or JPEG paper grain. Expect 0.90–0.95, not 0.99 |
| under 30%, few colours | flat art or line work, the case this skill is built for |

Denoise into a new file, never over `source.png`. `verify.py` measures against
that file, and a median filter also invents colours, so overwriting it would
compare the trace to a copy of itself. Use denoising for JPEG blocking only.

```bash
cp source.png build/clean.png                    # default
# or, when JPEG artefacts are visible:
magick source.png -statistic median 3 build/clean.png
```

Then supersample from the cleaned copy. Cap the result at roughly 20 megapixels:
tracing time grows with the square of the factor, and beyond that budget you are
spending minutes for detail the tracer discards anyway.

```bash
python3 - <<'PY'
from PIL import Image
im = Image.open("build/clean.png").convert("RGB")
factor = 3
while (im.width * factor) * (im.height * factor) > 12_000_000 and factor > 1:
    factor -= 1
im.resize((im.width * factor, im.height * factor), Image.LANCZOS).save("build/up3x.png")
print("supersampled", factor, "x")
PY
```

A 1300 × 1650 engraving sits under the cap at 3× and takes around seven minutes.
Dropping to 2× halves that and costs 0.10 SSIM, which only pays if the deadline
matters more than the result.

## Trace

```bash
vtracer -i build/up3x.png -o build/trace.svg \
  --clustering color-cluster --mode spline \
  --filter-speckle 3 --color-precision 8 --gradient-step 3 \
  --simplify 0.45 --path-precision 1 --optimize 2
```

Supersampling matters because the tracer fits curves to region boundaries, and
places them more accurately on a large smooth image than a small soft one. A 3×
source is the working default; beyond that, file size grows faster than accuracy.

**Flat artwork needs looser colour settings.** At the defaults, every
anti-aliased edge becomes its own fill layer. Measured on a flat logo:

| `--gradient-step` / `--color-precision` | paths | size | SSIM |
|---|---|---|---|
| 3 / 8 (default) | 6,357 | 381 KB | 0.9940 |
| 16 / 6 | 1,467 | 92 KB | 0.9917 |
| 24 / 5 | 379 | 31 KB | 0.9897 |

Use 16/6 for flat art with a few tones, 24/5 for one-ink artwork. The default
settings suit gradients and illustrations.

**Compression always runs.** If the trace exceeds roughly 120,000 paths, SVGO will
take tens of minutes or never finish. Treat that as a signal to reduce the trace:
drop the supersample factor to 2× or 1× and raise `--simplify` and
`--filter-speckle`. Do not ship an uncompressed file. A trace that cannot be
compressed is not a deliverable.

## Add the viewBox

vtracer writes `width` and `height` but no `viewBox`. Anything that scales the
image then clips it, including `verify.py`.

```bash
python3 - <<'PY'
import re
from PIL import Image
W, H = Image.open("build/up3x.png").size
s = open("build/trace.svg").read()
s = re.sub(r'width="\d+"\s+height="\d+"',
           f'viewBox="0 0 {W} {H}" width="{W // 3}" height="{H // 3}"',
           s, count=1)
open("build/trace.svg", "w").write(s)
PY
```

The viewBox stays in supersampled units for sub-pixel precision; `width` and
`height` are set to the source's pixel size. Replace them with inches at delivery.

## Compress

Keep two files: the trace as written, and the compressed deliverable.

```bash
cp build/trace.svg out.uncompressed.svg                          # fidelity ceiling
svgo -i build/trace.svg -o out.svg --precision 0 --multipass     # what ships
```

The gap between them is the cost of compression on this artwork, and it is worth
knowing per job: negligible on flat art, several points of SSIM on textured art.
The uncompressed file is also what you re-derive from if a later step needs the
original precision.

## Verify

```bash
python3 /path/to/image-to-svg/scripts/verify.py out.svg source.png               # ships
python3 /path/to/image-to-svg/scripts/verify.py out.uncompressed.svg source.png  # ceiling
```

Run both. The difference between the two scores is what compression cost on this
artwork; if it is large, the trace was too detailed to compress cheaply.

Requires Python 3, numpy, scipy, Pillow, and Chrome. It prints SSIM at full, half
and quarter scale, CIEDE2000 percentiles, an element census, and the pixel offset
it applied. Always point it at the untouched `source.png`, never at
`build/clean.png`, or the comparison is against a filtered copy of the input.

| metric | target |
|---|---|
| SSIM @1× | ≈ 0.96 |
| SSIM @¼ | 0.98–0.99 |
| ΔE00 median | < 2 |
| census | no `image`, `text`, `style`, base64 or `data:` |

An exact match is not achievable. A raster edge is a half-pixel transition; a path
edge is hard. Every metric measures that difference, which is why the reduced-scale
figures carry more information than the full-size one.

### Measurement errors

**Missing viewBox.** The common failure, and it produces a plausible score rather
than an obviously wrong one: 0.6–0.9 depending on how much of the canvas survived.
`verify.py` rewrites `width` and `height` but cannot invent a viewBox, so check the
file before reading anything into the number.

**Offset.** A few pixels of displacement between render and source can halve the
score. `verify.py` searches integer offsets and reports the one it applied.

**Previews.** An embedded thumbnail shows that the file is not blank. It cannot
show dropped detail or missing paths. Do not use one as a fidelity measurement.

## Limits

| source | outcome |
|---|---|
| Flat colour, hard edges, large type | Indistinguishable at 1:1 |
| Flat colour with fine line art | Close; edges soften slightly |
| Gradients across large areas | Banded; no parameter setting recovers them |
| Photograph | Not a vectorisation task |
| Screenshot or UI | Accurate; already flat colour |
| Scanned document | Depends on paper texture; threshold to two colours first |

Detail below roughly one source pixel is not recoverable, at any supersampling
factor.

## Failure modes

| symptom | cause |
|---|---|
| Score far below the artwork's class, image visually correct | missing `viewBox` |
| ~0.5 with doubled edges in the diff | render offset from the source |
| Black rectangle behind the artwork | alpha flattened during preparation |
| Flat areas slightly off-colour | gradient collapsed by `--color-precision` or `--gradient-step` |
| Solid rectangles over the artwork | background traced as geometry |
| Thin strokes missing | `--filter-speckle` too high |
| Corners visibly rounded | `--simplify` too high |
| Path count changed sharply after an edit | a different resampler was used |

## Isolating one element

1. Crop with a margin.
2. Flood-fill from the crop border to build an alpha mask. Only border-connected
   background is removed; interior light areas stay opaque.
3. Composite the crop onto the intended background, then trace it.
4. Clip the group to the crop box and position it with a translate.

A plain colour threshold fails when the crop contains two backgrounds: it leaves
solid blocks of each colour over the artwork. Overlapping crops leak into each
other; define clear zones for neighbouring art and clip every group.

## Editing text in a finished trace

Text is converted to outlines, so this is a geometry edit.

1. Find the same glyph elsewhere in the artwork, in the same face, weight and
   size.
2. Scale it to the target letter's width.
3. Reconstruct the background from a plane fitted to the surrounding pixels plus
   grain sampled from an empty area. A flat fill is visible as a rectangle.
4. Re-trace the entire image so all paths come from one run.

## Files

- `scripts/verify.py`: the verification described above.
- `REFERENCE.md`: parameter reference, preprocessing checks, and delivery formats.
- `evals/`: five real fixtures and a harness. Run `python3 evals/run.py` after any
  change to this skill; it exits non-zero when a score drops. The photograph in
  that corpus exists to catch a version that starts tracing everything.
