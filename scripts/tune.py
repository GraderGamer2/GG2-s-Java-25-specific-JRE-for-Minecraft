#!/usr/bin/env python3
"""Run isolated A/B experiments on the owner's physical machine. No PGO."""
import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILES = {
    "c2-scheduler-upstream": ["-XX:+UnlockDiagnosticVMOptions", "-XX:-GG2C2LoadScheduling", "-XX:-GG2C2PressureScheduling"],
    "c2-load-off": ["-XX:+UnlockDiagnosticVMOptions", "-XX:-GG2C2LoadScheduling"],
    "c2-pressure-off": ["-XX:+UnlockDiagnosticVMOptions", "-XX:-GG2C2PressureScheduling"],
    "c2-both-on": ["-XX:+UnlockDiagnosticVMOptions", "-XX:+GG2C2LoadScheduling", "-XX:+GG2C2PressureScheduling"],
    "c2-reg-scheduling-off": ["-XX:-OptoRegScheduling"],
    "tlab-waste-2": ["-XX:TLABWasteTargetPercent=2"],
    "tlab-waste-4": ["-XX:TLABWasteTargetPercent=4"],
    "tlab-no-resize": ["-XX:-ResizeTLAB"],
    "pretouch": ["-XX:+AlwaysPreTouch"],
    "prefetch-distance-128": ["-XX:AllocatePrefetchDistance=128"],
    "prefetch-distance-256": ["-XX:AllocatePrefetchDistance=256"],
    "prefetch-step-64": ["-XX:AllocatePrefetchStepSize=64"],
    "prefetch-write": ["-XX:AllocatePrefetchInstr=3"],
    "prefetch-lines-2": ["-XX:AllocatePrefetchLines=2"],
    "prefetch-lines-4": ["-XX:AllocatePrefetchLines=4"],
    "prefetch-disabled": ["-XX:AllocatePrefetchStyle=0"],
    "code-cache-384m": ["-XX:ReservedCodeCacheSize=384m"],
    "compiler-threads-4": ["-XX:CICompilerCount=4"],
    "earlier-compilation": ["-XX:CompileThresholdScaling=0.75"],
    "later-compilation": ["-XX:CompileThresholdScaling=1.25"],
    "loop-align-32": ["-XX:OptoLoopAlignment=32"],
    "loop-align-64": ["-XX:OptoLoopAlignment=64"],
    "entry-align-64": ["-XX:+UnlockExperimentalVMOptions", "-XX:CodeEntryAlignment=64"],
    "stosb-off": ["-XX:-UseFastStosb"],
    "prefetch-distance-512": ["-XX:AllocatePrefetchDistance=512"],
    "unaligned-copy-off": ["-XX:-UseUnalignedLoadStores"],
    "vector-128": ["-XX:MaxVectorSize=16"],
    "vector-256": ["-XX:MaxVectorSize=32"],
    "inline-48": ["-XX:MaxInlineSize=48"],
    "inline-hot-400": ["-XX:FreqInlineSize=400"],
    "unroll-32": ["-XX:LoopMaxUnroll=32"],
    "xmm-object-init": ["-XX:+UseXMMForObjInit"],
    "no-xmm-arraycopy": ["-XX:-UseXMMForArrayCopy"],
    "no-superword": ["-XX:-UseSuperWord"],
    "compiler-threads-2": ["-XX:CICompilerCount=2"],
    "compiler-threads-6": ["-XX:CICompilerCount=6"],
    "gc-threads-4-2": ["-XX:ParallelGCThreads=4", "-XX:ConcGCThreads=2"],
    "gc-threads-8-2": ["-XX:ParallelGCThreads=8", "-XX:ConcGCThreads=2"],
    "gc-threads-8-4": ["-XX:ParallelGCThreads=8", "-XX:ConcGCThreads=4"],
    "gc-threads-12-4": ["-XX:ParallelGCThreads=12", "-XX:ConcGCThreads=4"],
    "code-cache-512m": ["-XX:ReservedCodeCacheSize=512m"],
    "segmented-cache": ["-XX:ReservedCodeCacheSize=384m", "-XX:NonNMethodCodeHeapSize=12m",
                        "-XX:ProfiledCodeHeapSize=156m", "-XX:NonProfiledCodeHeapSize=216m"],
    "fpu-spilling-off": ["-XX:-UseFPUForSpilling"],
    "z-allocation-spike-3": ["-XX:ZAllocationSpikeTolerance=3.0"],
    "thp": ["-XX:+UseTransparentHugePages"],
    "pretouch-thp": ["-XX:+AlwaysPreTouch", "-XX:+UseTransparentHugePages"],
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
                                *flags, "-XX:+PrintFlagsFinal", "-version"],
                               capture_output=True, text=True)
        if probe.returncode:
            report[name] = {"status": "unsupported", "diagnostic": probe.stderr}
            continue
        (out / (name + "-effective-flags.txt")).write_text(probe.stdout + "\n" + probe.stderr)
        command = [sys.executable, str(ROOT / "scripts/benchmark.py"), "--javac", args.javac,
                   "--baseline", java, "--candidate", java, "--rounds", str(args.rounds),
                   "--heap", args.heap, "--candidate-gc", gc, "--out", str(out / (name + ".json")),
                   *["--candidate-flag=" + flag for flag in flags]]
        result = subprocess.run(command)
        report[name] = {"status": "complete" if result.returncode == 0 else "failed",
                        "gc": gc, "flags": flags, "exit": result.returncode,
                        "effective_flags": name + "-effective-flags.txt"}
        (out / "index.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "index.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
