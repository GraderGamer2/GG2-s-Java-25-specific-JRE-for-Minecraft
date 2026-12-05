#!/usr/bin/env python3
"""Build source, verify compiler commands, package and test a standalone JRE."""
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
DIST = ROOT / "dist"
SOURCE = WORK / "openjdk"
BOOT = WORK / "boot"
META = json.loads((WORK / "input.json").read_text())
LOCK = json.loads((ROOT / "upstream.json").read_text())
ZLIB_SOURCE = WORK / "zlib-ng"
ZLIB_BUILD = WORK / "zlib-build"
ZLIB_INSTALL = WORK / "zlib-install"
NATIVE_LTO = ("libjava", "libzip", "libjimage", "libnet", "libnio")
CPU = "-march=znver3 -mtune=znver3"
NAME = "gg2-java25-zen3-minecraft"
# Keep dynamically loaded runtime APIs and the compiler API, not developer tools.
EXCLUDED = {"jdk.javadoc", "jdk.jlink", "jdk.jpackage", "jdk.jshell",
            "jdk.jdeps", "jdk.jconsole", "jdk.editpad", "jdk.internal.ed",
            "jdk.jstatd", "jdk.hotspot.agent", "jdk.localedata"}
KEPT_COMMANDS = {"java", "keytool", "jcmd", "jfr"}


def run(*args, cwd=ROOT, capture=False):
    command = [str(a) for a in args]
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, cwd=cwd, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.STDOUT if capture else None).stdout


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def build_zlib():
    pin = LOCK["zlib_ng"]
    for path in (ZLIB_SOURCE, ZLIB_BUILD, ZLIB_INSTALL):
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
    run("git", "init", ZLIB_SOURCE)
    run("git", "remote", "add", "origin", "https://github.com/" + pin["repository"] + ".git", cwd=ZLIB_SOURCE)
    run("git", "fetch", "--depth=1", "origin", "refs/tags/" + pin["tag"], cwd=ZLIB_SOURCE)
    run("git", "checkout", "--detach", "FETCH_HEAD", cwd=ZLIB_SOURCE)
    require(run("git", "rev-parse", "HEAD", cwd=ZLIB_SOURCE, capture=True).strip() == pin["commit"],
            "zlib-ng pinned commit mismatch")
    run("cmake", "-S", ZLIB_SOURCE, "-B", ZLIB_BUILD,
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_INSTALL_PREFIX=" + str(ZLIB_INSTALL),
        "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_POSITION_INDEPENDENT_CODE=ON",
        "-DCMAKE_C_FLAGS_RELEASE=-O3 -DNDEBUG " + CPU,
        "-DBUILD_SHARED_LIBS=OFF", "-DZLIB_COMPAT=ON",
        "-DWITH_NATIVE_INSTRUCTIONS=OFF", "-DWITH_RUNTIME_CPU_DETECTION=ON",
        "-DWITH_AVX512=OFF", "-DWITH_AVX512VNNI=OFF", "-DWITH_VPCLMULQDQ=OFF",
        "-DBUILD_TESTING=ON", "-DWITH_GTEST=OFF", "-DWITH_BENCHMARKS=OFF",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON")
    run("cmake", "--build", ZLIB_BUILD, "--parallel", "2")
    run("ctest", "--test-dir", ZLIB_BUILD, "--output-on-failure", "--parallel", "2", "--no-tests=error")
    run("cmake", "--install", ZLIB_BUILD)
    require((ZLIB_INSTALL / "lib/libz.a").is_file(), "Static compatible zlib-ng archive missing")
    require((ZLIB_INSTALL / "include/zlib.h").is_file(), "Compatible zlib-ng header missing")
    # Check actual compiled C commands for Zen 3 and prohibit runner-native ISA.
    entries = json.loads((ZLIB_BUILD / "compile_commands.json").read_text())
    commands = [entry.get("command", " ".join(entry.get("arguments", []))) for entry in entries]
    require(commands and all("-march=znver3" in c and "-march=native" not in c
                             for c in commands if ".c " in c or c.endswith(".c")),
            "Unexpected zlib-ng CPU targeting")
    return {"pin": pin, "compile_commands": len(commands), "tests": "passed"}


def prepare():
    require(os.uname().machine == "x86_64", "Linux x86-64 required")
    flags = set(re.search(r"^flags\s*:\s*(.*)$", Path("/proc/cpuinfo").read_text(), re.M).group(1).split())
    required = {"avx", "avx2", "fma", "bmi1", "bmi2", "aes", "f16c", "sse4_2", "pclmulqdq"}
    require(required <= flags, "Runner lacks required CPU features: " + str(required - flags))
    require(int(run("gcc", "-dumpversion", capture=True).strip().split(".")[0]) >= 14,
            "GCC 14 or newer required")
    for path in (SOURCE, BOOT, DIST):
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
    archive = WORK / "boot.tar.gz"
    if not archive.exists() or sha256(archive) != META["boot_sha256"]:
        run("curl", "--fail", "--location", "--retry", "4", "--output", archive, META["boot_url"])
    require(sha256(archive) == META["boot_sha256"], "Bootstrap SHA-256 mismatch")
    run("tar", "-xzf", archive, "-C", BOOT, "--strip-components=1")
    run(BOOT / "bin/java", "-version")
    run("git", "init", SOURCE)
    run("git", "remote", "add", "origin", "https://github.com/" + META["source_repository"] + ".git", cwd=SOURCE)
    run("git", "fetch", "--depth=1", "origin", "refs/tags/" + META["tag"], cwd=SOURCE)
    run("git", "checkout", "--detach", "FETCH_HEAD", cwd=SOURCE)
    require(run("git", "rev-parse", "HEAD", cwd=SOURCE, capture=True).strip() == META["source_commit"],
            "Fetched source commit differs from resolved commit")
    zlib_report = build_zlib()
    run("python3", ROOT / "scripts/patch.py", SOURCE)
    patch = run("git", "diff", "--check", cwd=SOURCE, capture=True)
    (DIST / "source.patch").write_text(run("git", "diff", cwd=SOURCE, capture=True))
    # Ship exact corresponding modified source and build scripts, not only a link.
    run("git", "add", "-u", cwd=SOURCE)
    tree = run("git", "write-tree", cwd=SOURCE, capture=True).strip()
    source_tar = WORK / "corresponding-source.tar"
    run("git", "archive", "--format=tar", "--prefix=openjdk/", "-o", source_tar, tree, cwd=SOURCE)
    with tarfile.open(source_tar, "a") as tar:
        for name in ("scripts", "ci", "tests", ".github", "upstream.json", "README.md",
                     "AGENTS.md", "ROADMAP.md", "CHANGELOG.md", "docs", "LICENSE"):
            tar.add(ROOT / name, arcname="build-support/" + name)
        tar.add(ZLIB_SOURCE, arcname="zlib-ng",
                filter=lambda info: None if ".git" in Path(info.name).parts else info)
        tar.add(WORK / "input.json", arcname="build-support/resolved-input.json")
        tar.add(DIST / "source.patch", arcname="build-support/source.patch")
    with source_tar.open("rb") as src, (DIST / (NAME + "-source.tar.gz")).open("wb") as dst:
        with gzip.GzipFile(filename="", mode="wb", fileobj=dst, mtime=0, compresslevel=6) as compressed:
            shutil.copyfileobj(src, compressed)
    source_tar.unlink()
    return tree, zlib_report


def audit(build):
    # OpenJDK ExecuteWithLog writes the exact native commands to .cmdline files.
    commands = [(str(p.relative_to(build)), p.read_text(errors="replace"))
                for p in build.rglob("*.cmdline")]
    def last_flag(command, pattern):
        flags = re.findall(pattern, command)
        return flags[-1] if flags else ""
    def cpu_ok(command):
        return (last_flag(command, r"-march=[\w+.-]+") == "-march=znver3"
                and last_flag(command, r"-mtune=[\w+.-]+") == "-mtune=znver3")
    def o3(command):
        return last_flag(command, r"(?<!\S)-O(?:[0-3sgz]|fast)(?!\S)") == "-O3"
    def compiles(fragment):
        # Assembly is not compiled through the C/C++ LTO pipeline. Audit
        # actual C/C++ translation units, not assembly or PCH generation.
        return [(p, c) for p, c in commands if fragment in p
                and re.search(r"(?:^|\s)-c(?:\s|$)", c)
                and re.search(r"\.(?:c|cc|cpp)(?:[\s'\";]|$)", c)]
    jvm = compiles("libjvm")
    require(jvm, "No HotSpot compile commands captured")
    require(all(cpu_ok(c) and "-flto=auto" in c for p, c in jvm),
            "A HotSpot compile command lacks effective Zen 3 targeting or LTO")
    require(sum(o3(c) for p, c in jvm) >= 0.95 * len(jvm),
            "Unexpected effective HotSpot optimization level")
    links = [(p, c) for p, c in commands if "libjvm" in p and "_run_ld.cmdline" in p]
    require(any(cpu_ok(c) and o3(c) and "-flto=auto" in c and "--gc-sections" in c
                for p, c in links), "HotSpot linker lacks required optimization")
    for library in ("libzip", "libjimage"):
        selected = compiles(library)
        require(selected and any(cpu_ok(c) and o3(c) for p, c in selected),
                "No effective O3 Zen 3 compile command for " + library)
    native_report = {}
    for library in NATIVE_LTO:
        # Exact path segment, so libjava does not accidentally match libjavajpeg.
        units = [(p, c) for p, c in compiles(library) if library in Path(p).parts]
        native_links = [(p, c) for p, c in commands
                        if library in Path(p).parts and "_run_ld.cmdline" in p]
        require(units and all(cpu_ok(c) and "-flto=auto" in c and "-fipa-pta" in c for p, c in units),
                "Missing native LTO/IPA flags for " + library)
        require(any(cpu_ok(c) and o3(c) and "-flto=auto" in c and "-fipa-pta" in c
                    for p, c in native_links), "Missing native LTO linker flags for " + library)
        native_report[library] = {"compile_units": len(units),
                                  "o3_units": sum(o3(c) for p, c in units),
                                  "link_commands": dict(native_links)}
    require(any("zlib-install/lib/libz.a" in c for c in native_report["libzip"]["link_commands"].values()),
            "libzip not linked to the pinned static zlib-ng archive")
    selected = [*jvm, *links, *compiles("libzip"), *compiles("libjimage")]
    report = {"hotspot_compile_commands": len(jvm),
              "hotspot_o3_commands": sum(o3(c) for p, c in jvm),
              "hotspot_non_o3_files": [p for p, c in jvm if not o3(c)],
              "sample_commands": {p: c for p, c in selected[:5] + links},
              "selected_library_commands": {p: c for p, c in compiles("libzip")[:2] + compiles("libjimage")[:2]}}
    report["additional_native_lto"] = native_report
    return report


def build_runtime():
    jobs = min(2, os.cpu_count() or 1)
    args = ["bash", "configure", "--with-conf-name=gg2", "--with-boot-jdk=" + str(BOOT),
            "--with-debug-level=release", "--with-jvm-variants=server", "--with-toolchain-type=gcc",
            "--with-build-user=gg2",
            "--with-extra-cflags=" + CPU, "--with-extra-cxxflags=" + CPU,
            "--with-extra-ldflags=" + CPU,
            "--with-jvm-features=link-time-opt,-opt-size",
            "--enable-linktime-gc", "--with-native-debug-symbols=none", "--with-zlib=system",
            "--with-version-string=" + META["tag"].removeprefix("jdk-") + "-gg2",
            "--with-vendor-name=GG2", "--with-vendor-version-string=GG2-Zen3",
            "--with-jobs=" + str(jobs)]
    if os.environ.get("CCACHE_DIR"):
        args.append("--enable-ccache")
    # OpenJDK derives its default build name from USER or whoami, which
    # may be absent when a container runs as a host numeric UID.
    if not os.environ.get("USER"):
        os.environ["USER"] = "gg2"
    run(*args, cwd=SOURCE)
    started = time.monotonic()
    run("make", "CONF=gg2", "JOBS=" + str(jobs), "LOG=info", "jdk-image", cwd=SOURCE)
    build = SOURCE / "build/gg2"
    report = audit(build)
    report["jdk_build_seconds"] = round(time.monotonic() - started, 2)
    if os.environ.get("CCACHE_DIR"):
        report["ccache_stats"] = run("ccache", "--show-stats", capture=True)
    jdk = build / "images/jdk"
    require((jdk / "bin/jlink").is_file(), "JDK image missing jlink")
    modules = sorted(p.stem for p in (jdk / "jmods").glob("*.jmod") if p.stem not in EXCLUDED)
    require({"java.desktop", "java.instrument", "jdk.unsupported", "jdk.zipfs",
             "jdk.compiler", "jdk.crypto.ec", "jdk.jfr", "jdk.attach"} <= set(modules),
            "Required modules missing from JDK")
    runtime = WORK / NAME
    if runtime.exists():
        shutil.rmtree(runtime)
    run(jdk / "bin/jlink", "--module-path", jdk / "jmods",
        "--add-modules", ",".join(modules), "--no-man-pages", "--no-header-files",
        "--generate-cds-archive", "--output", runtime)
    # Java 25 jlink generates normal and nocoops CDS archives only.
    # Reproduce upstream Images.gmk compact-header variants for this JRE's
    # own module image; do not copy incompatible archives from the JDK.
    for no_coops in (False, True):
        suffix = "_nocoops_coh" if no_coops else "_coh"
        archive = runtime / "lib/server" / ("classes" + suffix + ".jsa")
        flags = ["-Xshare:dump", "-Xms128m", "-Xmx128m", "-XX:+UseG1GC",
                 "-XX:+UseCompactObjectHeaders", "-XX:SharedArchiveFile=" + str(archive)]
        if no_coops:
            flags.append("-XX:-UseCompressedOops")
        run(runtime / "bin/java", *flags)
        require(archive.is_file() and archive.stat().st_size > 0, "Missing compact-header CDS archive")
    for p in (runtime / "bin").iterdir():
        if p.name not in KEPT_COMMANDS and (p.is_file() or p.is_symlink()):
            p.unlink()
    require((runtime / "legal").is_dir(), "Missing license notices")
    zlib_legal = runtime / "legal/gg2.zlib-ng"
    zlib_legal.mkdir()
    shutil.copy2(ZLIB_SOURCE / "LICENSE.md", zlib_legal / "LICENSE.md")
    dynamic = run("readelf", "-d", runtime / "lib/libzip.so", capture=True)
    require(not re.search(r"\(NEEDED\).*\[libz\.so", dynamic),
            "libzip unexpectedly uses a dynamic system zlib")
    require(not (runtime / "bin/javac").exists(), "Compiler executable shipped")
    require((runtime / "lib/server/libjvm.so").is_file(), "Missing server JVM")
    report["runtime_modules"] = run(runtime / "bin/java", "--list-modules", capture=True).splitlines()
    report["configure"] = args
    return jdk, runtime, report


def main():
    tree, zlib_report = prepare()
    jdk, runtime, report = build_runtime()
    report["zlib_ng"] = zlib_report
    run("bash", ROOT / "tests/smoke.sh", jdk, runtime)
    report.update(META)
    report["patched_source_tree"] = tree
    report["gcc"] = run("gcc", "--version", capture=True)
    report["linker"] = run("ld", "--version", capture=True)
    report["java_version"] = run(runtime / "bin/java", "-version", capture=True)
    report["packages"] = run("dpkg-query", "-W", capture=True).splitlines()
    report["runtime_bytes"] = sum(p.stat().st_size for p in runtime.rglob("*") if p.is_file())
    report["validation"] = "CI smoke tests passed; Minecraft and Zen 3 benchmarks not performed"
    (DIST / "build-report.json").write_text(json.dumps(report, indent=2) + "\n")
    archive = DIST / (NAME + "-" + META["release_tag"] + "-linux-x64.tar.gz")
    run("tar", "-czf", archive, "-C", WORK, NAME)
    files = sorted(p for p in DIST.iterdir() if p.is_file())
    (DIST / "SHA256SUMS").write_text("".join(sha256(p) + "  " + p.name + "\n" for p in files))
    print("Validated build artifacts:", DIST)


if __name__ == "__main__":
    main()
