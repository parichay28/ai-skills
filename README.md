# AI skills

A collection of skills for AI coding agents. Each skill is a folder an agent can
load: a `SKILL.md` that states the method, references for depth, and where the
work is measurable, scripts and an eval suite.

## Skills

| skill | what it does |
|---|---|
| [`image-to-svg`](image-to-svg/) | Converts a JPEG or PNG into a vector SVG made of real paths, verifies it against the source with SSIM and CIEDE2000, and ships five eval fixtures with a baseline so changes can be measured rather than assumed. |

More are added here as they're finished. A skill only earns a place once it has
been run end to end on real input.

## Shape

Skills follow the same layout, though not every one needs every part:

```
skill-name/
  SKILL.md        the method an agent follows
  README.md       what it is for, in plain language
  REFERENCE.md    depth: parameters, limits, troubleshooting
  scripts/        anything runnable, with tests
  evals/          fixtures, a baseline, and a generated report
```

## Installing

Symlink a skill into the directory your agent reads:

```bash
ln -s "$PWD/image-to-svg" ~/.agents/skills/image-to-svg
```

The exact directory differs per agent; anything that loads `SKILL.md` from a
folder will work.

## What belongs in a skill

Useful to anyone, not just the person who wrote it:

- no paths, hostnames, or credentials from one machine
- no references to a private project or a specific client's artwork
- examples that stand on their own, with their licences recorded
- commands that run on a clean checkout, and a setup section for when they don't
