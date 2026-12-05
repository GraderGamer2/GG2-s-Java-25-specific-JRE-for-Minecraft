#!/usr/bin/env python3
"""Fail-closed source transformations, deliberately scoped to reviewed code."""
import sys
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
    log = root / "src/hotspot/share/logging/logConfiguration.cpp"
    replace_once(log, '_outputs[0]->set_config_string("all=warning");',
                 '_outputs[0]->set_config_string("all=off");')
    replace_once(log,
                 "// Set the default output to warning and error level for all new tagsets.",
                 "// GG2: unified logging is opt-in; explicit -Xlog remains supported.")
    replace_once(log, "ts->set_output_level(StdoutLog, LogLevel::Default);",
                 "ts->set_output_level(StdoutLog, LogLevel::Off);")
    print("Applied targeted native-library O3 and opt-in unified logging patches.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
