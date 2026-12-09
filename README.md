# AI skills

A collection of skills for AI coding agents. Each skill teaches an agent one job
well enough to do it without being walked through it.

## Install

Skills install with the open [skills](https://github.com/vercel-labs/skills) CLI
(Node.js 22.20 or later):

```bash
npx skills add parichay28/ai-skills
```

Choose the skill and the agent to install it into. Add `-g` to make it available
in every project instead of the current one:

```bash
npx skills add parichay28/ai-skills --skill image-to-svg -g
```

## Skills

| skill | what it does |
|---|---|
| [`image-to-svg`](image-to-svg/) | Converts a JPEG or PNG into an SVG made of real paths, then verifies it against the source with SSIM and CIEDE2000. Ships five eval fixtures and a baseline so changes are measured, not assumed. |
