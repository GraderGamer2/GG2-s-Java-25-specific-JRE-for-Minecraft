# Roadmap

- [x] Confirm target and initial upstream tag/commit, boot checksum, and source parity.
- [x] Implement Debian 13 GCC release build, Zen 3 flags, upstream HotSpot full LTO and section GC.
- [x] Implement guarded O3 libzip/libjimage and quiet-default HotSpot patches.
- [x] Implement conservative jlink packaging, CDS generation and runtime smoke tests.
- [x] Implement automated stable release resolution, caching, source distribution and SHA-256 publication.
- [x] Verify source compilation and compiler command audit (run 47517469652).
- [x] Complete R1 release pipeline (run 47519500409); owner reports Minecraft works.
- [x] Implement R2 native LTO + IPA-PTA for five Java base libraries, O3 libnet, pinned private zlib-ng, US-only locale and targeted developer-module pruning, 4 GB ccache, additional smoke coverage and local benchmark harness.
- [ ] Verify R2 build and all release gates; test R2 in actual Minecraft and compare with R1.
- [ ] Add upstream jtreg tier1 / targeted HotSpot, JDK and logging regression tests beyond smoke tests.
- [ ] Test in Freesm/Cleanroom on real Ryzen 7 7735HS (LWJGL, Celeritas, Distant Horizons, TimeWalk, mods, resource packs).
- [ ] Measure matched official Temurin baseline vs optimized runtime on actual hardware; compare G1/ZGC/Shenandoah/Parallel.
- [ ] Evaluate AWT/fontmanager native LTO separately (unresolved-symbol and library-loading constraints); do not override their existing GCC flags.
- [ ] Compare GCC 15 and 16 on Debian 13-compatible toolchains; evaluate incremental LTO and codegen; record compiler/linker versions.
- [ ] Run native flag A/B trials: HotSpot IPA-PTA, -fno-semantic-interposition (audit interposable symbols first), -mprefer-vector-width=256 (check default), -falign-functions=32, -falign-loops=32, -floop-nest-optimize; measure instruction-cache pressure, code size, compilation cost and real performance. No blind application.
- [ ] Evaluate native allocator alternatives and memory allocation profiles, without forcing system allocator replacement.
- [ ] Add exact-key verified compiled-artifact cache, source cache, demo-build reduction and Docker layer cache only when safe invalidation/provenance and disk budget are established.
- [ ] Investigate Zen 3 C2 instruction-cost model, register allocation, branch alignment, vectorization, arraycopy/fill and intrinsics; inspect generated code and run jtreg before patching.
- [ ] Profile allocation prefetch style/distance/step, inlining and compilation thresholds, compiler thread counts and code-cache settings on 7735HS; retain overridable defaults.
- [ ] Profile GC load/write barriers and allocation fast paths; compare G1/ZGC/generational Shenandoah/Parallel, and AlwaysPreTouch; no collector or heap defaults forced.
- [ ] Evaluate CDS/AOT startup gains using real modpack class-loading profiles (not PGO); avoid incompatible shared archives.
- [ ] Validate R2 locale/module pruning in Minecraft; keep Unicode, charsets, JNI, desktop, logging, compiler API, JVMTI and all major GCs. Evaluate further debug/JVMCI placeholder pruning only after dependency audit.
- [ ] Promote a candidate only after actual Minecraft compatibility and performance evaluation.

R1 publication succeeded, and the owner confirmed it launches and works. R2 has not been validated yet. No actual Minecraft benchmark gains asserted.
