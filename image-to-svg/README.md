# image-to-svg

Converts a JPEG or PNG into an SVG made of real paths, then verifies the result
against the source. The method lives in [SKILL.md](SKILL.md); this file is the
short version: what it is for, and where it currently falls short.

## What it is for

Large-format print of artwork that only exists as a raster.

A 1,800 px image printed at 3 ft is about 50 PPI, which is soft at arm's length.
A traced SVG has no resolution limit: the printer rasterises it at whatever its
RIP runs at.

The usual path for a billboard, standee or printed board:

```
raster → SVG → PDF → CorelDRAW → CDR
```

Only the first two steps happen here. CDR cannot be written by any open-source
tool, since libcdr is read-only and CorelDRAW has no macOS build, so the PDF or
SVG is the handoff and the print shop's CorelDRAW does the last step. That is a
ten-second conversion on their side, and it reproduces the geometry exactly.

## Two outputs

Every run keeps both:

| file | what it is |
|---|---|
| `out.uncompressed.svg` | the trace as written, at its highest fidelity |
| `out.svg` | the same geometry after SVGO, and the file you send |

The report shows original → traced → compressed, so the cost of compression is
visible rather than inferred. On flat art the two are a fraction of a point
apart in SSIM; on detailed artwork the gap is several points.

## Known limitation: file size is not optimised

Fidelity is the priority; size is a side effect. The spread is wide:

| artwork | typical output |
|---|---|
| flat logo, few tones | 90–150 KB |
| technical drawing | 0.5 MB |
| poster from a JPEG | 5–10 MB |
| engraving or textured scan | 80 MB, 270,000 paths |

The last row is a real problem rather than a scaling inconvenience: many editors
stall, some RIPs reject the file, and SVGO cannot finish on it. The current
answer is "raise `--simplify`, or threshold the source to two colours first",
which is a workaround and not a budget.

**TBD:** a size-aware pass that simplifies to a target byte count or path count
without dropping below the fidelity gate.

## Running the evals

```bash
python3 evals/scripts/run.py --update   # trace, score, write baseline and report
python3 scripts/test_verify.py          # self-tests for the checker
```

`evals/samples/` holds five real images; licences and source URLs are in
[evals/SOURCES.md](evals/SOURCES.md). One of them is a photograph, kept as a
negative control: the correct result for it is no output at all.
