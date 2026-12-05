# Roadmap

- [x] Confirm target and initial upstream tag/commit, boot checksum, and source parity.
- [x] Implement Debian 13 GCC release build, Zen 3 flags, upstream HotSpot full LTO and section GC.
- [x] Implement guarded O3 libzip/libjimage and quiet-default HotSpot patches.
- [x] Implement conservative jlink packaging, CDS generation and runtime smoke tests.
- [x] Implement automated stable release resolution, caching, source distribution and SHA-256 publication.
- [x] Verify source compilation and compiler command audit (run 47517469652).
- [ ] Complete release pipeline, including native dependency audit and publication.
- [ ] Add upstream jtreg tier1 / targeted HotSpot, JDK and logging regression tests beyond smoke tests.
- [ ] Test in Freesm/Cleanroom on real Ryzen 7 7735HS (LWJGL, Celeritas, Distant Horizons, TimeWalk, mods, resource packs).
- [ ] Measure matched official Temurin baseline vs optimized runtime on actual hardware; compare G1/ZGC/Shenandoah/Parallel.
- [ ] Evaluate broader native LTO, GCC newer versions, semantic interposition, IPA PTA, vector width, alignment, loop options, CPU instruction-cache and allocator behavior. Only adopt changes that pass correctness and performance gates.
- [ ] Investigate C2 Zen 3 scheduling/intrinsics, compiler and code-cache heuristics, GC barrier costs, startup and class loading; preserve Java semantics.
- [ ] Validate safe en-US locale pruning and further module removal; never break Unicode or dynamic dependencies.
- [ ] Promote a candidate only after actual Minecraft compatibility and performance evaluation.

Source compilation and Java smoke tests succeeded in run 47517469652; the standalone native dependency check blocked publication. No actual Minecraft benchmark gains asserted yet.
