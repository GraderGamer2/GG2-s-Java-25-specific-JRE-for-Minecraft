# GG2's Java 25 specific JRE for Minecraft

An unofficial source-recompiled Java 25 JRE, based on the OpenJDK update source mirrored by Eclipse Adoptium for Temurin. Exclusive target: AMD Ryzen 7 7735HS / Zen 3+, Linux x86-64, Debian 13, GNOME Wayland, Cleanroom Minecraft 1.12.2, Freesm. Not an official/certified Eclipse Temurin distribution.

## Current implementation

- GCC 14+ Debian 13 build, explicit `-march=znver3 -mtune=znver3`; no `-march=native` or PGO.
- HotSpot Server C1/C2, O3 via upstream HIGHEST_JVM, full GCC LTO, upstream link-time section GC. R2 adds O3 libnet and full LTO/IPA-PTA for libjava, libzip, libjimage, libnet and libnio; pinned private static zlib-ng for Java compression.
- Unified HotSpot logging off by default, opt-in via `-Xlog`. Fatal diagnostics, application logging APIs, collectors, JNI, AWT, JFR and CDS preserved.
- Standalone jlink image without development commands, retained compiler API and broad module compatibility; US locale data in java.base, other locale data removed in R2; Unicode and charsets retained.
- Stable upstream detection, exact source/boot pin verification, compiler-command audit, automated smoke tests, SHA-256 and matching source package.
- GitHub Actions publishes **prerelease candidates** only after automated checks. Real Minecraft tests and benchmarks are still required; no performance gains are claimed.

See [ROADMAP.md](ROADMAP.md), [AGENTS.md](AGENTS.md), [optimization notes](docs/OPTIMIZATIONS.md), [build instructions](docs/BUILD.md), [benchmarks](docs/BENCHMARKS.md), [compatibility](docs/COMPATIBILITY.md) and [licensing](docs/LICENSING.md).

## Install

Once a candidate is published, download the Linux x64 JRE archive and SHA256SUMS from Releases. Verify its checksum, extract it to a private directory, and select its `bin/java` executable in Freesm. Do not replace system Java. Keep the official Temurin runtime for A/B testing.

Initial user settings: `-Xms8G -Xmx8G -XX:+UseZGC -XX:+UseCompactObjectHeaders`. The project does not alter Minecraft configurations or force GC choices. The runtime does not update itself.

## Status

R1 successfully published after CI run 47519500409, and the owner reports Minecraft works. Keep R1 as the known-working fallback. R2 passed CI and was published (run 47523708839). R3 is a combined experimental candidate adding AWT/fontmanager LTO, HotSpot IPA/alignment/vector/loop passes, scoped libjimage interposition, additional cache layers, targeted upstream regression tests, and runtime/compiler A/B tools; compiled and passed native/runtime/graphical smoke checks in run 47527830780; upstream regression execution and publication pending after harness repair. No measured FPS gains claimed.

R4 candidate: expands native LTO/IPA and enables no-PLT and packed ELF relative relocations (Debian 13 loader target), eligible zlib-ng LTO with ISA safeguards, and additional test/benchmark coverage. R3 remains published and passed CI. R4 is not validated at authoring time; no physical-machine performance claims. See roadmap for unresolved source-level C2/GC and GCC toolchain work.

R5 candidate: release compiler pinned to GCC/G++ 16.2.0 (latest stable GCC 16 at authoring time), built from checksum-verified official source on Debian 13. Broadens native LTO to 30 library targets and adds HotSpot LTRANS devirtualization, source/build coverage inventory and loader-version dependency auditing. R5 is not validated at authoring time; no GCC 14 release fallback. See roadmap.

R6 staged candidate (not built at authoring time): GCC 16.2.0 remains mandatory. Add SCTP, AVX2 SIMD sort, optional bundled FreeType and optional fallback-linker LTO, preserving AVX512 non-LTO dispatch code. GCC incremental LTO cache and verified distribution artifact fallback. Main/release builds must not be triggered from the staging branch.

R6 was promoted to main at the owner's request, superseding R5; release remains conditional on CI and physical-machine testing.
