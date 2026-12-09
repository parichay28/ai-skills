# Evals

Five fixtures, one baseline: a skill change keeps these numbers or explains why.

```bash
python3 evals/scripts/run.py            # run, compare, write evals/output/report.html
python3 evals/scripts/run.py --update   # accept baseline
python3 evals/scripts/run.py --only diagram --no-report
```

Run from the skill root. Exit code is the regression count. `--update` rewrites `baseline.json`, the last
known good run, not an aspiration: accept only numbers that improve one case and
weaken none.

Wikimedia Commons files in `samples/`, no network; licences in `SOURCES.md`.

| fixture | tests | expected | gate |
|---|---|---|---|
| `logo-flat.jpg` | flat black type on white | trace | SSIM ≥ 0.985 |
| `diagram.png` | technical line drawing, small labels | trace | SSIM ≥ 0.930 |
| `poster.jpg` | flat-colour poster, JPEG paper texture | trace | SSIM ≥ 0.900 |
| `emblem.jpg` | detailed flat-colour crest | trace | SSIM ≥ 0.900 |
| `photo.jpg` | a photograph | **refuse** | soft gradient > 60% |

The photo is the negative control: a harness testing only successes rewards
tracing everything.

## What a run checks

The harness runs the pipeline per traceable fixture (supersample,
trace, viewBox, compress, verify) and records SSIM at 1× and ¼, ΔE00 median,
paths, bytes and seconds. A case fails if:

- SSIM drops more than `TOLERANCE` (0.03) below baseline, or under the gate
- path count over the case's cap
- a fixture that should be refused gets traced
- compression must complete; a failure aborts the run

## What this does not measure

Whether the instructions are followable: the harness runs the pipeline, never the
prose. Give the skill to a fresh agent and watch where it stalls.
