#!/usr/bin/env python3
"""Compare forced C2 code to an interpreter oracle; no performance claims."""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
FEATURES = ("GG2C2LoadScheduling", "GG2C2PressureScheduling")
KERNELS = {"kernelLoads", "kernelPressure", "kernelRefs", "kernelExceptions"}


def run(command, timeout=120):
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"exit {result.returncode}: {command!r}\n{result.stdout}")
    return result.stdout


def checksum(output):
    matches = re.findall(r"^GG2_C2_CHECKSUM=([0-9a-f]{16})$", output, re.MULTILINE)
    if len(matches) != 1:
        raise RuntimeError("Missing or ambiguous scheduler checksum: " + output)
    return matches[0]


def main():
    jdk, runtime, report = map(pathlib.Path, sys.argv[1:])
    java = str((runtime / "bin/java").resolve())
    common = [java, "-Xms64m", "-Xmx256m", "-XX:UseAVX=2",
              "-XX:+UnlockDiagnosticVMOptions"]
    with tempfile.TemporaryDirectory() as temp:
        work = pathlib.Path(temp)
        run([str((jdk / "bin/javac").resolve()), "-d", temp,
             str(ROOT / "tests/C2SchedulerProbe.java")])
        app = ["-cp", temp, "C2SchedulerProbe"]
        expected = checksum(run(common + ["-Xint", "-XX:+UseZGC",
                                         "-XX:+UseCompactObjectHeaders"] + app))
        defaults = run(common + ["-XX:+PrintFlagsFinal", "-version"])
        effective = {}
        for name in FEATURES:
            match = re.search(r"\b" + name + r"\s*(?::?=)\s*(true|false)\b", defaults)
            if not match:
                raise RuntimeError("Missing scheduler diagnostic flag: " + name)
            effective[name] = match[1] == "true"
        cpu = pathlib.Path("/proc/cpuinfo").read_text().split("\n\n")[0]
        fields = dict((k.strip(), v.strip()) for k, v in
                      (line.split(":", 1) for line in cpu.splitlines() if ":" in line))
        target = (fields.get("vendor_id"), fields.get("cpu family"), fields.get("model")) == (
                  "AuthenticAMD", "25", "68")
        if any(value != target for value in effective.values()):
            raise RuntimeError(f"Unexpected automatic scheduler policy: {effective}; target={target}")
        profiles = [(f"zgc-load-{int(load)}-pressure-{int(pressure)}", "ZGC", load, pressure, None)
                    for load in (False, True) for pressure in (False, True)]
        profiles += [(gc.lower() + "-both", gc, True, True, None)
                     for gc in ("G1GC", "ShenandoahGC", "ParallelGC")]
        profiles += [(f"zgc-stress-{seed}", "ZGC", True, True, seed) for seed in (7735, 19044)]
        rows = []
        for name, gc, load, pressure, seed in profiles:
            log = work / (name + ".xml")
            flags = ["-XX:" + ("+" if value else "-") + flag
                     for flag, value in zip(FEATURES, (load, pressure))]
            if seed is not None:
                flags += ["-XX:+StressLCM", "-XX:+StressGCM", f"-XX:StressSeed={seed}"]
            output = run(common + ["-XX:+Use" + gc, "-XX:+UseCompactObjectHeaders",
                         "-Xbatch", "-XX:-TieredCompilation", "-XX:CompileThreshold=100",
                         "-XX:CompileCommand=compileonly,C2SchedulerProbe::kernel*",
                         "-XX:CompileCommand=quiet", "-XX:+LogCompilation", "-XX:LogFile=" + str(log)]
                         + flags + app)
            actual = checksum(output)
            if actual != expected:
                raise RuntimeError(f"{name}: C2={actual}, interpreter={expected}")
            compiled = set()
            for node in ET.parse(log).getroot().iter("nmethod"):
                method = node.get("method", "").split()
                if node.get("compiler") == "c2" and len(method) >= 2 and method[0] == "C2SchedulerProbe":
                    compiled.add(method[1])
            if not KERNELS.issubset(compiled):
                raise RuntimeError(f"{name}: missing C2 compilation of {sorted(KERNELS - compiled)}")
            rows.append({"profile": name, "gc": gc, "flags": flags,
                         "checksum": actual, "compiled_kernels": sorted(compiled)})
            print(name, "passed", actual, flush=True)
        report.write_text(json.dumps({"status": "passed", "interpreter_checksum": expected,
                          "automatic_flags": effective, "host_is_rembrandt": target,
                          "profiles": rows, "performance_measured": False}, indent=2) + "\n")


if __name__ == "__main__":
    main()
