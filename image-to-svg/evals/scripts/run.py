#!/usr/bin/env python3
"""Eval harness for the image-to-svg skill.

Runs the skill's documented pipeline over the fixtures, scores each result, and
compares against a recorded baseline. Any future edit to the skill must keep
these numbers or explain the change.

    python3 evals/scripts/run.py             # run and compare to baseline
    python3 evals/scripts/run.py --update    # run and rewrite the baseline
    python3 evals/scripts/run.py --only logo-flat

Exit code is the number of regressions, capped at 100.
"""
import argparse
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # evals/
SKILL = os.path.dirname(HERE)                                       # skill root
SAMPLES = os.path.join(HERE, "samples")
WORK = os.path.join("/tmp", "image-to-svg-evals")
OUT = os.path.join(HERE, "output")
BASELINE = os.path.join(HERE, "baseline.json")
LOCK = os.path.join(HERE, ".running")
VERIFY = os.path.join(SKILL, "scripts", "verify.py")
VT = os.environ.get("VT", "vtracer")

# expect: "trace" or "refuse". ssim: minimum SSIM@1x for a trace.
CASES = {
    "logo-flat": {"ssim": 0.985, "paths": 15000, "why": "flat black type on white"},
    "diagram": {"ssim": 0.930, "paths": 60000, "why": "technical line drawing, small labels"},
    "emblem": {"ssim": 0.900, "paths": 60000, "why": "detailed flat crest"},
    "poster": {"ssim": 0.900, "paths": 90000, "why": "flat-colour poster, JPEG source"},
    "photo": {"ssim": None, "paths": None, "why": "photograph, expect refusal", "expect": "refuse"},
}

# Observed run-to-run variance on the poster fixture was 0.03 SSIM with identical
# inputs, so a tighter tolerance would report noise as a regression.
TOLERANCE = 0.03   # allowed SSIM drop before it counts as a regression

CLASSIFY = """
import numpy as np
from PIL import Image
from scipy.ndimage import sobel

im = Image.open("source.png")
if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
    im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    im = Image.alpha_composite(bg, im)
im = im.convert("RGB")
counts = im.getcolors(maxcolors=1_000_000)
colours = len(counts) if counts else 1_000_000
g = np.asarray(im.convert("L"), dtype=float)
mag = np.hypot(sobel(g, 0), sobel(g, 1))
soft = ((mag > 12) & (mag < 90)).mean() * 100
print(colours, round(soft, 1))
"""

PREPARE = """
from PIL import Image
im = Image.open("build/clean.png").convert("RGB")
factor = 3
while (im.width * factor) * (im.height * factor) > 20_000_000 and factor > 1:
    factor -= 1
im.resize((im.width * factor, im.height * factor), Image.LANCZOS).save("build/up3x.png")
"""


def colour_count(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    return len(im.getcolors(maxcolors=1_000_000) or [])


def preflight(path):
    """The skill's own check: above ~50k colours, tracing will posterise."""
    return colour_count(path) > 50_000


PATH_LIMIT = 120_000   # above this SVGO takes tens of minutes; reduce the trace
SVGO_TIMEOUT = 900

# each fallback is (supersample factor, simplify, filter-speckle). None = class default.
LADDER = [(None, None, None), (2, 1.5, 8), (1, 1.0, 6)]

VIEWBOX = """
import re
from PIL import Image
W, H = Image.open("build/up3x.png").size
s = open("build/trace.svg").read()
s = re.sub(r'width="\\d+"\\s+height="\\d+"',
           f'viewBox="0 0 {W} {H}" width="{W//3}" height="{H//3}"', s, count=1)
open("build/trace.svg", "w").write(s)
"""


def trace(work, colours, soft, factor, simplify, speckle):
    """One trace attempt: supersample, trace, add the viewBox. Returns path count."""
    if factor is not None:
        subprocess.run(["python3", "-c", f"""
from PIL import Image
im = Image.open("build/clean.png").convert("RGB")
im.resize((im.width * {factor}, im.height * {factor}), Image.LANCZOS).save("build/up3x.png")
"""], cwd=work, check=True)
    else:
        subprocess.run(["python3", "-c", PREPARE], cwd=work, check=True)

    if simplify is not None:
        params = ["--gradient-step", "3", "--color-precision", "8",
                  "--simplify", str(simplify), "--filter-speckle", str(speckle)]
    elif colours < 5000 and soft < 30:
        params = ["--gradient-step", "16", "--color-precision", "6",
                  "--simplify", "0.45", "--filter-speckle", "3"]
    elif soft >= 30:
        params = ["--gradient-step", "3", "--color-precision", "8",
                  "--simplify", "1.5", "--filter-speckle", "6"]
    else:
        params = ["--gradient-step", "3", "--color-precision", "8",
                  "--simplify", "0.45", "--filter-speckle", "3"]

    subprocess.run([VT, "-i", "build/up3x.png", "-o", "build/trace.svg",
                    "--clustering", "color-cluster", "--mode", "spline",
                    "--path-precision", "1", "--optimize", "2"] + params,
                   cwd=work, check=True, capture_output=True)
    subprocess.run(["python3", "-c", VIEWBOX], cwd=work, check=True)
    return open(os.path.join(work, "build", "trace.svg")).read().count("<path")


def run_case(name, cfg):
    src = None
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(SAMPLES, name + ext)
        if os.path.exists(p):
            src = p
            break
    if not src:
        return {"name": name, "error": "fixture missing"}

    work = os.path.join(WORK, name)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)
    shutil.copy(src, os.path.join(work, "source.png"))

    out = subprocess.run(["python3", "-c", CLASSIFY], cwd=work,
                         capture_output=True, text=True, check=True).stdout.split()
    colours, soft = int(out[0]), float(out[1])
    expect = cfg.get("expect", "trace")
    is_photo = soft > 60

    if expect == "refuse":
        return {"name": name, "colours": colours,
                "action": "refused" if is_photo else "traced",
                "ok": is_photo, "why": cfg["why"]}

    t0 = time.time()
    os.makedirs(os.path.join(work, "build"), exist_ok=True)
    shutil.copy(os.path.join(work, "source.png"), os.path.join(work, "build", "clean.png"))

    attempts, paths = [], None
    for factor, simplify, speckle in LADDER:
        paths = trace(work, colours, soft, factor, simplify, speckle)
        attempts.append({"factor": factor or "class default", "paths": paths})
        if paths <= PATH_LIMIT:
            break

    # keep the uncompressed trace as a first-class output: it is the fidelity
    # ceiling, and the report needs both to show what compression cost
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(os.path.join(work, "build", "trace.svg"),
                os.path.join(OUT, name + ".uncompressed.svg"))

    t_compress = time.time()
    subprocess.run(["svgo", "-i", "build/trace.svg", "-o", "out.svg",
                    "--precision", "0", "--multipass"],
                   cwd=work, check=True, capture_output=True, timeout=SVGO_TIMEOUT)
    compress_s = round(time.time() - t_compress, 1)
    elapsed = time.time() - t0

    raw = os.path.join(work, "build", "trace.svg")
    raw_bytes = os.path.getsize(raw)
    size = os.path.getsize(os.path.join(work, "out.svg"))
    def verify(svg):
        r = subprocess.run(["python3", VERIFY, svg, "source.png"],
                           cwd=work, capture_output=True, text=True)
        try:
            return json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])
        except ValueError:
            return None

    data = verify("out.svg")
    if data is None:
        return {"name": name, "error": "verify.py produced no JSON"}
    raw_data = verify(os.path.join("build", "trace.svg"))

    shutil.copy(os.path.join(work, "out.svg"), os.path.join(OUT, name + ".svg"))

    return {
        "name": name,
        "distinct_colours": colours,
        "soft_gradient": soft,
        "ssim_1x": data["ssim_1x"],
        "ssim_quarter": data["ssim_quarter"],
        "de00_median": data["de00_median"],
        "paths": data["census"]["path"],
        "bytes": size,
        "raw_bytes": raw_bytes,
        "raw_ssim_1x": (raw_data or {}).get("ssim_1x"),
        "raw_de00_median": (raw_data or {}).get("de00_median"),
        "raw_paths": (raw_data or {}).get("census", {}).get("path"),
        "svgo_saving": round(100 * (1 - size / raw_bytes), 1),
        "compress_seconds": compress_s,
        "attempts": attempts,
        "seconds": round(elapsed, 1),
        "ok": data["ssim_1x"] >= cfg["ssim"] and data["census"]["path"] <= cfg["paths"],
    }


def acquire_lock():
    """Two concurrent runs share /tmp work dirs and delete each other's files."""
    if os.path.exists(LOCK):
        try:
            pid = int(open(LOCK).read().strip() or 0)
        except ValueError:
            pid = 0
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except PermissionError:
                alive = True          # exists, owned by another user
            except OSError:
                alive = False         # no such process
        if alive and pid != os.getpid():
            sys.exit(f"another eval run is active (pid {pid}). "
                     f"Wait for it, or delete {LOCK} if that is wrong.")
    open(LOCK, "w").write(str(os.getpid()))


def release_lock():
    try:
        os.remove(LOCK)
    except OSError:
        pass


def run_meta():
    """What produced this baseline, so a later run can be compared honestly."""
    def version(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[0]
        except Exception:
            return "unknown"
    return {
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "vtracer": version([VT, "--version"]),
        "svgo": version(["svgo", "--version"]),
        "python": platform.python_version(),
        "host": platform.platform(),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true", help="rewrite the baseline")
    ap.add_argument("--only", help="run a single case")
    ap.add_argument("--no-report", action="store_true", help="skip report.html")
    args = ap.parse_args()

    acquire_lock()
    try:
        return _main(args)
    finally:
        release_lock()


def _main(args):
    if shutil.which(VT) is None and not os.path.exists(VT):
        sys.exit(f"vtracer not found ({VT}); set $VT to the binary path")

    base = {}
    if os.path.exists(BASELINE) and not args.update:
        base = {k: v for k, v in json.load(open(BASELINE)).items()
                if not k.startswith("_")}

    names = [args.only] if args.only else list(CASES)
    results, regressions = {}, []

    for name in names:
        r = run_case(name, CASES[name])
        results[name] = r
        prev = base.get(name)

        if r.get("error"):
            print(f"{name:11} ERROR  {r['error']}")
            regressions.append(name)
            continue

        if r.get("action") == "refused":
            print(f"{name:11} refused as expected  ({r['colours']:,} colours)")
            if not r.get("ok"):
                regressions.append(name)
            continue

        flag = "ok"
        if prev and prev.get("ssim_1x"):
            drop = prev["ssim_1x"] - r["ssim_1x"]
            if drop > TOLERANCE:
                flag = f"REGRESSION -{drop:.3f}"
                regressions.append(name)
        if not r["ok"]:
            if CASES[name].get("xfail"):
                r["known_issue"] = CASES[name]["xfail"]
                flag = "known limitation"
            else:
                flag = "below threshold"
                regressions.append(name)

        print(f"{name:11} ssim1x {r['ssim_1x']:.4f}  1/4 {r['ssim_quarter']:.4f}  "
              f"dE00 {r['de00_median']:.2f}  paths {r['paths']:>6}  "
              f"{r['bytes']//1024:>5} KB  {r['seconds']:>5}s  {flag}")

    for name, r in results.items():
        if not r.get("ok") and CASES[name].get("xfail"):
            r["known_issue"] = CASES[name]["xfail"]

    if args.update or not base:
        json.dump({"_meta": run_meta(), **results}, open(BASELINE, "w"), indent=1)
        print(f"\nbaseline written: {len(results)} cases")

    if not args.no_report:
        subprocess.run([sys.executable, os.path.join(HERE, "scripts", "report.py")], check=True)
    else:
        print(f"\n{len(regressions)} regression(s)")
    return min(len(regressions), 100)


if __name__ == "__main__":
    sys.exit(main())
