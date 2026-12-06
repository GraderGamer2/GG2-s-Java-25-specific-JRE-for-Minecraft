"""Preserve SVML arithmetic; align the existing non-EVEX l9 entry points."""
import re
import subprocess
from pathlib import Path

OPS = ("acos", "asin", "atan2", "atan", "cbrt", "cos", "cosh", "exp", "expm1",
       "hypot", "log10", "log1p", "log", "pow", "sin", "sinh", "tan", "tanh")
DIRECTORY = "src/jdk.incubator.vector/linux/native/libjsvml"
ENTRY = re.compile(r"(?m)^([ \t]*)\.align[ \t]+16[ \t]*,[ \t]*0x90([ \t]*\n"
                   r"[ \t]*\.globl[ \t]+(__jsvml_\w+_l9)[ \t]*$)")


def expected_symbols(kind, op):
    widths = (1, 2, 4) if kind == "d" else (4, 8)
    stem = op if kind == "d" else op + "f"
    return {f"__jsvml_{stem}{width}_ha_l9" for width in widths}


def all_symbols():
    return {s for kind in ("d", "s") for op in OPS for s in expected_symbols(kind, op)}


def align_sources(root):
    directory = root / DIRECTORY
    expected_files = {f"jsvml_{kind}_{op}_linux_x86.S" for kind in ("d", "s") for op in OPS}
    actual_files = {p.name for p in directory.glob("jsvml_*_linux_x86.S")}
    if actual_files != expected_files:
        raise RuntimeError("SVML source inventory changed; review before applying alignment")
    changed = set()
    for kind in ("d", "s"):
        for op in OPS:
            path = directory / f"jsvml_{kind}_{op}_linux_x86.S"
            source = path.read_text()
            matches = list(ENTRY.finditer(source))
            names = {m.group(3) for m in matches}
            if names != expected_symbols(kind, op) or len(names) != len(matches):
                raise RuntimeError("SVML alignment context changed: " + path.name)
            # Only the entry alignment directive is changed. Preserve NOP fill,
            # instructions, constant tables, labels, CFI and alternate ISA entries.
            patched = ENTRY.sub(lambda m: m.group(1) + ".p2align 5,0x90" + m.group(2), source)
            if patched == source:
                raise RuntimeError("SVML alignment patch had no effect: " + path.name)
            path.write_text(patched)
            changed.update(names)
    if changed != all_symbols() or len(changed) != 90:
        raise RuntimeError("Unexpected SVML alignment coverage")
    print("GG2: aligned 90 l9 SVML entries across 36 source files; arithmetic unchanged.", flush=True)


def audit_binary(path):
    output = subprocess.check_output(["nm", "-D", "--defined-only", str(path)], text=True)
    found = {}
    expected = all_symbols()
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[-1].split("@")[0] in expected:
            found[fields[-1].split("@")[0]] = int(fields[0], 16)
    missing = expected - found.keys()
    misaligned = {name: hex(address) for name, address in found.items() if address % 32}
    if missing or misaligned:
        raise RuntimeError("SVML entry alignment audit failed: missing=" + str(sorted(missing))
                           + " misaligned=" + str(misaligned))
    return {"source_files": 36, "entries": len(found), "entry_alignment_bytes": 32,
            "symbols": {name: hex(value) for name, value in sorted(found.items())},
            "arithmetic_changes": False}
