# image-to-svg: reference

## How tracing works

Two stages, in order:

1. The image is segmented into regions of similar colour.
2. Curves are fitted around each region's boundary.

Parameter changes affect region formation and boundary simplification. None of
them add information that is absent from the source.

## Parameters

```bash
vtracer -i up3x.png -o trace.svg \
  --clustering color-cluster --mode spline \
  --filter-speckle 3 --color-precision 8 --gradient-step 3 \
  --simplify 0.45 --path-precision 1 --optimize 2
```

| flag | effect | guidance |
|---|---|---|
| `--clustering color-cluster` | region formation | default; alternatives degrade flat artwork |
| `--filter-speckle N` | discards regions below N px | low keeps noise, high removes thin strokes |
| `--color-precision N` | bits per channel | maximum; lower values band gradients |
| `--gradient-step N` | colour delta between layers | moderate; lowering it increases size for little gain |
| `--simplify N` | curve tolerance in px | vendor suggests 1–2.5; lower values keep fine line art at the cost of size |
| `--path-precision N` | decimal places | one or two is sufficient at 3× |
| `--optimize N` | rewrites path data (relative commands, shorthand) | cuts bytes ~35%, leaves colours untouched |

Two presets cover most artwork:

```bash
# flat art: logos, icons, screenshots
--gradient-step 16 --color-precision 6

# one-ink artwork, maximum smallness
--gradient-step 24 --color-precision 5
```

Both collapse anti-aliased edges into the fill they belong to. Measured on a flat
logo: 6,357 paths / 381 KB at the defaults versus 1,467 / 92 KB at 16/6, for 0.002
SSIM.

## Compression

```bash
svgo -i trace.svg -o out.svg --precision 0 --multipass
```

Rounding to whole units is coarser than the trace's own precision: tracing writes
one decimal (0.1 unit), SVGO then rounds to whole units (0.5 unit worst case). In
a 3× coordinate space that is 0.17 source pixels, and it typically halves the file
size. Measured error does not change; if a later step needs the original decimals,
keep the pre-SVGO trace.

`removeViewBox` and `removeTitle` are inactive in SVGO 4's default preset, so
disabling them changes nothing there. They matter only when pinning an older SVGO,
where both are on by default:

| plugin | effect |
|---|---|
| `removeViewBox` | removes the coordinate system |
| `removeDimensions` | removes `width`/`height`, keeping the viewBox |
| `removeTitle` | removes document metadata |

### Why SVGO

Measured on the eval corpus, raw trace → compressed:

| fixture | raw | SVGO `--precision 0 --multipass` | picosvg 0.22 |
|---|---|---|---|
| flat logo | 207 KB | **92 KB (−56%)** | 354 KB (+71%) |
| technical diagram | 2.5 MB | **504 KB (−80%)** | 5.1 MB (+106%) |

picosvg normalises to absolute coordinates and is built for icon-sized files; on
traced artwork it inflates them. `svgcleaner` has no package and has not been
maintained since 2020. SVGO is the compressor.

SVGO's cost grows sharply with path count: a 522,000-path trace did not finish
`--multipass` in 42 minutes, and a single pass did not finish in 15. Compression is
mandatory, so the answer is to make the trace compressible — retrace at a lower
supersample factor, or with a looser `--simplify` and higher `--filter-speckle`,
until it completes. On a textured scan, dropping 3× to 2× moved the trace from
272,000 paths to 67,000 and let SVGO finish in under four minutes.

Path count and segment count diverge under compression. Optimisers convert
near-straight cubics into lines and merge points, so segment count can fall by a
third while path count barely changes. Editors operate on paths; transfer size
depends on bytes.

## Preprocessing checks

| check | consequence |
|---|---|
| Effective PPI at final size | below ~150 PPI at print size is the usual reason to vectorise; above it, resolution is not the constraint |
| Alpha channel | irrelevant for a solid background; essential when the artwork must be isolated |
| Colour profile | a CMYK source shifts when converted to sRGB; confirm which profile is authoritative |
| JPEG artefacts | blocking produces spurious regions; denoise first and never re-save a JPEG before tracing |
| DPI metadata | has no bearing on output; only pixel dimensions and final size matter |

## Expected results

Scores track edge density, because anti-aliasing error lives on edges.

| artwork | SSIM @1× | ΔE00 median | pixels under 3 |
|---|---|---|---|
| Flat logo or icon, few tones | 0.99–0.999 | ≈ 0.2 | > 97% |
| Poster or certificate, clean PNG source | 0.96–0.98 | ≈ 0.5 | 85–95% |
| Poster or certificate from JPEG, paper texture | 0.90–0.94 | ≈ 2 | 70–85% |
| Engraving or textured scan | 0.93–0.97 | 1–2 | 75–90% |
| Dense illustration | 0.94–0.96 | 2–3 | 70–80% |

File size and path count track texture, not importance: an engraving can produce
500,000 paths and 100 MB at the defaults.

The 0.96 figure quoted in SKILL.md is the middle row. A simple logo scoring 0.96
is far below what that artwork should reach.

Results materially below these figures on flat-colour artwork indicate a
measurement error before they indicate a tracing error.

## Verification

```bash
python3 scripts/verify.py out.svg source.png [--width N]
```

| metric | target |
|---|---|
| SSIM @1× | ≥ 0.955 (the flat-colour norm is ≈0.96; the gate sits just below it to tolerate anti-aliasing differences) |
| SSIM @¼ | ≥ 0.98 |
| ΔE00 median | < 2 (roughly one just-noticeable difference at ΔE00) |
| ΔE00 p99 | informational; edges dominate |
| census | no `image`, `text`, `style`, base64 or `data:` |

`verify.py` reports per-pixel ΔE00: median, p99, and the share of pixels under 3.
When comparing colour by hand instead, use medians over whole regions. A patch
chosen next to text or line work includes the anti-aliased edge and overstates the
difference.

Once the score plateaus, further parameter changes trade size or detail for
differences below measurement noise. The remaining error is anti-aliasing.

## Delivery

| requirement | format |
|---|---|
| Print master | SVG with physical dimensions, plus a vector PDF |
| Recipient cannot open SVG | JPEG at 2400–3000 px on the long edge, enough for a high-density phone screen and still a few hundred KB |
| Screen viewing | SVG with `width="100%"`, or a JPEG |

Confirm the aspect ratio against the final medium, and confirm which formats the
recipient's software opens.
