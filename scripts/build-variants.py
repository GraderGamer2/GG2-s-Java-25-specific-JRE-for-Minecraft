#!/usr/bin/env python3
"""Sequential isolated full local JRE builds for compiler/O2/debloat comparisons."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILES = {
    "gcc14-o3": {},
    "gcc14-o2": {"GG2_EXPERIMENTAL_NATIVE_O2": "1"},
    "minimal-debug": {"GG2_EXPERIMENTAL_MINIMAL_DEBUG": "1"},
    "zip-1": {"GG2_EXPERIMENTAL_JLINK_COMPRESSION": "zip-1"},
    "zip-6": {"GG2_EXPERIMENTAL_JLINK_COMPRESSION": "zip-6"},
    "tier1": {"GG2_EXPERIMENTAL_TIER1": "1"},
    "gcc15-o3": {},
    "gcc16-o3": {},
    "gcc15-incremental": {"GG2_EXPERIMENTAL_INCREMENTAL_LTO": "1"},
    "gcc16-incremental": {"GG2_EXPERIMENTAL_INCREMENTAL_LTO": "1"},
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir", required=True, help="New directory outside this checkout")
    p.add_argument("--profile", choices=sorted(PROFILES), action="append", required=True)
    p.add_argument("--gcc15-prefix")
    p.add_argument("--gcc16-prefix")
    a = p.parse_args()
    if os.environ.get("GITHUB_ACTIONS"):
        p.error("Experimental variant builds are local only")
    out = pathlib.Path(a.output_dir).resolve()
    if out == ROOT or ROOT in out.parents or out in ROOT.parents:
        p.error("Choose a new unrelated output directory")
    if out.exists():
        p.error("Output directory must not exist")
    os_release = pathlib.Path("/etc/os-release").read_text()
    if 'ID=debian' not in os_release.splitlines() or 'VERSION_ID="13"' not in os_release.splitlines():
        p.error("Use Debian 13 x86-64")
    pairs = {}
    for name in set(a.profile):
        major = 15 if name.startswith("gcc15") else 16 if name.startswith("gcc16") else 14
        prefix = a.gcc15_prefix if major == 15 else a.gcc16_prefix if major == 16 else None
        if major != 14 and not prefix:
            p.error("Provide matching compiler prefix for " + name)
        pair = [str(pathlib.Path(prefix).resolve() / "bin" / tool) if prefix else tool + "-14"
                for tool in ("gcc", "g++")]
        for exe in pair:
            version = subprocess.check_output([exe, "-dumpversion"], text=True).strip()
            if int(version.split(".")[0]) != major:
                p.error("Wrong compiler version: " + exe + " " + version)
        pairs[name] = pair
    out.mkdir(parents=True)
    clean = os.environ.copy()
    for key in list(clean):
        if key.startswith(("GG2_", "GITHUB_", "CCACHE_")) or key in ("GH_TOKEN", "CC", "CXX"):
            clean.pop(key)
    # Resolve once for all variants, so an upstream release mid-run cannot
    # silently change the version being compared.
    shared = out / "shared"
    shared.mkdir()
    (shared / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts/resolve.py", shared / "scripts/resolve.py")
    shutil.copy2(ROOT / "upstream.json", shared / "upstream.json")
    subprocess.run([sys.executable, str(shared / "scripts/resolve.py")], env=clean, check=True)
    meta = (shared / ".work/input.json").read_bytes()
    results = {}
    for name in dict.fromkeys(a.profile):
        checkout = out / name
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", ".work", ".cache", "dist", "__pycache__"))
        work = checkout / ".work"
        work.mkdir()
        (work / "input.json").write_bytes(meta)
        cache = checkout / ".cache"
        cache.mkdir()
        (cache / "source").symlink_to(shared / "source", target_is_directory=True)
        (shared / "source").mkdir(exist_ok=True)
        env = {**clean, **PROFILES[name], "CC": pairs[name][0], "CXX": pairs[name][1]}
        result = subprocess.run([sys.executable, str(checkout / "scripts/build.py")], cwd=checkout, env=env)
        results[name] = {"exit": result.returncode, "dist": str(checkout / "dist"),
                         "compiler": pairs[name], "profile": PROFILES[name]}
        (out / "variants.json").write_text(json.dumps(results, indent=2) + "\n")
        if result.returncode:
            print("Variant failed:", name, file=sys.stderr, flush=True)
    if any(entry["exit"] for entry in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
