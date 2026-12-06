#!/usr/bin/env python3
"""Inventory upstream source components and native build definitions."""
import collections
import json
import pathlib
import re
import sys
from native_policy import ASSEMBLY_LIBRARIES, BUILD_ONLY

root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
extensions = {".java", ".c", ".cc", ".cpp", ".h", ".hpp", ".S", ".s", ".ad"}
counts = collections.defaultdict(collections.Counter)
for path in (root / "src").rglob("*"):
    if not path.is_file() or path.suffix not in extensions:
        continue
    rel = path.relative_to(root / "src")
    component = rel.parts[0]
    if component == "hotspot":
        component = "/".join(rel.parts[:3])
    counts[component][path.suffix] += 1
targets = []
for file in sorted((root / "make").rglob("*.gmk")):
    text = file.read_text(errors="replace")
    for m in re.finditer(r"(?ms)^([ \t]*)\$\(\s*eval\s+\$\(\s*call\s+SetupJdkLibrary,\s*(\w+),.*?^\1\)\)", text):
        block = m.group()
        name = re.search(r"(?m)^\s*NAME\s*:?=\s*([^,\\\n]+)", block)
        opt = re.search(r"(?m)^\s*OPTIMIZATION\s*:?=\s*([^,\\\n]+)", block)
        targets.append({"makefile": str(file.relative_to(root)), "target": m.group(2),
                        "name": name.group(1).strip() if name else None,
                        "optimization": opt.group(1).strip() if opt else "upstream default",
                        "linux_policy": ("assembly/build-only exception" if name and
                            "lib" + name.group(1).strip() in {*ASSEMBLY_LIBRARIES, *BUILD_ONLY}
                            else "central shared-library policy if eligible; actual audit required")})
out.write_text(json.dumps({
    "scope": "src subtrees by source extension and SetupJdkLibrary definitions under make; not line-by-line semantic analysis",
    "source_counts": {k: dict(v) for k, v in sorted(counts.items())},
    "native_targets": targets,
    "limitations": "platform-conditional and unbuilt targets included; actual compile coverage is in build-report.json"
}, indent=2) + "\n")
