# Evals

Five fixtures, one harness, one baseline. Any change to the skill has to keep
these numbers or explain why they moved.

```bash
python3 evals/scripts/run.py            # run, compare, and write output/report.html
python3 evals/scripts/run.py --update   # accept the current results as the new baseline
python3 evals/scripts/run.py --only diagram --no-report
```

Exit code is the number of regressions, so it drops into CI unchanged.

## The fixtures

Real files from Wikimedia Commons, fetched by `fetch_samples.py`. Licences and
source URLs are recorded in `SOURCES.md`; re-running the fetcher reproduces the
corpus.

| fixture | what it tests | expected | gate |
|---|---|---|---|
| `logo-flat.jpg` | flat black type on white | trace | SSIM ≥ 0.985 |
| `diagram.png` | technical line drawing, small labels | trace | SSIM ≥ 0.930 |
| `poster.jpg` | flat-colour poster, JPEG with paper texture | trace | SSIM ≥ 0.900 |
| `emblem.jpg` | detailed flat-colour crest | trace | SSIM ≥ 0.900 |
| `photo.jpg` | a photograph | **refuse** | soft gradient > 60% |

The set covers one flat logo, one technical drawing, one detailed crest, one
poster, and one photograph. Between them they exercise few-colour flat art,
fine line work, many small shapes, JPEG texture, and the refusal path.

The photo is the important one. A harness that only tests successes will happily
reward a skill that traces everything.

The run writes `output/report.html` on the way out, so a single command produces
the SVGs, the baseline and the page you look at. `--no-report` skips it.

## What a run checks

For each traceable fixture the harness executes the documented pipeline:
supersample, trace, insert the viewBox, compress, verify. It records SSIM at 1×
and ¼, ΔE00 median, path count, bytes and wall-clock seconds.

Per case it fails if:

- SSIM falls more than `TOLERANCE` (0.01) below the baseline
- SSIM lands under the case's gate
- path count exceeds the case's cap
- a fixture that should be refused gets traced anyway
- compression cannot complete (it is never skipped; the case fails instead)

## Setting the baseline

`baseline.json` is whatever the skill produced when it was last known good. It is
not an aspiration. It is a record of what the skill last produced. When you
improve the skill, `--update` only
after confirming the new numbers are better on at least one case and no worse on
the rest.

## What this does not measure

Whether the instructions are followable. The harness runs the pipeline itself; it
does not read the prose. For that, give the skill to an agent with no context and
watch where it stalls. That is a separate exercise, and it found more real
defects than any numeric check.
