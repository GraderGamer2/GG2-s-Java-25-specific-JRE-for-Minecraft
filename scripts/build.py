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
from vector_math import audit_binary as audit_vector_math
from native_policy import (ADVANCED, COMMON, SECTIONS, REQUIRED_LIBRARIES, OPTIONAL_LIBRARIES,
                           ASSEMBLY_LIBRARIES, BUILD_ONLY, RETAINED_EXECUTABLES, NO_SECTION_GC,
                           LINK_OPT_EXCEPTIONS, SEMANTIC_FLAGS)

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
RELEASE_INCREMENTAL_LTO = os.environ.get("GITHUB_ACTIONS") == "true"
O2_EXPERIMENT = os.environ.get("GG2_EXPERIMENTAL_NATIVE_O2") == "1"
RELR = "-Wl,-z,pack-relative-relocs"
HOTSPOT_EXTRA = ADVANCED
CACHE = ROOT / ".cache"
JDK_CACHE = CACHE / "compiled-jdk"
CC = os.environ.get("CC", "gcc")
CXX = os.environ.get("CXX", "g++")
CPU = "-march=znver3 -mtune=znver3"
NAME = "gg2-java25-zen3-minecraft"
# Keep dynamically loaded runtime APIs and the compiler API, not developer tools.
EXCLUDED = {"jdk.javadoc", "jdk.jlink", "jdk.jpackage", "jdk.jshell",
            "jdk.jdeps", "jdk.jconsole", "jdk.editpad", "jdk.internal.ed",
            "jdk.jstatd", "jdk.hotspot.agent", "jdk.localedata",
            "jdk.graal.compiler", "jdk.graal.compiler.management"}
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


def cached_checkout(repository, tag, commit, destination, cache_name):
    bare = CACHE / "source" / (cache_name + ".git")
    bare.parent.mkdir(parents=True, exist_ok=True)
    if not (bare / "HEAD").exists():
        run("git", "init", "--bare", bare)
    exists = subprocess.run(["git", "-C", str(bare), "cat-file", "-e", commit + "^{commit}"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not exists:
        run("git", "fetch", "--depth=1", "https://github.com/" + repository + ".git",
            "refs/tags/" + tag, cwd=bare)
        require(run("git", "rev-parse", "FETCH_HEAD^{commit}", cwd=bare, capture=True).strip() == commit,
                "Source tag does not resolve to pinned commit")
        run("git", "update-ref", "refs/heads/pinned-" + commit, commit, cwd=bare)
    run("git", "fsck", "--full", "--no-reflogs", cwd=bare)
    # Fetch into an independent shallow repository so the shallow boundary
    # is preserved; shared alternates alone do not preserve shallow metadata.
    run("git", "init", destination)
    run("git", "fetch", "--depth=1", bare, commit, cwd=destination)
    run("git", "checkout", "--detach", "FETCH_HEAD", cwd=destination)
    require(run("git", "rev-parse", "HEAD", cwd=destination, capture=True).strip() == commit,
            "Cached source checkout mismatch")


def build_zlib():
    pin = LOCK["zlib_ng"]
    for path in (ZLIB_SOURCE, ZLIB_BUILD, ZLIB_INSTALL):
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
    cached_checkout(pin["repository"], pin["tag"], pin["commit"], ZLIB_SOURCE, "zlib-ng")
    run("cmake", "-S", ZLIB_SOURCE, "-B", ZLIB_BUILD,
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=" + CC,
        "-DCMAKE_CXX_COMPILER=" + CXX, "-DCMAKE_INSTALL_PREFIX=" + str(ZLIB_INSTALL),
        "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_POSITION_INDEPENDENT_CODE=ON",
        # CMake upstream disables IPO with runtime dispatch. Explicitly enable
        # LTO on generic code without removing per-ISA -fno-lto safeguards.
        "-DCMAKE_C_FLAGS=-O3 " + CPU + " -fno-plt " + " ".join(COMMON + SECTIONS) + " -ffat-lto-objects",
        "-DCMAKE_C_FLAGS_RELEASE=-O3 -DNDEBUG",
        "-DCMAKE_EXE_LINKER_FLAGS=" + " ".join(COMMON + SECTIONS) + " -fno-plt " + RELR,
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
    zunits = [entry for entry in entries
              if "CMakeFiles/zlib-ng.dir/" in entry.get("command", " ".join(entry.get("arguments", [])))]
    require(zunits, "No zlib-ng library compile units")
    def lto_enabled(entry):
        command = entry.get("command", " ".join(entry.get("arguments", [])))
        flags = re.findall(r"(?<!\S)(?:-flto(?:=[^\s]+)?|-fno-lto)(?!\S)", command)
        return bool(flags and flags[-1].startswith("-flto"))
    enabled = [entry for entry in zunits if lto_enabled(entry)]
    require(enabled, "No effective zlib-ng LTO compile units")
    require(all(all(flag in entry.get("command", " ".join(entry.get("arguments", [])))
                    for flag in ADVANCED + SECTIONS) for entry in enabled),
            "Generic zlib-ng lacks centralized optimization flags")
    require(all("-fno-plt" in entry.get("command", " ".join(entry.get("arguments", [])))
                for entry in zunits), "zlib-ng missing native no-PLT flags")
    # Ensure archive actually contains GCC LTO sections, not only requested flags.
    sections = run("readelf", "-SW", ZLIB_INSTALL / "lib/libz.a", capture=True)
    require(".gnu.lto_" in sections, "zlib-ng archive missing LTO intermediate code")
    return {"pin": pin, "compile_commands": len(commands), "lto_units": len(enabled),
            "library_units": len(zunits), "non_lto_files": [e["file"] for e in zunits if not lto_enabled(e)],
            "tests": "passed"}


def prepare():
    require(os.uname().machine == "x86_64", "Linux x86-64 required")
    flags = set(re.search(r"^flags\s*:\s*(.*)$", Path("/proc/cpuinfo").read_text(), re.M).group(1).split())
    required = {"avx", "avx2", "fma", "bmi1", "bmi2", "aes", "f16c", "sse4_2", "pclmulqdq"}
    require(required <= flags, "Runner lacks required CPU features: " + str(required - flags))
    require(int(run(CC, "-dumpversion", capture=True).strip().split(".")[0]) >= 14,
            "GCC 14 or newer required")
    if os.environ.get("GITHUB_ACTIONS"):
        expected = LOCK["release_compiler"]["version"]
        require(run(CC, "-dumpfullversion", capture=True).strip() == expected
                and run(CXX, "-dumpfullversion", capture=True).strip() == expected,
                "Release requires exact GCC/G++ " + expected + "; no fallback")
        require((ROOT / "ci/gcc16.sha512").read_text().split()[0] == LOCK["release_compiler"]["sha512"],
                "Compiler archive lock mismatch")
        require(Path(shutil.which(CC) or "").resolve() == Path("/opt/gg2-gcc/bin/gcc").resolve()
                and Path(shutil.which(CXX) or "").resolve() == Path("/opt/gg2-gcc/bin/g++").resolve(),
                "Unexpected release compiler path")
    require(not (O2_EXPERIMENT and os.environ.get("GITHUB_ACTIONS")), "O2 trial is local only")
    for path in (SOURCE, BOOT, DIST):
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
    # Fail before compiling OpenJDK if the target loader/toolchain cannot
    # produce and run a packed-relocation binary.
    probe_src = WORK / "relr-probe.c"
    probe_bin = WORK / "relr-probe"
    probe_src.write_text("static int x=42; int *volatile p=&x; int main(void){return *p!=42;}\n")
    run(CC, "-O2", "-fPIE", "-pie", "-fno-plt", RELR, probe_src, "-o", probe_bin)
    require("(RELR)" in run("readelf", "-d", probe_bin, capture=True), "RELR preflight missing DT_RELR")
    run(probe_bin)
    archive = WORK / "boot.tar.gz"
    if not archive.exists() or sha256(archive) != META["boot_sha256"]:
        run("curl", "--fail", "--location", "--retry", "4", "--output", archive, META["boot_url"])
    require(sha256(archive) == META["boot_sha256"], "Bootstrap SHA-256 mismatch")
    run("tar", "-xzf", archive, "-C", BOOT, "--strip-components=1")
    run(BOOT / "bin/java", "-version")
    cached_checkout(META["source_repository"], META["tag"], META["source_commit"], SOURCE, "openjdk")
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
    def opt(command, expected):
        return last_flag(command, r"(?<!\S)-O(?:[0-3sgz]|fast)(?!\S)") == expected
    def o3(command):
        return opt(command, "-O3")
    def target_opt(command):
        return opt(command, "-O2" if O2_EXPERIMENT else "-O3")
    def compiles(fragment):
        # Assembly is not compiled through the C/C++ LTO pipeline. Audit
        # actual C/C++ translation units, not assembly or PCH generation.
        return [(p, c) for p, c in commands if fragment in p
                and re.search(r"(?:^|\s)-c(?:\s|$)", c)
                and re.search(r"\.(?:c|cc|cpp)(?:[\s'\";]|$)", c)]
    jvm = compiles("libjvm")
    require(jvm, "No HotSpot compile commands captured")
    if os.environ.get("GITHUB_ACTIONS"):
        require(all("/opt/gg2-gcc/bin/" in command for _, command in jvm),
                "HotSpot compile did not use GCC 16")
    require(all(cpu_ok(c) and "-flto=auto" in c for p, c in jvm),
            "A HotSpot compile command lacks effective Zen 3 targeting or LTO")
    require(all(all(flag in c for flag in (*HOTSPOT_EXTRA, "-fno-plt")) for p, c in jvm),
            "HotSpot advanced compile flags missing")
    require(sum(target_opt(c) for p, c in jvm) >= 0.95 * len(jvm),
            "Unexpected effective HotSpot optimization level")
    links = [(p, c) for p, c in commands if "libjvm" in p and "_run_ld.cmdline" in p]
    require(any(cpu_ok(c) and target_opt(c) and "-flto=auto" in c and "--gc-sections" in c
                and all(flag in c for flag in (*HOTSPOT_EXTRA, "-fno-plt", RELR)) for p, c in links), "HotSpot linker lacks required optimization")
    for library in ("libzip", "libjimage"):
        selected = compiles(library)
        require(selected and any(cpu_ok(c) and target_opt(c) for p, c in selected),
                "No effective O3 Zen 3 compile command for " + library)
    # Discover compiled JDK libraries from their exact native object paths,
    # not a hand-maintained optimization whitelist. Baseline names guard
    # against missing audit data, and packaged ELF coverage is checked below.
    discovered = set()
    for path, command in compiles(""):
        parts = Path(path).parts
        if len(parts) >= 4 and parts[:2] == ("support", "native") and parts[3].startswith("lib"):
            discovered.add(parts[3])
    discovered -= {"libjvm", *BUILD_ONLY, *ASSEMBLY_LIBRARIES}
    native_report = {}
    for library in sorted(REQUIRED_LIBRARIES | OPTIONAL_LIBRARIES | discovered | RETAINED_EXECUTABLES):
        units = [(p, c) for p, c in compiles(library) if library in Path(p).parts]
        native_links = [(p, c) for p, c in commands
                        if library in Path(p).parts and "_run_ld.cmdline" in p]
        if library in OPTIONAL_LIBRARIES and not units and not native_links:
            native_report[library] = {"status": "not built by upstream configuration"}
            continue
        if library == "libsimdsort":
            avx512 = [(p, c) for p, c in units if "avx512-linux-qsort.cpp" in c]
            require(len(avx512) == 1 and last_flag(avx512[0][1],
                    r"(?<!\S)(?:-flto(?:=[^\s]+)?|-fno-lto)(?!\S)") == "-fno-lto",
                    "SIMD sort AVX512 translation unit must stay outside LTO")
            require(all(cpu_ok(c) for _, c in avx512), "Unexpected SIMD base ISA")
            units = [(p, c) for p, c in units if "avx512-linux-qsort.cpp" not in c]
            require(len(units) == 1 and "avx2-linux-qsort.cpp" in units[0][1],
                    "Unexpected SIMD-sort source layout")
        required_flags = [*COMMON, "-fno-plt"]
        if library not in NO_SECTION_GC:
            required_flags.extend(SECTIONS)
        if library in SEMANTIC_FLAGS:
            required_flags.append(SEMANTIC_FLAGS[library])
        require(units and all(cpu_ok(c) and all(flag in c for flag in required_flags)
                              and last_flag(c, r"(?<!\S)(?:-flto(?:=[^\s]+)?|-fno-lto)(?!\S)") == "-flto=auto"
                              and "-fno-fat-lto-objects" in c for p, c in units),
                "Missing effective native optimization flags for " + library)
        if os.environ.get("GITHUB_ACTIONS"):
            require(all("/opt/gg2-gcc/bin/" in c for p, c in units),
                    "Native target not compiled with GCC 16: " + library)
        expected_opt = LINK_OPT_EXCEPTIONS.get(library, "-O2" if O2_EXPERIMENT else "-O3")
        link_flags = [*required_flags, RELR]
        if library not in NO_SECTION_GC:
            link_flags.append("--gc-sections")
        if RELEASE_INCREMENTAL_LTO:
            link_flags += ["-flto-incremental=", "-flto-partition=cache",
                           "-flto-incremental-cache-size=1024"]
        require(native_links and all(cpu_ok(c) and opt(c, expected_opt)
                    and all(flag in c for flag in link_flags)
                    for p, c in native_links), "Missing native linker policy for " + library)
        if library == "libsyslookup":
            require(all("--no-as-needed" in c for _, c in native_links),
                    "syslookup lost dependency retention")
        if library in NO_SECTION_GC:
            require(all(last_flag(c, r"--(?:no-)?gc-sections\b") == "--no-gc-sections"
                        for _, c in native_links), "Section GC exception not effective: " + library)
        if library == "libjsig":
            require(all(last_flag(c, r"-f(?:no-)?semantic-interposition\b") == "-fsemantic-interposition"
                        for _, c in (*units, *native_links)), "Unsafe signal interposer flags")
        native_report[library] = {"compile_units": len(units), "expected_link_opt": expected_opt,
                                  "o3_units": sum(o3(c) for p, c in units),
                                  "compile_level_deviations": {
                                      p: last_flag(c, r"(?<!\S)-O(?:[0-3sgz]|fast)(?!\S)")
                                      for p, c in units if not opt(c, expected_opt)},
                                  "link_commands": dict(native_links)}
    assembly_report = {}
    for library, reason in ASSEMBLY_LIBRARIES.items():
        asm = [(p, c) for p, c in commands if library in Path(p).parts
               and re.search(r"\.(?:S|s)(?:[\s'\";]|$)", c)
               and "_run_ld.cmdline" not in p]
        require(asm and not compiles(library), "Assembly-only library layout changed: " + library)
        assembly_report[library] = {"assembly_commands": len(asm), "reason": reason}
    require(any("zlib-install/lib/libz.a" in c for c in native_report["libzip"]["link_commands"].values()),
            "libzip not linked to the pinned static zlib-ng archive")
    selected = [*jvm, *links, *compiles("libzip"), *compiles("libjimage")]
    report = {"hotspot_compile_commands": len(jvm),
              "hotspot_o3_commands": sum(o3(c) for p, c in jvm),
              "hotspot_non_o3_files": [p for p, c in jvm if not o3(c)],
              "sample_commands": {p: c for p, c in selected[:5] + links},
              "selected_library_commands": {p: c for p, c in compiles("libzip")[:2] + compiles("libjimage")[:2]}}
    report["additional_native_lto"] = native_report
    report["assembly_only_libraries"] = assembly_report
    report["native_policy"] = {"common": list(COMMON), "sections": list(SECTIONS),
                               "link_opt_exceptions": LINK_OPT_EXCEPTIONS,
                               "no_section_gc": sorted(NO_SECTION_GC),
                               "semantic_flags": SEMANTIC_FLAGS,
                               "excluded_build_only": sorted(BUILD_ONLY)}
    report["native_opt_experiment"] = "O2" if O2_EXPERIMENT else "O3"
    coverage = {}
    for path, command in compiles(""):
        parts = Path(path).parts
        key = next((x for x in reversed(parts[:-1]) if x.startswith("lib")), None)
        if key is None:
            key = "/".join(parts[:3])
        row = coverage.setdefault(key, {"units": 0, "zen3": 0, "lto": 0,
                                         "gcc16_path": 0, "levels": {}})
        row["units"] += 1
        row["zen3"] += int(cpu_ok(command))
        row["lto"] += int("-flto=auto" in command and "-fno-lto" not in command)
        row["gcc16_path"] += int("/opt/gg2-gcc/bin/" in command)
        level = last_flag(command, r"(?<!\S)-O(?:[0-3sgz]|fast)(?!\S)") or "unspecified"
        row["levels"][level] = row["levels"].get(level, 0) + 1
    report["native_compile_coverage"] = coverage
    if RELEASE_INCREMENTAL_LTO:
        require(all("-flto-incremental=" in command and "-flto-partition=cache" in command
                    and "-flto-incremental-cache-size=1024" in command for _, command in links),
                "HotSpot incremental LTO link flags missing")
    report["release_incremental_lto"] = RELEASE_INCREMENTAL_LTO
    return report


def cache_identity(tree):
    image_id = os.environ.get("GG2_TOOLCHAIN_IMAGE_ID", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        return None
    inputs = {"image_id": image_id, "tree": tree, "meta": META,
              "lock": LOCK, "compiler": run(CC, "--version", capture=True),
              "cxx": run(CXX, "--version", capture=True),
              "build_script": sha256(Path(__file__)),
              "patch_script": sha256(ROOT / "scripts/patch.py"),
              "native_policy": sha256(ROOT / "scripts/native_policy.py"),
              "vector_math": sha256(ROOT / "scripts/vector_math.py")}
    if any(os.environ.get(name) == "1" for name in (
            "GG2_EXPERIMENTAL_INCREMENTAL_LTO", "GG2_EXPERIMENTAL_NATIVE_O2",
            "GG2_EXPERIMENTAL_TIER1", "GG2_EXPERIMENTAL_MINIMAL_DEBUG")):
        return None
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def restore_jdk(jdk, identity):
    if identity is None:
        return None
    manifest = JDK_CACHE / "manifest.json"
    archive = JDK_CACHE / "jdk.tar.gz"
    if not manifest.is_file() or not archive.is_file():
        return None
    try:
        record = json.loads(manifest.read_text())
        if record["identity"] != identity or sha256(archive) != record["sha256"]:
            return None
        jdk.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(jdk, filter="data")
        require((jdk / "bin/jlink").is_file(), "Cached JDK missing jlink")
        run(jdk / "bin/java", "-version")
        report = record["audit"]
        report["compiled_jdk_cache_hit"] = True
        return report
    except (OSError, ValueError, KeyError, tarfile.TarError, RuntimeError,
            subprocess.CalledProcessError):
        shutil.rmtree(jdk, ignore_errors=True)
        return None


def store_jdk(jdk, identity, report):
    if identity is None:
        return
    JDK_CACHE.mkdir(parents=True, exist_ok=True)
    archive = JDK_CACHE / "jdk.tar.gz"
    run("tar", "-czf", archive, "-C", jdk, ".")
    (JDK_CACHE / "manifest.json").write_text(json.dumps({
        "identity": identity, "sha256": sha256(archive), "audit": report
    }, indent=2) + "\n")


def build_runtime(tree):
    jobs = min(2, os.cpu_count() or 1)
    args = ["bash", "configure", "--with-conf-name=gg2", "--with-boot-jdk=" + str(BOOT),
            "--with-debug-level=release", "--with-jvm-variants=server", "--with-toolchain-type=gcc",
            "--with-build-user=gg2", "--with-stdc++lib=static",
            "--with-extra-cflags=" + CPU + " -fno-plt", "--with-extra-cxxflags=" + CPU + " -fno-plt",
            "--with-extra-ldflags=" + CPU + " -fno-plt " + RELR,
            "--with-jvm-features=link-time-opt,-opt-size",
            "--enable-linktime-gc", "--with-native-debug-symbols=none", "--with-zlib=system",
            "--with-version-string=" + META["tag"].removeprefix("jdk-") + "-gg2",
            "--with-vendor-name=GG2", "--with-vendor-version-string=GG2-Zen3",
            "--with-jobs=" + str(jobs)]
    if os.environ.get("GITHUB_ACTIONS"):
        args += ["--with-toolchain-path=/opt/gg2-gcc/bin", "--disable-warnings-as-errors"]
    if os.environ.get("CCACHE_DIR"):
        args.append("--enable-ccache")
    if os.environ.get("GG2_EXPERIMENTAL_TIER1") == "1":
        require(not os.environ.get("GITHUB_ACTIONS"), "Full tier1 trial is local only")
        jtreg = json.loads((WORK / "jtreg-preflight.json").read_text())["jar"]
        args.append("--with-jtreg=" + str(Path(jtreg).parent.parent))
    # GCC 16 release links use a bounded incremental LTO cache. A locally
    # selected GCC 15+ can also opt in; never use incompatible compiler IR.
    if RELEASE_INCREMENTAL_LTO or os.environ.get("GG2_EXPERIMENTAL_INCREMENTAL_LTO") == "1":
        require(int(run(CC, "-dumpversion", capture=True).strip().split(".")[0]) >= 15,
                "Incremental LTO requires GCC 15+")
        incremental = CACHE / "incremental-lto"
        incremental.mkdir(parents=True, exist_ok=True)
        args = [a + " -flto-incremental=" + str(incremental)
                + " -flto-partition=cache -flto-incremental-cache-size=1024"
                if a.startswith("--with-extra-ldflags=") else a for a in args]
    # OpenJDK derives its default build name from USER or whoami, which
    # may be absent when a container runs as a host numeric UID.
    if not os.environ.get("USER"):
        os.environ["USER"] = "gg2"
    build = SOURCE / "build/gg2"
    jdk = build / "images/jdk"
    identity = cache_identity(tree)
    report = restore_jdk(jdk, identity)
    if report is None:
        run(*args, cwd=SOURCE)
        started = time.monotonic()
        run("make", "CONF=gg2", "JOBS=" + str(jobs), "LOG=info", "jdk-image", cwd=SOURCE)
        report = audit(build)
        report["jdk_build_seconds"] = round(time.monotonic() - started, 2)
        report["compiled_jdk_cache_hit"] = False
        if os.environ.get("CCACHE_DIR"):
            report["ccache_stats"] = run("ccache", "--show-stats", capture=True)
    report["compiled_jdk_identity"] = identity
    require((jdk / "bin/jlink").is_file(), "JDK image missing jlink")
    excluded = set(EXCLUDED)
    if os.environ.get("GG2_EXPERIMENTAL_MINIMAL_DEBUG") == "1":
        require(not os.environ.get("GITHUB_ACTIONS"), "Debug module pruning is local only")
        excluded.update(("jdk.jdi", "jdk.jdwp.agent", "jdk.internal.le", "jdk.internal.opt"))
    modules = sorted(p.stem for p in (jdk / "jmods").glob("*.jmod") if p.stem not in excluded)
    require({"java.desktop", "java.instrument", "jdk.unsupported", "jdk.zipfs",
             "jdk.compiler", "jdk.crypto.ec", "jdk.jfr", "jdk.attach"} <= set(modules),
            "Required modules missing from JDK")
    runtime = WORK / NAME
    if runtime.exists():
        shutil.rmtree(runtime)
    compression = os.environ.get("GG2_EXPERIMENTAL_JLINK_COMPRESSION", "")
    require(compression in ("", "zip-0", "zip-1", "zip-6", "zip-9"),
            "Unsupported experimental jlink compression")
    require(not compression or not os.environ.get("GITHUB_ACTIONS"),
            "Experimental image compression is local only")
    run(jdk / "bin/jlink", "--module-path", jdk / "jmods",
        "--add-modules", ",".join(modules), "--no-man-pages", "--no-header-files",
        *(["--compress=" + compression] if compression else []),
        "--generate-cds-archive", "--output", runtime)
    report["jlink_compression"] = compression or "upstream default"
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
    # Record RELR presence and size per shipped ELF; require it in the large JVM.
    elf_report = {}
    for path in sorted(runtime.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                continue
        tags = run("readelf", "-d", path, capture=True)
        sizes = re.findall(r"\(RELRSZ\)\s+(\d+)", tags)
        elf_report[str(path.relative_to(runtime))] = {"bytes": path.stat().st_size,
                                                       "relr": "(RELR)" in tags,
                                                       "relr_bytes": int(sizes[0]) if sizes else 0}
    require(elf_report.get("lib/server/libjvm.so", {}).get("relr"),
            "Pack-relative-relocs did not produce DT_RELR in HotSpot")
    report["elf_relocations"] = elf_report
    # Every shipped shared library/retained launcher must have actual audited
    # compile/link coverage or a specific assembly-only exception. Fail closed
    # on a newly shipped binary rather than silently losing optimization.
    coverage_by_binary = {}
    for relative in elf_report:
        name = Path(relative).name
        if name == "libjvm.so":
            coverage_by_binary[relative] = "HotSpot audited"
        elif name.endswith(".so"):
            library = name.removesuffix(".so")
            if library in ASSEMBLY_LIBRARIES:
                require(library in report["assembly_only_libraries"], "Missing assembly audit: " + library)
                coverage_by_binary[relative] = "assembly; targeted l9 entry alignment, upstream arithmetic preserved"
            else:
                require(report["additional_native_lto"].get(library, {}).get("compile_units", 0) > 0,
                        "Unaudited shipped native library: " + relative)
                coverage_by_binary[relative] = "central native policy audited"
        elif relative.startswith("bin/") or name in RETAINED_EXECUTABLES:
            require(report["additional_native_lto"].get(name, {}).get("compile_units", 0) > 0,
                    "Unaudited shipped launcher: " + relative)
            coverage_by_binary[relative] = "central native policy audited"
        else:
            raise RuntimeError("Unclassified shipped ELF: " + relative)
    report["shipped_native_policy_coverage"] = coverage_by_binary
    report["svml_entry_alignment"] = audit_vector_math(runtime / "lib/libjsvml.so")
    # Explicitly preserve dynamic API roots for the special libraries.
    jsig = run("nm", "-D", "--defined-only", runtime / "lib/libjsig.so", capture=True)
    for symbol in ("signal", "sigset", "sigaction", "JVM_begin_signal_setting",
                   "JVM_end_signal_setting", "JVM_get_signal_action"):
        require(any(line.split()[-1].split("@")[0] == symbol
                    for line in jsig.splitlines() if line.split()), "Lost libjsig export: " + symbol)
    syslookup = run("readelf", "-d", runtime / "lib/libsyslookup.so", capture=True)
    require("libm.so.6" in syslookup, "syslookup lost native math dependency")
    # Resolve versioned symbols against Debian 13 rather than private GCC.
    env = os.environ.copy()
    env.pop("LD_PRELOAD", None)
    env.pop("LD_AUDIT", None)
    env["LD_LIBRARY_PATH"] = str(runtime / "lib/server") + ":" + str(runtime / "lib")
    dependency_report = {}
    for relative in elf_report:
        path = runtime / relative
        dynamic_tags = run("readelf", "-d", path, capture=True)
        if "(NEEDED)" not in dynamic_tags:
            continue
        output = subprocess.run(["/usr/bin/ldd", "-v", str(path)], env=env, check=True,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
        require("not found" not in output and "/opt/gg2-gcc/" not in output,
                "Missing Debian 13 dependency or compiler-prefix dependency: " + relative + "\n" + output)
        require("/opt/gg2-gcc/" not in dynamic_tags, "Private compiler path in runtime ELF: " + relative)
        dependency_report[relative] = output
    report["debian_loader_audit"] = {"elfs": len(dependency_report), "status": "passed"}
    (DIST / "native-dependencies.json").write_text(json.dumps(dependency_report, indent=2) + "\n")
    if os.environ.get("GITHUB_ACTIONS"):
        gcc_legal = runtime / "legal/gg2.gcc-runtime"
        shutil.copytree(Path("/opt/gg2-gcc/share/gg2-provenance"), gcc_legal)
        (gcc_legal / "source.json").write_text(json.dumps(LOCK["release_compiler"], indent=2) + "\n")
    report["minimal_debug_experiment"] = excluded != EXCLUDED
    report["requested_excluded_modules"] = sorted(excluded)
    report["excluded_modules_reintroduced_by_dependencies"] = sorted(
        excluded.intersection(entry.split("@", 1)[0] for entry in report["runtime_modules"]))
    report["configure"] = args
    return jdk, runtime, report, identity


def main():
    tree, zlib_report = prepare()
    # Check the external regression harness with the verified bootstrap JDK
    # before spending time compiling OpenJDK.
    run("python3", ROOT / "scripts/regression.py", "--prepare", BOOT, WORK)
    jdk, runtime, report, identity = build_runtime(tree)
    report["zlib_ng"] = zlib_report
    run("bash", ROOT / "tests/smoke.sh", jdk, runtime)
    run("python3", ROOT / "scripts/c2-scheduler-check.py", jdk, runtime, DIST / "c2-scheduler-report.json")
    report["c2_scheduler"] = json.loads((DIST / "c2-scheduler-report.json").read_text())
    if os.environ.get("GG2_EXPERIMENTAL_MINIMAL_DEBUG") != "1":
        run("python3", ROOT / "scripts/abi-audit.py", runtime, WORK, DIST / "abi-report.json")
    # Only compiler-audited, smoke-tested images enter this cache. A later
    # regression failure never publishes a release; all gates rerun on reuse.
    if not report["compiled_jdk_cache_hit"]:
        store_jdk(jdk, identity, report)
    run("python3", ROOT / "scripts/regression.py", SOURCE, jdk, WORK)
    if os.environ.get("GG2_EXPERIMENTAL_TIER1") == "1":
        require(not report["compiled_jdk_cache_hit"], "Tier1 requires a local configured build")
        run("make", "CONF=gg2", "JOBS=2", "test", "TEST=tier1", "JTREG=JOBS=2", cwd=SOURCE)
        report["local_tier1"] = "passed"
    report.update(META)
    report["patched_source_tree"] = tree
    report["gcc"] = run(CC, "--version", capture=True)
    report["gcc_source"] = LOCK["release_compiler"] if os.environ.get("GITHUB_ACTIONS") else None
    report["gcc_configuration"] = run(CC, "-v", capture=True)
    report["gcc_target_options"] = run(CC, "-march=znver3", "-mtune=znver3",
                                      "-Q", "--help=target", capture=True)
    report["gcc_o3_options"] = run(CC, "-O3", "-march=znver3", "-mtune=znver3",
                                  "-Q", "--help=optimizers", capture=True)
    incremental = CACHE / "incremental-lto"
    if incremental.is_dir():
        report["incremental_lto_cache_bytes"] = sum(p.stat().st_size for p in incremental.rglob("*")
                                                    if p.is_file())
    run("python3", ROOT / "scripts/source-inventory.py", SOURCE, DIST / "source-inventory.json")
    report["g++"] = run(CXX, "--version", capture=True)
    report["jtreg"] = json.loads((WORK / "jtreg-result.json").read_text())
    report["linker"] = run("ld", "--version", capture=True)
    report["java_version"] = run(runtime / "bin/java", "-version", capture=True)
    report["packages"] = run("dpkg-query", "-W", capture=True).splitlines()
    report["runtime_bytes"] = sum(p.stat().st_size for p in runtime.rglob("*") if p.is_file())
    report["validation"] = "CI smoke and targeted jtreg tests passed; Minecraft and Zen 3 benchmarks not performed"
    (DIST / "build-report.json").write_text(json.dumps(report, indent=2) + "\n")
    archive = DIST / (NAME + "-" + META["release_tag"] + "-linux-x64.tar.gz")
    run("tar", "-czf", archive, "-C", WORK, NAME)
    files = sorted(p for p in DIST.iterdir() if p.is_file())
    (DIST / "SHA256SUMS").write_text("".join(sha256(p) + "  " + p.name + "\n" for p in files))
    print("Validated build artifacts:", DIST)


if __name__ == "__main__":
    main()
