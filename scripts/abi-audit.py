#!/usr/bin/env python3
"""Compare exported dynamic ELF symbols with the pinned, published R7 runtime."""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / "upstream.json").read_text())["abi_baseline"]
# Linker-defined end-of-segment markers are not runtime ABI.
IGNORE = frozenset(("_edata", "_end", "__bss_start", "__bss_start__", "edata", "end"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def exports(path):
    text = subprocess.check_output(["readelf", "--dyn-syms", "--wide", str(path)], text=True)
    symbols = set()
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 8 or not re.fullmatch(r"\d+:", fields[0]):
            continue
        bind, vis, ndx, name = fields[4:8]
        if bind not in ("GLOBAL", "WEAK", "UNIQUE") or vis not in ("DEFAULT", "PROTECTED") or ndx == "UND":
            continue
        if name.split("@", 1)[0] not in IGNORE:
            symbols.add(name)
    return symbols


def main():
    runtime, work, report_file = map(pathlib.Path, sys.argv[1:])
    meta = json.loads((work / "input.json").read_text())
    if meta["source_commit"] != BASE["source_commit"]:
        report_file.write_text(json.dumps({
            "status": "skipped: different upstream source commit",
            "baseline": BASE["tag"], "source_commit": meta["source_commit"],
        }, indent=2) + "\n")
        return
    archive = work / "r7-abi-baseline.tar.gz"
    if not archive.is_file() or digest(archive) != BASE["sha256"]:
        archive.unlink(missing_ok=True)
        subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--output",
                        str(archive), BASE["url"]], check=True)
    if digest(archive) != BASE["sha256"]:
        raise RuntimeError("R7 ABI baseline archive failed pinned SHA-256")
    report = {}
    with tempfile.TemporaryDirectory(dir=work) as tmp, tarfile.open(archive, "r:gz") as tar:
        root = pathlib.Path(tmp)
        tar_members = tar.getmembers()
        # Compare every baseline shared library; never extract arbitrary paths.
        for member in tar_members:
            rel = pathlib.PurePosixPath(member.name)
            if (len(rel.parts) < 3 or rel.parts[0] != "gg2-java25-zen3-minecraft"
                    or rel.parts[1] != "lib" or rel.suffix != ".so" or not member.isfile()
                    or ".." in rel.parts):
                continue
            candidate = runtime.joinpath(*rel.parts[1:])
            key = str(pathlib.PurePosixPath(*rel.parts[1:]))
            if not candidate.is_file():
                report[key] = {"missing_library": True}
                continue
            baseline = root / "baseline.so"
            stream = tar.extractfile(member)
            if stream is None:
                raise RuntimeError("Unable to read baseline member " + member.name)
            with stream, baseline.open("wb") as out:
                shutil.copyfileobj(stream, out)
            old = exports(baseline)
            new = exports(candidate)
            report[key] = {"baseline_exports": len(old), "candidate_exports": len(new),
                           "removed": sorted(old - new), "added": sorted(new - old)}
    if len(report) < 37:
        raise RuntimeError("Unexpected R7 ABI baseline library count: " + str(len(report)))
    failed = [name for name, row in report.items() if row.get("missing_library") or row.get("removed")]
    report_file.write_text(json.dumps({
        "status": "failed" if failed else "passed",
        "baseline": BASE["tag"], "baseline_sha256": BASE["sha256"],
        "missing_exports_or_libraries": failed, "libraries": report
    }, indent=2) + "\n")
    if failed:
        raise RuntimeError("R7 dynamic export regression: " + ", ".join(failed)
                           + "; see " + str(report_file))


if __name__ == "__main__":
    main()
