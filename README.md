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

R7 staged candidate (not compiled): centralized default aggressive native policy replaces individual library flag patches. All shipped C/C++ native libraries and retained launchers are checked; RMI, signal chaining and native lookup are included with explicit special handling, handwritten vector assembly is preserved. GCC 16.2.0 remains mandatory. Main and R6 release remain unchanged until owner authorizes a build.

R7 ELF inventory also identified lib/jexec and lib/jspawnhelper, two shipped native support executables in addition to the four bin launchers. All six receive the common native policy; the audit covers both locations. ProcessBuilder loopback smoke checks jspawnhelper. Signal/lookup exceptions explicitly override upstream global linker GC with --no-gc-sections and verify the last effective linker flag. Staged, not built.

R7 also includes an exported-symbol ABI gate using the actual published R6 runtime, pinned by release asset SHA-256. For the same upstream source commit, compare defined GLOBAL/WEAK/UNIQUE dynamic symbols and versioned names in every baseline shared library; reject missing libraries or symbols (except linker-generated end markers), record added/removed exports. Different upstream source commits are explicitly reported as skipped because deliberate upstream ABI evolution needs separate review. Local experimental minimal-debug images skip this baseline gate. Failure reports uploaded. New gate is staged, not executed. Static source-context checks against the pinned OpenJDK tag and synthetic GNU Make policy expansion passed without compiling anything.

R7 final staged review includes 32-byte entry alignment of 90 existing SVML l9 routines across all 36 Linux x86 assembly files; the arithmetic and ISA dispatch remain unchanged. Added alignment audit, vector numerical smoke and local paired throughput probe. See docs/FINAL-NATIVE-AUDIT.md. This is not measured performance or a built release.


## R8 C2 scheduling candidate

R8 introduces two independently reversible C2 local scheduling changes for AuthenticAMD family 19h model 44h (Rembrandt / Rembrandt-R). Prefer a ready primitive load only when existing priority, latency and input-count score tie during low-pressure scheduling with register-pressure tracking enabled. Compute speculative register-pressure deltas only when pressure scoring is active, and pack the two signed 16-bit deltas without sign contamination. Selected-node pressure updates, cache invalidation, graph dependencies, null-check and flag constraints remain unchanged. Both switches default off elsewhere and can be forced in CI. No PGO, no new heap/GC defaults, no post-register-allocation scheduling enablement, no GC barrier or arithmetic changes. R7 remains fallback; the ABI gate now pins the published R7 archive.
Mandatory interpreter/C2 differential test, four flag combinations, four collectors, two scheduling stress seeds and explicit C2 compilation proof. See docs/R8-C2-AUDIT.md. Uncompiled at staging; performance requires physical testing.
