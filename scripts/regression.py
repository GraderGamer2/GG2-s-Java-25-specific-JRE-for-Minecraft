#!/usr/bin/env python3
"""Run selected upstream regression tests using the built, untrimmed JDK."""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
GROUPS = {
    "jdk": ["java/util/zip/DeInflate.java", "java/util/zip/FlaterTest.java",
            "java/util/zip/DeflaterDictionaryTests.java",
            "javax/imageio/plugins/jpeg/CompressionVals.java",
            "javax/imageio/plugins/jpeg/ReadAsGrayTest.java",
            "java/awt/color/ICC_Profile/ExpectedNPEOnNull.java",
            "java/util/Arrays/SortingNearlySortedPrimitive.java"],
    "hotspot/jtreg": ["compiler/arraycopy/TestArrayCopyConjoint.java",
                      "compiler/arraycopy/TestArrayCopyDisjoint.java",
                      "gc/z/TestAlwaysPreTouch.java",
                      "runtime/logging/ClassLoadUnloadTest.java"],
}


def run(*args, **kwargs):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def prepare(jdk, work):
    spec = json.loads((ROOT / "upstream.json").read_text())["jtreg"]
    archive_name = "jtreg-" + spec["version"] + ".zip"
    archive = work / archive_name
    sums = work / "jtreg-SHA1SUMS"
    run("curl", "--fail", "--location", "--retry", "3", "-o", sums,
        spec["base_url"] + "SHA1SUMS")
    matches = [line.split()[0] for line in sums.read_text().splitlines()
               if len(line.split()) == 2 and line.split()[1].lstrip("*").removeprefix("./") == archive_name]
    if len(matches) != 1 or not re.fullmatch(r"[0-9a-fA-F]{40}", matches[0]):
        raise RuntimeError("Missing jtreg distribution checksum")
    run("curl", "--fail", "--location", "--retry", "3", "-o", archive,
        spec["base_url"] + archive_name)
    data = archive.read_bytes()
    if hashlib.sha1(data).hexdigest() != matches[0].lower():
        raise RuntimeError("jtreg checksum mismatch")
    unpack = work / "jtreg-dist"
    if unpack.exists():
        shutil.rmtree(unpack)
    run("unzip", "-oq", archive, "-d", unpack)
    jars = list(unpack.rglob("lib/jtreg.jar"))
    if len(jars) != 1:
        raise RuntimeError("Expected one jtreg.jar")
    jar = jars[0]
    version = run(jdk / "bin/java", "-jar", jar, "-version",
                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    # Shipilev's checksum-verified 8.3+1 archive currently reports 8.3-dev+0.
    # Accept exactly the reviewed build labels; do not accept arbitrary dev builds.
    expected = {"jtreg 8.3+1", "jtreg 8.3-dev+0"}
    if not version.splitlines() or version.splitlines()[0].strip() not in expected:
        raise RuntimeError("Unexpected jtreg version: " + version)
    metadata = {"version": version, "sha256": hashlib.sha256(data).hexdigest(),
                "published_sha1": matches[0], "jar": str(jar)}
    (work / "jtreg-preflight.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print("Verified jtreg preflight:", version.splitlines()[0], flush=True)
    return metadata


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--prepare":
        prepare(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
        return
    source, jdk, work = map(pathlib.Path, sys.argv[1:])
    preflight = work / "jtreg-preflight.json"
    meta = json.loads(preflight.read_text()) if preflight.is_file() else prepare(jdk, work)
    jar = pathlib.Path(meta["jar"])
    if not jar.is_file():
        raise RuntimeError("Preflighted jtreg jar missing")
    results = {}
    for group, names in GROUPS.items():
        suite = source / "test" / group
        for name in names:
            if not (suite / name).is_file():
                raise RuntimeError("Upstream test removed: " + name)
        label = group.replace("/", "-")
        w = work / ("jtreg-work-" + label)
        r = work / ("jtreg-report-" + label)
        # Print failed JTR diagnostics to the workflow log, not just a Python
        # subprocess traceback. Keep the original nonzero exit status.
        try:
            run(jdk / "bin/java", "-jar", jar, "-jdk:" + str(jdk),
                "-w:" + str(w), "-r:" + str(r), "-concurrency:2",
                "-timeoutFactor:4", "-verbose:summary",
                *(suite / name for name in names))
        except subprocess.CalledProcessError:
            for file in sorted(w.rglob("*.jtr")):
                content = file.read_text(errors="replace")
                if "test result: Passed." not in content:
                    print("FAILED JTR:", file, "\n", content[-20000:], flush=True)
            raise
        summary = r / "text/summary.txt"
        if not summary.is_file():
            raise RuntimeError("Missing jtreg summary")
        result = summary.read_text()
        if sum("Passed." in line for line in result.splitlines()) < len(names):
            raise RuntimeError("Not all selected tests passed: " + result)
        results[group] = result
    meta.pop("jar", None)
    meta["results"] = results
    (work / "jtreg-result.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
