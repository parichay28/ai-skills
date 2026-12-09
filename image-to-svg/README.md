# image-to-svg

Turns a JPEG or PNG into an SVG of real paths, verified against the source;
[SKILL.md](SKILL.md) has the method. For large-format print — billboard, standee
or printed board — of raster-only artwork, a 1,800 px image at 3 ft is ~50 PPI,
soft at arm's length; a traced SVG has no resolution limit: the printer
rasterises it at its RIP's resolution.

Only the first two happen here: `raster → SVG → PDF → CorelDRAW → CDR`. No
open-source tool writes CDR (libcdr is read-only, CorelDRAW has no macOS build),
so PDF or SVG is the handoff; the print shop's CorelDRAW does the last step,
geometry unchanged.

## Two outputs per trace

Every trace keeps `out.uncompressed.svg` (the trace as written, highest fidelity)
and `out.svg` (the same geometry after SVGO, and the file you send). The report
shows original → traced → compressed.

## Known limitation: file size is not optimised

Fidelity comes first; size is a side effect.

| artwork | typical output |
|---|---|
| flat logo, few tones | 90–150 KB |
| technical drawing | 0.5 MB |
| poster from a JPEG | 5–10 MB |
| engraving or textured scan (extreme) | 80 MB, 270,000 paths |

The last row breaks tools: editors stall, some RIPs reject it, SVGO cannot
finish. Raise `--simplify`, or threshold to two colours first: workarounds, not
a budget. **Not yet:** a size-aware pass targeting a byte or path count while
holding the fidelity gate.

## Evals

`python3 evals/scripts/run.py --update` traces, scores, writes the baseline and
`evals/output/report.html`; `python3 scripts/test_verify.py` self-tests the checker.
Five images in `evals/samples/` (licences: [SOURCES.md](evals/SOURCES.md)).
Details: [evals/README.md](evals/README.md).
