#!/usr/bin/env python3
"""Opt-in app CDS/AOT class-only startup comparison; no recorded method profiles."""
import argparse
import json
import pathlib
import subprocess
import time

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--java", required=True)
    p.add_argument("--out", required=True, help="New directory for probe caches and timing data")
    p.add_argument("--rounds", type=int, default=5)
    p.add_argument("--aot-class-only", action="store_true",
                   help="Use Java 25 AOT class linking with method-profile recording/replay explicitly off")
    p.add_argument("args", nargs=argparse.REMAINDER,
                   help="After --, an explicitly chosen repeatable Java app invocation which exits")
    a = p.parse_args()
    java = str(pathlib.Path(a.java).resolve(strict=True))
    args = a.args[1:] if a.args[:1] == ["--"] else a.args
    if not args or a.rounds < 2:
        p.error("Provide a repeatable exiting Java application and at least two rounds")
    if any(x.startswith(("-XX:AOT", "-XX:+AOT", "-XX:-AOT", "-Xshare:", "-XX:SharedArchiveFile",
                         "-XX:ArchiveClassesAtExit")) for x in args):
        p.error("Remove caller-supplied AOT/CDS flags for the comparison")
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    if a.aot_class_only:
        archive = out / "app.aot"
        no_profiles = ["-XX:+UnlockDiagnosticVMOptions", "-XX:-AOTRecordTraining",
                       "-XX:-AOTReplayTraining"]
        create = [*no_profiles, "-XX:AOTCacheOutput=" + str(archive)]
        baseline = [*no_profiles, "-XX:AOTMode=off"]
        candidate = [*no_profiles, "-XX:AOTMode=on", "-XX:AOTCache=" + str(archive)]
    else:
        archive = out / "app.jsa"
        create = ["-XX:ArchiveClassesAtExit=" + str(archive)]
        baseline = ["-Xshare:on"]
        candidate = ["-Xshare:on", "-XX:SharedArchiveFile=" + str(archive)]
    with (out / "creation.log").open("w") as log:
        subprocess.run([java, *create, *args], stdout=log, stderr=subprocess.STDOUT, check=True)
    if not archive.is_file() or archive.stat().st_size == 0:
        raise RuntimeError("No usable application archive created")
    results = []
    for i in range(a.rounds):
        variants = [("baseline", baseline), ("candidate", candidate)]
        if i % 2: variants.reverse()
        for name, flags in variants:
            with (out / (name + "-" + str(i) + ".log")).open("w") as log:
                start = time.monotonic()
                subprocess.run([java, *flags, *args], stdout=log, stderr=subprocess.STDOUT, check=True)
                results.append({"round": i, "variant": name, "seconds": time.monotonic() - start})
    (out / "timings.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
