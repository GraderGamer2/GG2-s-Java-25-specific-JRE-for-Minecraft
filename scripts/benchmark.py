#!/usr/bin/env python3
"""Local paired JVM micro-workload probe; not a Minecraft FPS benchmark."""
import argparse
import csv
import json
import os
import pathlib
import statistics
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--javac", required=True, help="Java 25 JDK compiler")
    parser.add_argument("--baseline", required=True, help="R1 or official Temurin bin/java")
    parser.add_argument("--candidate", required=True, help="R2 bin/java")
    parser.add_argument("--gc", choices=["ZGC", "G1GC", "ShenandoahGC", "ParallelGC"], default="ZGC")
    parser.add_argument("--heap", default="8G")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--extra-flag", action="append", default=[])
    parser.add_argument("--baseline-flag", action="append", default=[])
    parser.add_argument("--candidate-flag", action="append", default=[])
    parser.add_argument("--baseline-gc", choices=["ZGC", "G1GC", "ShenandoahGC", "ParallelGC"])
    parser.add_argument("--candidate-gc", choices=["ZGC", "G1GC", "ShenandoahGC", "ParallelGC"])
    parser.add_argument("--candidate-preload", help="Trusted local allocator .so, candidate process only")
    parser.add_argument("--out", default="benchmark.json")
    args = parser.parse_args()
    if args.rounds < 2:
        parser.error("At least two rounds required")
    runtimes = {"baseline": str(pathlib.Path(args.baseline).resolve()),
                "candidate": str(pathlib.Path(args.candidate).resolve())}
    common = ["-Xms" + args.heap, "-Xmx" + args.heap,
              "-XX:+UseCompactObjectHeaders", *args.extra_flag]
    flags = {"baseline": [*common, "-XX:+Use" + (args.baseline_gc or args.gc), *args.baseline_flag],
             "candidate": [*common, "-XX:+Use" + (args.candidate_gc or args.gc), *args.candidate_flag]}
    envs = {name: os.environ.copy() for name in runtimes}
    if args.candidate_preload:
        allocator = pathlib.Path(args.candidate_preload).resolve(strict=True)
        if not allocator.is_file():
            parser.error("Allocator must be a trusted local shared-library file")
        envs["candidate"]["LD_PRELOAD"] = str(allocator)
    results = []
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run([args.javac, "-d", temp, str(ROOT / "tests/PerfProbe.java")], check=True)
        for mode in ("array", "allocation", "zip", "objects", "math", "branches"):
            for round_index in range(args.rounds):
                order = list(runtimes)
                if round_index % 2:
                    order.reverse()
                for name in order:
                    cmd = [runtimes[name], *flags[name], "-cp", temp, "PerfProbe", mode, "60", "100"]
                    output = subprocess.check_output(cmd, text=True, env=envs[name])
                    values = [(int(a), int(b)) for a, b in csv.reader(output.splitlines())]
                    if len(values) != 100 or len({b for _, b in values}) != 1:
                        raise RuntimeError("Unexpected probe output")
                    results.append({"mode": mode, "runtime": name, "round": round_index,
                                    "median_ns": statistics.median(a for a, _ in values),
                                    "checksum": values[0][1], "samples_ns": [a for a, _ in values]})
                    print(mode, round_index, name, results[-1]["median_ns"], flush=True)
    for mode in ("array", "allocation", "zip", "objects", "math", "branches"):
        if len({r["checksum"] for r in results if r["mode"] == mode}) != 1:
            raise RuntimeError("Mismatched workload result: " + mode)
    versions = {name: subprocess.check_output([java, "-version"], stderr=subprocess.STDOUT, text=True)
                for name, java in runtimes.items()}
    pathlib.Path(args.out).write_text(json.dumps({"flags": flags, "versions": versions,
                                                  "candidate_preload": args.candidate_preload,
                                                  "results": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
