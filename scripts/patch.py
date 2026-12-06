#!/usr/bin/env python3
"""Fail-closed source transformations, deliberately scoped to reviewed code."""
import sys
import os
import re
from pathlib import Path
from native_policy import ADVANCED, COMMON, SECTIONS
from vector_math import align_sources


def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise RuntimeError("Patch context changed: " + str(path) + ": " + old)
    path.write_text(text.replace(old, new, 1))


def apply_native_policy(root):
    """Set policy at the shared GNU/Linux native build macros, not per library."""
    opt = "-O2" if os.environ.get("GG2_EXPERIMENTAL_NATIVE_O2") == "1" else "-O3"
    if opt == "-O2" and os.environ.get("GITHUB_ACTIONS"):
        raise RuntimeError("O2 experiment is local only")
    lib_macro = root / "make/common/JdkNativeCompilation.gmk"
    flags_macro = root / "make/common/native/Flags.gmk"
    common = " ".join(COMMON)
    sections = " ".join(SECTIONS)
    # The named-parameter macros reuse their rule name. Add compiler flags
    # AFTER SetupCompilerFlags' original C++ fallback, so inherited upstream
    # OS/compiler options are not suppressed by a newly nonempty CXXFLAGS.
    helper = r"""# GG2: default aggressive policy for all eligible Linux/x86_64 GCC targets.
define GG2ApplyNativePolicy
  ifeq ($(OPENJDK_TARGET_OS)-$(OPENJDK_TARGET_CPU)-$(TOOLCHAIN_TYPE), linux-x86_64-gcc)
    $1_GG2_POLICY := true
    $1_GG2_COMMON := @COMMON@
    $1_GG2_OPT := @OPT@
    # The small signal interposer retains O2; splashscreen retains size tuning.
    ifeq ($$($1_NAME), jsig)
      $1_GG2_OPT := -O2
      $1_GG2_COMMON += -fsemantic-interposition
    else ifeq ($$($1_NAME), splashscreen)
      $1_GG2_OPT := -Os
    endif
    ifeq ($$($1_NAME), jimage)
      $1_GG2_COMMON += -fno-semantic-interposition
    endif
    ifneq ($$(filter jsig syslookup,$$($1_NAME)), )
      # OpenJDK's global --enable-linktime-gc also adds --gc-sections to
      # JDK links. Override it explicitly, after the global linker flags.
      $1_LDFLAGS_linux += -Xlinker --no-gc-sections
    else
      $1_GG2_COMMON += @SECTIONS@
      $1_LDFLAGS_linux += -Xlinker --gc-sections
    endif
    ifeq ($$($1_GG2_OPT), -O2)
      $1_OPTIMIZATION := LOW
    else ifeq ($$($1_GG2_OPT), -Os)
      $1_OPTIMIZATION := SIZE
    else
      $1_OPTIMIZATION := HIGH
    endif
    $1_LDFLAGS_linux += $$($1_GG2_OPT) $$($1_GG2_COMMON)
  endif
endef

"""
    helper = helper.replace("@COMMON@", common).replace("@SECTIONS@", sections).replace("@OPT@", opt)
    replace_once(lib_macro, "SetupJdkLibrary = $(NamedParamsMacroTemplate)",
                 helper + "SetupJdkLibrary = $(NamedParamsMacroTemplate)")
    replace_once(lib_macro, """define SetupJdkLibraryBody
  # If type is unspecified, default to LIBRARY
  ifeq ($$($1_TYPE), )
    $1_TYPE := LIBRARY
  endif
""", """define SetupJdkLibraryBody
  # If type is unspecified, default to LIBRARY
  ifeq ($$($1_TYPE), )
    $1_TYPE := LIBRARY
  endif
  # Do not change assembly-only vector math, non-shipped development libraries,
  # or static targets with a different archiving/link contract.
  ifeq ($$($1_TYPE), LIBRARY)
    ifeq ($$(filter jsvml saproc jpackageapplauncheraux,$$($1_NAME)), )
      $$(eval $$(call GG2ApplyNativePolicy,$1))
    endif
  endif
""")
    replace_once(lib_macro, """define SetupJdkExecutableBody
  $1_TYPE := EXECUTABLE
""", """define SetupJdkExecutableBody
  $1_TYPE := EXECUTABLE
  ifneq ($$(filter java keytool jcmd jfr jexec jspawnhelper,$$($1_NAME)), )
    $$(eval $$(call GG2ApplyNativePolicy,$1))
  endif
""")
    replace_once(flags_macro, """  ifeq ($$(strip $$($1_EXTRA_CXXFLAGS)), )
    $1_EXTRA_CXXFLAGS := $$($1_EXTRA_CFLAGS)
  endif
""", """  ifeq ($$(strip $$($1_EXTRA_CXXFLAGS)), )
    $1_EXTRA_CXXFLAGS := $$($1_EXTRA_CFLAGS)
  endif
  ifeq ($$($1_GG2_POLICY), true)
    $1_EXTRA_CFLAGS += $$($1_GG2_COMMON) -fno-fat-lto-objects
    $1_EXTRA_CXXFLAGS += $$($1_GG2_COMMON) -fno-fat-lto-objects
  endif
""")
    # A separate AVX512 TU must never participate in cross-ISA LTO.
    base_libs = root / "make/modules/java.base/Lib.gmk"
    replace_once(base_libs, "      CXXFLAGS := -std=c++17,",
                 "      CXXFLAGS := -std=c++17, \\\n"
                 "      avx512-linux-qsort.cpp_CXXFLAGS := -fno-lto,")
    # Preserve the original syslookup --no-as-needed flag and jsig export mode.
    text = base_libs.read_text()
    for expected in ("LDFLAGS_linux := -Wl$(COMMA)--no-as-needed,",
                     "ONLY_EXPORTED := true,"):
        if expected not in text:
            raise RuntimeError("Special native library link contract changed: " + expected)


def main(root):
    flags = root / "make/autoconf/flags-cflags.m4"
    for expected in ('C_O_FLAG_HIGHEST_JVM="-O3"', 'C_O_FLAG_HI="-O3"'):
        if expected not in flags.read_text():
            raise RuntimeError("GCC release optimization defaults changed: " + expected)
    lto = (root / "make/hotspot/lib/JvmFeatures.gmk").read_text()
    for expected in ("JVM_OPTIMIZATION := HIGHEST_JVM", "-flto=auto", "-fno-fat-lto-objects"):
        if expected not in lto:
            raise RuntimeError("HotSpot LTO implementation changed: " + expected)
    apply_native_policy(root)
    align_sources(root)
    if os.environ.get("GG2_EXPERIMENTAL_NATIVE_O2") == "1":
        for key in ("C_O_FLAG_HIGHEST_JVM", "C_O_FLAG_HIGHEST", "C_O_FLAG_HI"):
            replace_once(flags, key + '="-O3"', key + '="-O2"')
    jvm = root / "make/hotspot/lib/JvmFeatures.gmk"
    advanced = " ".join(ADVANCED)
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
    print("Applied R7 centralized native optimization policy, preserved ISA/signal/lookup contracts, HotSpot passes, zlib-ng and quiet logging.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
