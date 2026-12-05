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

## R2 candidate

Five libraries (libjava, libzip, libjimage, libnet, libnio) receive Linux-specific GCC full LTO and IPA points-to analysis at compilation and linking; libnet LOW becomes HIGH. Preserve upstream per-file flags. Audit real commands and require static libz.a in libzip link. zlib-ng 2.3.3 pinned to 12731092979c6d07f42da27da673a9f6c7b13586, PIC static zlib API-compatible build with O3 Zen 3, native runner detection disabled, AVX512 disabled, runtime dispatch retained, upstream CTest suite required. It replaces external zlib in the OpenJDK build without modifying the host. Its symbols are hidden via --exclude-libs,libz.a. The new dependency has its own upstream source and license in release archives. Verify PNG, multiple compression levels, raw deflate, streaming, JNI and loader behavior. This is experimental and no speedup is claimed. US-only locale via removal of jdk.localedata; retain jdk.charsets and Unicode. Exclude editor, remote jstat daemon and Serviceability Agent modules; keep jcmd, JFR and JVMCI, debug agent, compiler API and full GC set. AWT/fontmanager LTO, global semantic interposition changes, forced vector width/alignment and C2/GC source patches deferred pending specific tests. See roadmap for all tasks.

## R3 consolidated candidate

HotSpot compile/link adds -fipa-pta -mprefer-vector-width=256 -falign-functions=32 -falign-loops=32 -floop-nest-optimize; aggressive IPA may consume significant LTO memory. These native compiler options do not change C2-generated Java instructions directly. AWT and fontmanager full LTO preserve GCC-specific source flags; no IPA-PTA added to these larger desktop libraries yet. libjimage alone receives -fno-semantic-interposition; no global JNI/HotSpot interposition change. The actual compile/link audit is mandatory. No blanket unsafe aliasing, fast-math, PGO or collector changes. See ROADMAP.md for physical-hardware JIT/GC profiling, native allocator, compiler version comparison and source-level experiments. GCC docs https://gcc.gnu.org/onlinedocs/gcc-14.2.0/gcc/Optimize-Options.html .
