#!/usr/bin/env python3
"""Paired vector-math probe; not a proof of intrinsic selection or Minecraft FPS."""
import argparse
import json
import pathlib
import statistics
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--javac", required=True)
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--iterations", type=int, default=100000)
    p.add_argument("--out", default="vector-benchmark.json")
    a = p.parse_args()
    if a.rounds < 2 or a.iterations < 10000:
        p.error("At least two rounds and 10000 iterations")
    runtimes = {name: str(pathlib.Path(getattr(a, name)).resolve(strict=True))
                for name in ("baseline", "candidate")}
    flags = ["-Xms8G", "-Xmx8G", "-XX:+UseZGC", "-XX:+UseCompactObjectHeaders",
             "-XX:UseAVX=2", "-Xbatch", "--add-modules", "jdk.incubator.vector"]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([a.javac, "--add-modules", "jdk.incubator.vector", "-d", tmp,
                        str(ROOT / "tests/VectorMathProbe.java")], check=True)
        for round_index in range(a.rounds):
            order = list(runtimes)
            if round_index % 2:
                order.reverse()
            for name in order:
                out = subprocess.check_output([runtimes[name], *flags, "-cp", tmp,
                                               "VectorMathProbe", str(a.iterations)], text=True)
                sample = []
                for line in out.splitlines():
                    if not line.startswith("RESULT,"):
                        continue
                    _, op, dtype, bits, ns, lanes, checksum = line.split(",")
                    sample.append({"operator": op, "type": dtype, "width": int(bits),
                                   "runtime": name, "round": round_index, "ns": int(ns),
                                   "lanes": int(lanes), "ns_per_lane": int(ns) / int(lanes),
                                   "checksum": checksum})
                if len(sample) != 72 or len({(r["operator"], r["type"], r["width"]) for r in sample}) != 72:
                    raise RuntimeError("Incomplete vector benchmark")
                rows.extend(sample)
                print(name, round_index, "completed", flush=True)
    summary = []
    for op, dtype, width in sorted({(r["operator"], r["type"], r["width"]) for r in rows}):
        subset = [r for r in rows if (r["operator"], r["type"], r["width"]) == (op, dtype, width)]
        med = {name: statistics.median(r["ns_per_lane"] for r in subset if r["runtime"] == name)
               for name in runtimes}
        summary.append({"operator": op, "type": dtype, "width": width, "median_ns_per_lane": med,
                        "candidate_over_baseline": med["candidate"] / med["baseline"],
                        "checksum_variants": sorted({r["checksum"] for r in subset})})
    pathlib.Path(a.out).write_text(json.dumps({"flags": flags, "results": rows, "summary": summary,
        "limitations": "Includes Java harness/dispatch overhead. Each invocation checks numerical results. "
                       "Confirm intrinsic selection with separate JIT diagnostics; not a Minecraft benchmark."},
        indent=2) + "\n")


if __name__ == "__main__":
    main()
