#!/usr/bin/env python3
"""Compare two newMiner checkouts (baseline, candidate) with the same MORK build.

  benchmark_mm2.py BASELINE_DIR CANDIDATE_DIR [--sizes 20000,50000] [--reps 5]

Set MORK_BIN to the MORK program. Run order alternates between the two
versions. Patterns and supports must be identical in every run.
"""
import argparse, csv, os, statistics, subprocess, sys, tempfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("baseline"), parser.add_argument("candidate")
parser.add_argument("--sizes", default="20000,50000,100000")
parser.add_argument("--shapes", default="uniform,hub,chain,nested")
parser.add_argument("--modes", default="false,true", help="allow-variable-predicates")
parser.add_argument("--reps", type=int, default=5)
parser.add_argument("--support", type=int, default=50)
parser.add_argument("--depth", type=int, default=5)
parser.add_argument("--csv", default="benchmark-runs.csv")
args = parser.parse_args()
if "MORK_BIN" not in os.environ:
    sys.exit("ERROR: set MORK_BIN")
env = {"MM2_TIMEOUT_SECONDS": "3600", **os.environ}
here = Path(__file__).resolve().parent
versions = {"baseline": Path(args.baseline).resolve(), "candidate": Path(args.candidate).resolve()}
new_file = not Path(args.csv).exists()
failed = False
with tempfile.TemporaryDirectory() as tmp, open(args.csv, "a", newline="") as log:
    writer = csv.writer(log)
    if new_file:
        writer.writerow("shape facts varpred version run seconds peak_rss_kib conjunctions".split())
    for size in args.sizes.split(","):
        for shape in args.shapes.split(","):
            data = Path(tmp, f"{shape}-{size}.metta")
            subprocess.run([sys.executable, here / "generate.py", shape, size, data], check=True)
            for mode in args.modes.split(","):
                results, expected = {name: [] for name in versions}, None
                for run in range(args.reps):
                    for name in list(versions)[:: 1 if run % 2 == 0 else -1]:
                        out = Path(tmp, f"out-{name}.metta")
                        metrics = out.with_suffix(".metrics.tsv")
                        out.unlink(missing_ok=True), metrics.unlink(missing_ok=True)
                        subprocess.run(["bash", versions[name] / "scripts/run-fixed-depth-mm2.sh",
                                        data, "3", str(args.support), str(args.depth), mode, out],
                                       check=True, env=env, stdout=subprocess.DEVNULL)
                        m = dict(line.split("\t", 1) for line in metrics.read_text().splitlines())
                        patterns = sorted(out.read_text().splitlines())
                        expected = patterns if expected is None else expected
                        if patterns != expected:
                            print(f"MISMATCH {shape} {size} {mode} {name} run {run + 1}")
                            failed = True
                        row = (float(m["wall_seconds"]), int(m["peak_rss_kib"]))
                        results[name].append(row)
                        writer.writerow([shape, size, mode, name, run + 1, *row, len(patterns)])
                        log.flush()
                (bt, bm), (ct, cm) = ([statistics.median(x) for x in zip(*results[n])] for n in versions)
                print(f"{shape:8s} {size:>7s} varpred={mode:5s} time {bt:8.2f} -> {ct:8.2f}s "
                      f"({100 * (ct - bt) / bt:+.1f}%)  rss {bm:.0f} -> {cm:.0f} KiB "
                      f"({100 * (cm - bm) / bm:+.1f}%)  patterns={len(expected)}", flush=True)
print("RESULT: outputs DIFFER" if failed else "RESULT: patterns and supports identical in all runs")
sys.exit(1 if failed else 0)