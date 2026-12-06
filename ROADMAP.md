# Roadmap

- [x] Confirm target and initial upstream tag/commit, boot checksum, and source parity.
- [x] Implement Debian 13 GCC release build, Zen 3 flags, upstream HotSpot full LTO and section GC.
- [x] Implement guarded O3 libzip/libjimage and quiet-default HotSpot patches.
- [x] Implement conservative jlink packaging, CDS generation and runtime smoke tests.
- [x] Implement automated stable release resolution, caching, source distribution and SHA-256 publication.
- [x] Verify source compilation and compiler command audit (run 47517469652).
- [x] Complete R1 release pipeline (run 47519500409); owner reports Minecraft works.
- [x] Implement R2 native LTO + IPA-PTA for five Java base libraries, O3 libnet, pinned private zlib-ng, US-only locale and targeted developer-module pruning, 4 GB ccache, additional smoke coverage and local benchmark harness.
- [x] Verify R2 build, all release gates and publication (run 47523708839).
- [x] Implement consolidated R3: HotSpot IPA/vector/alignment/loop passes, AWT/fontmanager LTO, scoped jimage semantic interposition, source/Docker/exact JDK caches, demo omission, placeholder removal, targeted jtreg, graphical smoke and local runtime/compiler tuning harness.
- [x] Verify R3 source compilation, native flags, zlib-ng tests and runtime/graphical smoke (run 47527830780).
- [x] Verify R3 targeted jtreg and publication (run 47530238031).
- [x] Implement R4: remaining six native libraries plus splashscreen LTO, IPA-PTA for AWT/fontmanager and new libraries, eligible generic zlib-ng LTO, no-PLT, packed ELF relocations, expanded image tests and experimental toolchain/runtime/size comparisons.
- [ ] Verify R4 build, native/ELF audits, regression gates and real Minecraft performance.
- [x] Implement targeted upstream jtreg tests for ZIP, C2 arraycopy, ZGC pretouch and explicit logging; graphical Xvfb smoke.
- [ ] Verify jtreg execution; add broader tier1 tests, including any intentionally changed quiet-default logging expectations.
- [ ] Test in Freesm/Cleanroom on real Ryzen 7 7735HS (LWJGL, Celeritas, Distant Horizons, TimeWalk, mods, resource packs).
- [ ] Measure matched official Temurin baseline vs optimized runtime on actual hardware; compare G1/ZGC/Shenandoah/Parallel.
- [x] Implement AWT/fontmanager LTO preserving existing GCC flags; verify release gate and real graphical Minecraft before adoption.
- [ ] Compare GCC 15 and 16 on Debian 13-compatible toolchains; evaluate incremental LTO and codegen; record compiler/linker versions.
- [ ] Run native flag A/B trials: HotSpot IPA-PTA, -fno-semantic-interposition (audit interposable symbols first), -mprefer-vector-width=256 (check default), -falign-functions=32, -falign-loops=32, -floop-nest-optimize; measure instruction-cache pressure, code size, compilation cost and real performance. No blind application.
- [ ] Evaluate native allocator alternatives and memory allocation profiles, without forcing system allocator replacement.
- [x] Implement exact-input JDK cache, pinned Git object source cache, Buildx GHA layer cache, and omit demos. Verify cache hits and disk budget in CI.
- [ ] Investigate Zen 3 C2 instruction-cost model, register allocation, branch alignment, vectorization, arraycopy/fill and intrinsics; inspect generated code and run jtreg before patching.
- [ ] Profile allocation prefetch style/distance/step, inlining and compilation thresholds, compiler thread counts and code-cache settings on 7735HS; retain overridable defaults.
- [ ] Profile GC load/write barriers and allocation fast paths; compare G1/ZGC/generational Shenandoah/Parallel, and AlwaysPreTouch; no collector or heap defaults forced.
- [ ] Evaluate CDS/AOT startup gains using real modpack class-loading profiles (not PGO); avoid incompatible shared archives.
- [ ] Validate R2 locale/module pruning in Minecraft; keep Unicode, charsets, JNI, desktop, logging, compiler API, JVMTI and all major GCs. Evaluate further debug/JVMCI placeholder pruning only after dependency audit.
- [ ] Promote a candidate only after actual Minecraft compatibility and performance evaluation.

R1 and R2 are published; R1 owner-confirmed. R3 combined candidate includes every feasible build-time change and experimental tooling. Native compiler and JIT/GC source-level performance claims still require real hardware. Do not force unmeasured JIT or GC defaults; no PGO.

## Remaining measurement gates (not separate planned releases)

- Run compiler-probe on GCC 14/15/16 built for Debian 13, then build with matching CC/CXX and benchmark Minecraft; do not import newer glibc/libstdc++ from unstable. GCC incremental LTO requires newer toolchain validation.
- Run tune.py on 7735HS for prefetch, C2 thresholds, vector widths, alignment, code cache, collector and pretouch options; use matching modpack/world and assess actual frame times. Add inlining and disassembly profiling, allocator A/B with optional user-local libraries, GC barrier profiling and AOT/CDS modpack experiments. No source-level C2 cost model, register allocation, or GC barrier changes without evidence; retain exact upstream Java semantics. Further debug/native-module pruning and image compression require dependency/latency audit. All experiments stay in the same roadmap, not promised as R4–R6.

R3 provides executable experiments for allocator preload, class-only AOT/CDS (method-profile recording/replay disabled), GCC 15+ incremental LTO, alternative local jlink compression, inlining/unrolling/vector/arraycopy flags, Linux perf and JIT/GC/code-cache diagnostics. Actual target-system execution/analysis and source-level changes informed by it remain open. Full tier1 still outstanding; targeted jtreg is a release gate.

## R4 remaining measurement gates

- R4 expands LTO to libverify, libjli, libjavajpeg, liblcms, libawt_xawt, libawt_headless and libsplashscreen. Retain upstream O2/SIZE for XAWT/headless/splashscreen; generic zlib-ng LTO preserves ISA-specific -fno-lto safeguards. Validate actual packed DT_RELR and no-PLT compiler flags. No claim that all possible native libraries have been optimized.
- Use local GCC source build helper for 15/16 from independently verified archives in Debian 13; compare complete JREs and runtime libstdc++ dependencies. Release GCC 14 remains until measured. Use local O2, jlink compression and minimal-debug experiments. Evaluate generated-code instruction costs/register allocation, GC barriers, allocation fast paths, allocator, huge pages and thread contention from real 7735HS profiling. Source-level JIT/GC modifications and further pruning remain unresolved until justified by evidence. No speculative defaults or unsafe semantics. Full tier1 and real Minecraft FPS/frametime validation remain open.

R4 also provides sequential full-build comparison runner (GCC 14/15/16, O2/O3, incremental LTO, minimal debug, jlink compression, full tier1 opt-in). It is implemented, not executed. Full tier1 support may require native test dependencies; do not mark passed before actual test reports. Runtime tuning captures effective flags for inspection. Physical profiling and source changes remain open.

## R5 — pinned GCC 16.2.0 release candidate

- [x] Implement release-only exact GCC/G++ 16.2.0 source build, official SHA-512 lock, private Debian 13 toolchain, separate cached Docker stage and no fallback to GCC 14.
- [x] Add LTO and IPA to 16 further native targets (instrumentation, management, prefs, attach, audio, networking, auth, debug and graphics), 30 JDK library targets total, HotSpot LTRANS devirtualization, whole-source inventory and actual compile coverage. Preserve upstream per-library O2/O3/Os and special ISA/signal/FFI handling.
- [x] Implement static C++ runtime selection, versioned ELF dependency audit and compiler provenance.
- [ ] Execute and validate GCC 16 build, R4/R5 release gates and physical Minecraft compatibility. Analyze inventory outputs and compare performance before changing JVM-generated code; no claim of whole-source semantic review. Review libsimdsort ISA dispatch, signal interposition, fallback linker and conditional bundled libraries individually before further LTO. JIT/C2, GC barrier and allocation path changes require measured evidence. Full tier1 remains local experimental support.

## R6 staged optimization batch

- [x] Review R4 logs: native build, regression and checksums passed; GitHub release creation failed HTTP 403 (run 47652705609). R5 is building GCC 16 separately. Do not confuse publication with compilation failure.
- [x] Stage SCTP, AVX2 SIMD sort (AVX512 TU stays non-LTO), conditional bundled FreeType and fallback linker LTO. Preserve signal interposition and syslookup symbol roots. Add sorting correctness checks.
- [x] Stage GCC 16 incremental-LTO link cache with compiler-image key, soft 1024 entry limit and 2 GiB save cap; report effective GCC target/optimizer settings. Retain exact JDK cache and ccache.
- [x] Stage upload of complete checksum-verified dist as Actions artifact before release creation, protecting against publication failure.
- [ ] Validate R5 first; review its real compile/source inventory and any failures. Rebase/merge this staged commit only when owner requests a build, with one workflow. R6 compilation and correctness remain unverified.
- [ ] Measure incremental LTO partitioning effects, actual cache hits, and physical Minecraft FPS/frame-time results. Additional C2/GC source optimization remains dependent on real profiles. System FreeType is unchanged; fallback linker is normally off. Keep libjsig/libsyslookup behavior intact and no global AVX512/unsafe math flags.

Additional R6 gate: forced AVX2 ZGC + compact headers smoke invocation with exact primitive-sort contents against independent object-sort reference. Actual intrinsic selection and physical Minecraft validation still require measurement.

Owner authorized direct R6 promotion, skipping R5 (run 47653676709). Explicit supersede marker requests cancellation of the previous run in the same concurrency group; ordinary builds retain non-cancelling behavior. R6 now requires actual CI validation.

## R7 staged — centralized coverage

- [x] R6 passed all configured CI gates and published (run 47655085599, 71,520,955-byte compressed JRE). R6 actual build logs show 37 shipped library targets: 32 regular LTO-enabled JDK libraries, HotSpot, librmi, libjsig, libsyslookup, libjsvml. Two optional targets were not compiled. Two developer-only libraries built but not shipped.
- [x] Replace per-library flag edits with common Linux x86-64 GCC policy in OpenJDK native macros. Default O3, LTO, IPA, Zen3 tuning, 256-bit preference, alignment, loop-nest, LTRANS devirtualization and section GC where appropriate. Preserve per-file optimization overrides and ISA-specific zlib/simd boundaries; retain O2 signal interposer, Os splashscreen, syslookup dependency roots, assembly-only jsvml. Include retained native launchers; audit all shipped ELF coverage and fail on unclassified binaries.
- [x] Stage additional exact symbol/dependency checks, RMI loopback, foreign-function lookup and vector math smoke, libjsig preload and launcher checks. Retain all prior validation.
- [ ] Compile only after owner authorizes. Verify shared make macro flags are effective, all new tests, symbols, actual emitted code, optional target absence/presence, ELF inventory and regression gates. R7 is unbuilt; O3/section GC may increase code size or regress speed. Revert narrowly on evidence. No blanket semantic-interposition changes, unsafe math, PGO or hardware-specific JIT/GC defaults. Handwritten vector math, C2/GC source-level and external system-library optimizations require separate performance/numerical/ABI evidence. Physical Minecraft benchmark still open.

R7 ELF inventory also identified lib/jexec and lib/jspawnhelper, two shipped native support executables in addition to the four bin launchers. All six receive the common native policy; the audit covers both locations. ProcessBuilder loopback smoke checks jspawnhelper. Signal/lookup exceptions explicitly override upstream global linker GC with --no-gc-sections and verify the last effective linker flag. Staged, not built.

R7 also includes an exported-symbol ABI gate using the actual published R6 runtime, pinned by release asset SHA-256. For the same upstream source commit, compare defined GLOBAL/WEAK/UNIQUE dynamic symbols and versioned names in every baseline shared library; reject missing libraries or symbols (except linker-generated end markers), record added/removed exports. Different upstream source commits are explicitly reported as skipped because deliberate upstream ABI evolution needs separate review. Local experimental minimal-debug images skip this baseline gate. Failure reports uploaded. New gate is staged, not executed. Static source-context checks against the pinned OpenJDK tag and synthetic GNU Make policy expansion passed without compiling anything.

## R7 final assembly and generated-code review (still staged)

- [x] Scan all 36 Linux x86 SVML assembly files; 90 l9 entry points have 16-byte alignment. Stage targeted 32-byte alignment only, with source-context and linked ELF address audit; no arithmetic/ISA changes.
- [x] Add 18-operator double/float 128/256-bit vector numerical smoke, paired vector throughput probe, and additional target-runtime tuning profiles. Review existing AMD defaults, generated-code paths, SIMD sort dispatch, and ZGC barriers. Record source-level findings and remaining gates in docs/FINAL-NATIVE-AUDIT.md.
- [ ] On explicit authorization, compile and verify R7; test actual alignment, exports and numerical checks, then profile physical 7735HS. No source-level C2 scheduling, allocation or GC barrier changes without evidence; all future changes must be testable and documented. No build started.


## R8 consolidated C2 candidate

- [x] Confirm R7 build and publication (47663459079); owner reports improved responsiveness.
- [x] Review active LCM, register pressure simulation/cache, backwards latency propagation, legacy post-RA scheduler and target CPU flags; implement two scoped scheduling candidates with independent rollback switches.
- [x] Add interpreter/C2 differential tests, forced C2 log verification, four GC configurations, stress seeds and R7 ABI baseline. Add isolated scheduler and TLAB A/B profiles.
- [ ] Verify R8 compilation, all tests and publication. Compare each switch independently on Ryzen 7 7735HS using matched workloads, inspect JIT code, register spills, compile CPU time and real frametimes.
- [ ] Further instruction scheduling/ADLC costs, register allocation, assembly scheduling, allocation and GC barrier algorithms, JIT/code-cache layout, thread scheduling, intrinsic and CDS/AOT changes require measured bottleneck evidence. Existing experimental tools cover many options; no forced unsupported changes, no PGO.
