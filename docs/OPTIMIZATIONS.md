# Optimization design

Reviewed release source: https://github.com/adoptium/jdk25u/tree/jdk-25.0.5.1%2B2 . Adoptium build reference: https://github.com/adoptium/temurin-build . GCC reference: https://gcc.gnu.org/onlinedocs/gcc-14.2.0/gcc/Optimize-Options.html and https://gcc.gnu.org/onlinedocs/gcc-14.2.0/gcc/x86-Options.html .

## Implemented in initial build scripts (not benchmarked)

- Explicit Zen 3 compilation and tuning for C/C++ and linker; GCC enables relevant AVX2/FMA/AES/BMI instructions automatically. This specializes native code, not HotSpot's runtime-generated Java machine code.
- `make/autoconf/flags-cflags.m4` selects O3 for HIGHEST_JVM/HIGH. `make/hotspot/lib/JvmFeatures.gmk` link-time-opt chooses HIGHEST_JVM, `-flto=auto -fuse-linker-plugin -fno-fat-lto-objects` and upstream no-strict-aliasing. Keep upstream aliasing, floating-point and per-file flags. Explicitly disable opt-size. Audit real .cmdline compile/link files; report exceptions instead of rewriting all flags. Do not globally force O3 over deliberate O0/Os.
- OpenJDK --enable-linktime-gc applies function/data sections and --gc-sections while retaining upstream special symbol roots. Possible risk: serviceability and JNI symbols; smoke test and further jtreg validation.
- libzip/libjimage LOW to HIGH: resource and class loading are relevant to modded Minecraft. O3 may increase code size; benchmark startup and compression performance. Other native LTO is not enabled blindly.
- Default unified HotSpot logging switches from all=warning to all=off in initialization. Explicit -Xlog overrides remain; JVM fatal crash output and Java logging APIs remain. Risk: warnings are hidden by default; troubleshoot with -Xlog:all=warning and inspect hs_err_pid files. Full logging regression suite outstanding.
- jlink excludes selected development tools; retains Java compiler API, attach, all locale data, ZIP FS, desktop, unsupported APIs, crypto, instrumentation and JFR. Avoid stripping Java debug/line information. CDS archives generated with Java 25 jlink plugin. Native symbols excluded through configure. No runtime updater or added telemetry.
- No PGO, no unsafe fast math, no forced vector width, no arbitrary JIT/GC tuning. Performance benefits are hypotheses until measured.

## Future candidates

Measure -fno-semantic-interposition, -fipa-pta, -floop-nest-optimize, alignment, vector-width preferences, native library LTO, newer GCC/binutils, allocators, JIT instruction scheduling, GC barrier paths and code cache. Do not override safety-related source options. Compare at matched JVM options, same upstream version and same physical machine.

Compact-header CDS variants are generated explicitly, following the reviewed upstream make/Images.gmk naming and G1 dump procedure, because the Java 25 jlink CDS plugin does not emit them. This preserves startup sharing for compact-header configurations, subject to smoke validation. See src/hotspot/share/cds/cdsConfig.cpp in the pinned upstream source.
