#!/usr/bin/env python3
"""Fail-closed source transformations, deliberately scoped to reviewed code."""
import sys
import re
from pathlib import Path


def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise RuntimeError("Patch context changed: " + str(path) + ": " + old)
    path.write_text(text.replace(old, new, 1))


def promote_library(path, name):
    # The reviewed release declares these libraries LOW (-O2); keep all
    # per-file overrides and library-specific safety flags untouched.
    text = path.read_text()
    marker = "SetupJdkLibrary, " + name + ","
    if text.count(marker) != 1:
        raise RuntimeError("Library context changed: " + name)
    start = text.index(marker)
    end = text.index("))", start)
    block = text[start:end]
    if block.count("OPTIMIZATION := LOW,") != 1:
        raise RuntimeError("Optimization context changed: " + name)
    path.write_text(text[:start] + block.replace("OPTIMIZATION := LOW,", "OPTIMIZATION := HIGH,", 1) + text[end:])


def enable_library_lto(path, name):
    text = path.read_text()
    # Anchor to the entire named SetupJdkLibrary call; closing )) must be
    # a separate makefile line, not an embedded $(call ...) expression.
    pattern = re.compile(r"(?ms)^[$][(]eval [$][(]call SetupJdkLibrary, "
                         + re.escape(name) + r",.*?^\)\)")
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise RuntimeError("Unexpected LTO library context: " + name)
    match = matches[0]
    block = match.group()
    for field in ("CFLAGS_linux", "LDFLAGS_linux"):
        if re.search(r"(?m)^\s*" + field + r"\s*[:?+]?=", block):
            raise RuntimeError("Unexpected existing flags for " + name + ": " + field)
    # C++ inherits OS-specific CFLAGS when no C++ override is set.
    # The five selected libraries have no explicit CXXFLAGS_os overrides.
    if re.search(r"(?m)^\s*CXXFLAGS_\w+\s*[:?+]?=", block):
        raise RuntimeError("Unexpected C++ flag override for " + name)
    flags = "-flto=auto -fuse-linker-plugin -fno-fat-lto-objects -fipa-pta"
    block = block[:-2] + "    CFLAGS_linux := " + flags + ", \\\n" + \
        "    LDFLAGS_linux := -O3 -flto=auto -fuse-linker-plugin -fipa-pta, \\\n))"
    path.write_text(text[:match.start()] + block + text[match.end():])


def main(root):
    flags = root / "make/autoconf/flags-cflags.m4"
    for expected in ('C_O_FLAG_HIGHEST_JVM="-O3"', 'C_O_FLAG_HI="-O3"'):
        if expected not in flags.read_text():
            raise RuntimeError("GCC release optimization defaults changed: " + expected)
    lto = (root / "make/hotspot/lib/JvmFeatures.gmk").read_text()
    for expected in ("JVM_OPTIMIZATION := HIGHEST_JVM", "-flto=auto", "-fno-fat-lto-objects"):
        if expected not in lto:
            raise RuntimeError("HotSpot LTO implementation changed: " + expected)
    core = root / "make/modules/java.base/lib/CoreLibraries.gmk"
    promote_library(core, "BUILD_LIBZIP")
    promote_library(core, "BUILD_LIBJIMAGE")
    base_libs = root / "make/modules/java.base/Lib.gmk"
    promote_library(base_libs, "BUILD_LIBNET")
    for name in ("BUILD_LIBJAVA", "BUILD_LIBZIP", "BUILD_LIBJIMAGE"):
        enable_library_lto(core, name)
    for name in ("BUILD_LIBNET", "BUILD_LIBNIO"):
        enable_library_lto(base_libs, name)
    # Use a private PIC static zlib-ng archive with the compatible headers.
    # OpenJDK still uses its normal external-zlib build path.
    bundled = root / "make/autoconf/lib-bundled.m4"
    replace_once(bundled, '    LIBZ_LIBS="-lz"',
                 '    LIBZ_CFLAGS="-I$TOPDIR/../zlib-install/include"\n'
                 '    LIBZ_LIBS="-Wl,--exclude-libs,libz.a $TOPDIR/../zlib-install/lib/libz.a"')
    log = root / "src/hotspot/share/logging/logConfiguration.cpp"
    replace_once(log, '_outputs[0]->set_config_string("all=warning");',
                 '_outputs[0]->set_config_string("all=off");')
    replace_once(log,
                 "// Set the default output to warning and error level for all new tagsets.",
                 "// GG2: unified logging is opt-in; explicit -Xlog remains supported.")
    replace_once(log, "ts->set_output_level(StdoutLog, LogLevel::Default);",
                 "ts->set_output_level(StdoutLog, LogLevel::Off);")
    print("Applied R2 native O3/LTO/IPA, private zlib-ng and opt-in unified logging patches.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
