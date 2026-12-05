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
- [ ] Verify R3 targeted jtreg and publication after harness version repair; actual Minecraft and R1/R2/R3 comparison.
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
