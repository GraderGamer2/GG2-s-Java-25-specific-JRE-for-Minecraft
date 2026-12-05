#!/usr/bin/env python3
"""Run isolated A/B experiments on the owner's physical machine. No PGO."""
import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILES = {
    "pretouch": ["-XX:+AlwaysPreTouch"],
    "prefetch-distance-128": ["-XX:AllocatePrefetchDistance=128"],
    "prefetch-distance-256": ["-XX:AllocatePrefetchDistance=256"],
    "prefetch-step-64": ["-XX:AllocatePrefetchStepSize=64"],
    "prefetch-disabled": ["-XX:AllocatePrefetchStyle=0"],
    "code-cache-384m": ["-XX:ReservedCodeCacheSize=384m"],
    "compiler-threads-4": ["-XX:CICompilerCount=4"],
    "earlier-compilation": ["-XX:CompileThresholdScaling=0.75"],
    "later-compilation": ["-XX:CompileThresholdScaling=1.25"],
    "loop-align-32": ["-XX:OptoLoopAlignment=32"],
    "vector-128": ["-XX:MaxVectorSize=16"],
    "vector-256": ["-XX:MaxVectorSize=32"],
    "inline-48": ["-XX:MaxInlineSize=48"],
    "inline-hot-400": ["-XX:FreqInlineSize=400"],
    "unroll-32": ["-XX:LoopMaxUnroll=32"],
    "xmm-object-init": ["-XX:+UseXMMForObjInit"],
    "no-xmm-arraycopy": ["-XX:-UseXMMForArrayCopy"],
    "no-superword": ["-XX:-UseSuperWord"],
    "gc-g1": [], "gc-shenandoah": [], "gc-parallel": [],
}
GCS = {"gc-g1": "G1GC", "gc-shenandoah": "ShenandoahGC", "gc-parallel": "ParallelGC"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--java", required=True)
    p.add_argument("--javac", required=True)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--heap", default="8G")
    p.add_argument("--profile", choices=sorted(PROFILES), action="append")
    p.add_argument("--output-dir", default="tuning-results")
    args = p.parse_args()
    out = pathlib.Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    java = str(pathlib.Path(args.java).resolve())
    report = {}
    for name in args.profile or PROFILES:
        flags = PROFILES[name]
        gc = GCS.get(name, "ZGC")
        probe = subprocess.run([java, "-XX:+Use" + gc, "-XX:+UseCompactObjectHeaders",
                                *flags, "-version"], capture_output=True, text=True)
        if probe.returncode:
            report[name] = {"status": "unsupported", "diagnostic": probe.stderr}
            continue
        command = [sys.executable, str(ROOT / "scripts/benchmark.py"), "--javac", args.javac,
                   "--baseline", java, "--candidate", java, "--rounds", str(args.rounds),
                   "--heap", args.heap, "--candidate-gc", gc, "--out", str(out / (name + ".json")),
                   *["--candidate-flag=" + flag for flag in flags]]
        result = subprocess.run(command)
        report[name] = {"status": "complete" if result.returncode == 0 else "failed",
                        "gc": gc, "flags": flags, "exit": result.returncode}
        (out / "index.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "index.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
