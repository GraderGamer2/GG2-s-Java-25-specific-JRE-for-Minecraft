#!/usr/bin/env python3
"""Alternate repeatable real Java application runs, record Linux process metrics."""
import argparse
import json
import os
import pathlib
import subprocess
import time

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--out", required=True)
    p.add_argument("--baseline-flag", action="append", default=[])
    p.add_argument("--candidate-flag", action="append", default=[])
    p.add_argument("args", nargs=argparse.REMAINDER)
    a = p.parse_args()
    args = a.args[1:] if a.args[:1] == ["--"] else a.args
    if not args or a.rounds < 2:
        p.error("Supply repeatable, exiting Java command arguments after --")
    root = pathlib.Path(a.out).resolve()
    root.mkdir(parents=True, exist_ok=False)
    variants = {"baseline": (str(pathlib.Path(a.baseline).resolve(strict=True)), a.baseline_flag),
                "candidate": (str(pathlib.Path(a.candidate).resolve(strict=True)), a.candidate_flag)}
    results = []
    metadata = {"cpu": pathlib.Path("/proc/cpuinfo").read_text().split("\n\n")[0],
                "kernel": list(os.uname()), "args": args, "variants": variants, "results": results}
    for i in range(a.rounds):
        order = list(variants)
        if i % 2: order.reverse()
        for name in order:
            java, flags = variants[name]
            stem = root / (name + "-" + str(i))
            with stem.with_suffix(".log").open("w") as log:
                start = time.monotonic()
                result = subprocess.run(["/usr/bin/time", "-f", "%e,%U,%S,%M,%F,%R,%c,%w",
                                         "-o", str(stem.with_suffix(".metrics")),
                                         java, *flags, *args], stdout=log, stderr=subprocess.STDOUT)
                wall = time.monotonic() - start
            results.append({"name": name, "round": i, "seconds": wall, "exit": result.returncode,
                            "metrics_file": stem.with_suffix(".metrics").name})
            (root / "results.json").write_text(json.dumps(metadata, indent=2) + "\n")
            result.check_returncode()

if __name__ == "__main__":
    main()
