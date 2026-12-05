#!/usr/bin/env python3
"""Opt-in local diagnostics for C2, allocation, GC, and code-cache analysis."""
import argparse
import json
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--java", required=True)
    p.add_argument("--javac", required=True)
    p.add_argument("--output-dir", default="profile-results")
    p.add_argument("--heap", default="8G")
    p.add_argument("--gc", default="ZGC", choices=["ZGC", "G1GC", "ShenandoahGC", "ParallelGC"])
    p.add_argument("--extra-flag", action="append", default=[])
    p.add_argument("--assembly", action="store_true", help="Optional; requires hsdis for decoded assembly")
    p.add_argument("--perf", action="store_true", help="Optional Linux perf stat; may require permission")
    p.add_argument("--pid", type=int, help="Optional running local JVM for jcmd snapshots")
    args = p.parse_args()
    java = pathlib.Path(args.java).resolve(strict=True)
    out = pathlib.Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    common = ["-Xms" + args.heap, "-Xmx" + args.heap, "-XX:+Use" + args.gc,
              "-XX:+UseCompactObjectHeaders", *args.extra_flag]
    with (out / "flags.txt").open("w") as stream:
        subprocess.run([str(java), *common, "-XX:+PrintFlagsFinal", "-version"],
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run([args.javac, "-d", temp, str(ROOT / "tests/PerfProbe.java")], check=True)
        for mode in ("array", "objects", "allocation", "math", "branches", "zip"):
            cmd = [str(java), *common, "-XX:+UnlockDiagnosticVMOptions",
                   "-XX:+PrintCompilation", "-XX:+PrintInlining",
                   "-Xlog:gc*,safepoint,codecache=debug:file=" + str(out / (mode + "-gc.log")),
                   *(["-XX:+PrintAssembly"] if args.assembly else []),
                   "-cp", temp, "PerfProbe", mode, "60", "100"]
            with (out / (mode + "-jit.txt")).open("w") as stream:
                subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, check=True)
            if args.perf:
                if not shutil.which("perf"):
                    raise RuntimeError("Linux perf is not installed")
                with (out / (mode + "-perf.txt")).open("w") as stream:
                    subprocess.run(["perf", "stat", "-e", "cycles,instructions,branches,branch-misses,cache-misses",
                                    "--", str(java), *common, "-cp", temp, "PerfProbe",
                                    mode, "60", "100"], stdout=stream, stderr=subprocess.STDOUT, check=True)
    if args.pid:
        jcmd = java.with_name("jcmd")
        for command in ("Compiler.codecache", "Compiler.queue", "GC.heap_info", "VM.flags"):
            with (out / (command + ".txt")).open("w") as stream:
                subprocess.run([str(jcmd), str(args.pid), command], stdout=stream,
                               stderr=subprocess.STDOUT, check=True)
    (out / "settings.json").write_text(json.dumps(vars(args), indent=2) + "\n")


if __name__ == "__main__":
    main()
