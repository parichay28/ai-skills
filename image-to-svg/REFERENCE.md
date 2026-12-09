# image-to-svg: reference

## Parameters

Two stages: segment into similar-colour regions, fit curves around each boundary. Parameters change both stages; none add detail absent from the source. Command: `SKILL.md` §Trace.

| flag | effect | guidance |
|---|---|---|
| `--clustering color-cluster` | region formation | default; alternatives degrade flat artwork |
| `--filter-speckle` | drops regions under N px | low keeps noise, high removes thin strokes |
| `--color-precision` | bits per channel | maximum; lower values band gradients |
| `--gradient-step` | colour delta between layers | moderate; lowering adds size for little gain |
| `--simplify` | curve tolerance in px | lower keeps fine line art, costs size |
| `--path-precision` | decimal places | one or two suffice at 3× |
| `--optimize` | path data rewrite (relative commands, shorthand) | level 2 is the working default |

Presets (`--gradient-step`/`--color-precision`): 16/6 flat art, 24/5 one-ink; defaults for local gradients.

| `--gradient-step`/`--color-precision`, flat logo at 3× | paths | size | SSIM |
|---|---|---|---|
| 3 / 8 (default) | 6,357 | 381 KB | 0.9940 |
| 16 / 6 | 1,467 | 92 KB | 0.9917 |
| 24 / 5 | 379 | 31 KB | 0.9897 |

## Compression

Command: `SKILL.md` §Compress and verify.

At `--precision 0`, SVGO rounds to whole units where tracing wrote one decimal (0.1 unit): 0.5 unit worst case, 0.17 source pixels at 3×, typically half the size. Negligible.

SVGO 4 keeps `viewBox` and `<title>` intact by default. An older pinned SVGO may not: `removeViewBox` strips the coordinate system, `removeTitle` the metadata, `removeDimensions` drops width/height, keeping the viewBox. Confirm all three.

SVGO rewrites path data without changing geometry, cutting a trace by roughly half. picosvg, built for icons, normalises to absolute coordinates and tends to inflate traced artwork; `svgcleaner` is unmaintained.

Compression time grows with path count. Optimisers turn near-straight cubics into lines and merge points, so segments can fall by a third while path count barely moves. Editors use paths; transfer uses bytes.

## Preprocessing checks

| check | consequence |
|---|---|
| Effective PPI at final size | below ~150 PPI is the usual reason to vectorise; above, resolution is not the constraint |
| Alpha channel | irrelevant on a solid background; essential to isolate artwork |
| Colour profile | CMYK shifts when converted to sRGB; confirm the authoritative profile |
| JPEG artefacts | blocking creates spurious regions; denoise first, never re-save a JPEG before tracing |
| DPI metadata | irrelevant; only pixel dimensions and final size matter |

## Expected results

Scores track edge density: anti-aliasing error lives on edges.

| artwork | SSIM @1× | ΔE00 median | pixels under 3 |
|---|---|---|---|
| Flat logo or icon, few tones | 0.99–0.999 | ≈ 0.2 | > 97% |
| Flat-colour poster, clean PNG source | 0.96–0.98 | ≈ 0.5 | 85–95% |
| Poster from JPEG, paper texture | 0.90–0.94 | ≈ 2 | 70–85% |
| Textured scan or engraving | 0.93–0.97 | 1–2 | 75–90% |
| Dense illustration | 0.94–0.96 | 2–3 | 70–80% |

Size and path count track texture, not importance; flat art should reach 0.99+. A flat-colour result far below range: check the measurement first.

| source | outcome |
|---|---|
| Flat colour, hard edges, large type | Indistinguishable at 1:1 |
| Flat colour with fine line art | Close; edges soften slightly |
| Gradients across large areas | Banded; no parameter setting recovers them |
| Photograph | Not a vectorisation task |
| Screenshot or UI | Accurate; already flat colour |
| Scanned document | Depends on paper texture; threshold to two colours first |

## Verification

`verify.py out.svg source.png [--width N]` (SKILL.md §Compress and verify). Judge against the class range above, not its built-in default pass line.

The census must pass `verify.py`'s allowlist check. For colour by hand, use region medians: a patch beside text or line work includes the anti-aliased edge and overstates the difference.

Once the score plateaus, further changes trade size or detail for differences below measurement noise. The remaining error is anti-aliasing.

## Delivery

| requirement | format |
|---|---|
| Print master | SVG with physical dimensions (width/height in inches), plus a vector PDF (`rsvg-convert -f pdf -o out.pdf out.svg`) |
| Recipient cannot open SVG | JPEG, 2400–3000 px long edge; a high-density phone screen, a few hundred KB |
| Screen viewing | SVG with `width="100%"`, or a JPEG |

Confirm the aspect ratio against the final medium and the formats the recipient's software opens.
