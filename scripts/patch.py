#!/usr/bin/env python3
"""Fail-closed source transformations, deliberately scoped to reviewed code."""
import sys
import os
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


def enable_library_lto(path, name, extra="", explicit_cxx=False, ipa=True, link_opt="-O3"):
    text = path.read_text()
    # Anchor to the entire named SetupJdkLibrary call; closing )) must be
    # a separate makefile line, not an embedded $(call ...) expression.
    pattern = re.compile(r"(?ms)^([ \t]*)[$][(]eval [$][(]call SetupJdkLibrary, "
                         + re.escape(name) + r",.*?^\1\)\)")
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
    if re.search(r"(?m)^\s*CXXFLAGS_linux\s*[:?+]?=", block):
        raise RuntimeError("Unexpected C++ Linux flags for " + name)
    if not explicit_cxx and re.search(r"(?m)^\s*CXXFLAGS_\w+\s*[:?+]?=", block):
        raise RuntimeError("Unexpected C++ flag override for " + name)
    common = "-flto=auto -fuse-linker-plugin" + (" -fipa-pta" if ipa else "")
    if extra:
        common += " " + extra
    flags = common + " -fno-fat-lto-objects"
    indent = match.group(1)
    field_indent = indent + "    "
    block = block[:-(len(indent) + 2)] + field_indent + "CFLAGS_linux := " + flags + ", \\\n"
    if explicit_cxx:
        block += field_indent + "CXXFLAGS_linux := " + flags + ", \\\n"
    block += field_indent + "LDFLAGS_linux := " + link_opt + " " + common + ", \\\n" + indent + "))"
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
    for name in ("BUILD_LIBJAVA", "BUILD_LIBZIP", "BUILD_LIBJIMAGE", "BUILD_LIBVERIFY", "BUILD_LIBJLI"):
        enable_library_lto(core, name, extra="-fno-semantic-interposition" if name == "BUILD_LIBJIMAGE" else "")
    for name in ("BUILD_LIBNET", "BUILD_LIBNIO"):
        enable_library_lto(base_libs, name)
    awt = root / "make/modules/java.desktop/lib/AwtLibraries.gmk"
    fonts = root / "make/modules/java.desktop/lib/ClientLibraries.gmk"
    enable_library_lto(awt, "BUILD_LIBAWT")
    enable_library_lto(fonts, "BUILD_LIBFONTMANAGER", explicit_cxx=True)
    # Keep upstream LOW for XAWT and headless, SIZE for splashscreen.
    # LTO must not silently change those library-level optimization choices.
    for name in ("BUILD_LIBAWT_HEADLESS", "BUILD_LIBAWT_XAWT"):
        enable_library_lto(awt, name, link_opt="-O2")
    for name in ("BUILD_LIBJAVAJPEG", "BUILD_LIBLCMS"):
        enable_library_lto(fonts, name)
    enable_library_lto(fonts, "BUILD_LIBSPLASHSCREEN", explicit_cxx=True, link_opt="-Os")
    # Preserve upstream optimization levels and platform-specific flags.
    enable_library_lto(fonts, "BUILD_LIBMLIB_IMAGE")
    # Only applies when a bundled FreeType is built; system FreeType is unchanged.
    enable_library_lto(fonts, "BUILD_LIBFREETYPE")
    # Keep AVX512 implementation available for dispatch on CI hosts, but
    # do not allow its IR to participate in cross-ISA link-time optimization.
    enable_library_lto(base_libs, "BUILD_LIBSIMD_SORT", explicit_cxx=True)
    replace_once(base_libs, "      CXXFLAGS := -std=c++17,",
                 "      CXXFLAGS := -std=c++17, \\\n"
                 "      avx512-linux-qsort.cpp_CXXFLAGS := -fno-lto,")
    # Preserve libffi calls and default compile optimization in the optional
    # fallback linker. It is not enabled by default on Linux x86_64.
    enable_library_lto(base_libs, "BUILD_LIBFALLBACKLINKER", link_opt="-O2")
    enable_library_lto(awt, "BUILD_LIBJAWT", explicit_cxx=True, link_opt="-O2")
    module_targets = (
        ("java.instrument", "BUILD_LIBINSTRUMENT", "-O2"),
        ("java.management", "BUILD_LIBMANAGEMENT", "-O3"),
        ("java.prefs", "BUILD_LIBPREFS", "-O3"),
        ("jdk.attach", "BUILD_LIBATTACH", "-O2"),
        ("jdk.management", "BUILD_LIBMANAGEMENT_EXT", "-O3"),
        ("jdk.management.agent", "BUILD_LIBMANAGEMENT_AGENT", "-O2"),
        ("jdk.net", "BUILD_LIBEXTNET", "-O2"),
        ("jdk.sctp", "BUILD_LIBSCTP", "-O2"),
        ("java.desktop", "BUILD_LIBJSOUND", "-O2"),
        ("jdk.crypto.cryptoki", "BUILD_LIBJ2PKCS11", "-O2"),
        ("java.smartcardio", "BUILD_LIBJ2PCSC", "-O2"),
        ("java.security.jgss", "BUILD_LIBJ2GSS", "-O2"),
        ("jdk.security.auth", "BUILD_LIBJAAS", "-O2"),
        ("jdk.jdwp.agent", "BUILD_LIBDT_SOCKET", "-O2"),
        ("jdk.jdwp.agent", "BUILD_LIBJDWP", "-O2"),
    )
    for module, target, opt in module_targets:
        enable_library_lto(root / "make/modules" / module / "Lib.gmk", target, link_opt=opt)
    # Local A/B build only, preserving intentional LOW/SIZE and per-file flags.
    if os.environ.get("GG2_EXPERIMENTAL_NATIVE_O2") == "1":
        if os.environ.get("GITHUB_ACTIONS"):
            raise RuntimeError("O2 experiment is local only")
        for key in ("C_O_FLAG_HIGHEST_JVM", "C_O_FLAG_HIGHEST", "C_O_FLAG_HI"):
            replace_once(flags, key + '="-O3"', key + '="-O2"')
        for path in {core, base_libs, awt, fonts, *(
                root / "make/modules" / module / "Lib.gmk" for module, _, _ in module_targets)}:
            text = path.read_text()
            path.write_text(text.replace("LDFLAGS_linux := -O3 -flto=auto",
                                         "LDFLAGS_linux := -O2 -flto=auto"))
    jvm = root / "make/hotspot/lib/JvmFeatures.gmk"
    advanced = "-fipa-pta -mprefer-vector-width=256 -falign-functions=32 -falign-loops=32 -floop-nest-optimize -fdevirtualize-at-ltrans"
    replace_once(jvm, "-fno-fat-lto-objects\n", "-fno-fat-lto-objects " + advanced + "\n")
    replace_once(jvm, "        -fuse-linker-plugin -fno-strict-aliasing\n",
                 "        -fuse-linker-plugin -fno-strict-aliasing " + advanced + "\n")
    replace_once(root / "make/Main.gmk", "DEPS := jmods zip-source demos release-file,",
                 "DEPS := jmods zip-source release-file,")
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
    print("Applied R6 native LTO/IPA, isolated SIMD-sort ISA flags, HotSpot compiler passes, private zlib-ng and quiet logging patches.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
