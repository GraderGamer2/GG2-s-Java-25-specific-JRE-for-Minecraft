# Changelog

## R7 staged — centralized native policy (not compiled)

- R6 published successfully with GCC 16.2.0. Audit actual R6 library coverage and replace per-library flags with a shared default O3/LTO/IPA/advanced GCC policy for eligible Linux libraries and retained launchers; include remaining RMI, signal interposer and system lookup. Preserve interposition/export/dependency roots, explicit signal O2 and splashscreen Os, assembly-only vector math and per-file/ISA exceptions.
- Add section-level elimination for eligible libraries and launchers, uniform advanced flags for eligible zlib-ng code, whole-shipped-ELF coverage audit, runtime native symbol/dependency checks, RMI/FFM/vector/preload and launcher smoke tests. No build started.

## R6 staged — not built

- R4 compiled and passed regression/checksum verification, but GitHub release publication returned HTTP 403. R5 GCC 16 build running at staging time.
- Additional LTO/IPA for SCTP and AVX2 SIMD sorting; AVX512 implementation stays in a non-LTO translation unit. Conditional bundled FreeType and fallback linker LTO. Add sorting smoke/regression checks.
- Enable GCC 16 incremental LTO cache for release links, soft entry limit and bounded saved cache, with effective optimization/target reports.
- Upload verified runtime/source/report distribution before release publication; preserve download access if release creation fails. Staged only, no new workflow.

## R5 GCC 16.2.0 release candidate — unvalidated

- Pin official GCC 16.2.0 SHA-512 and build C/C++ compiler in a separate cached Debian 13 Docker stage. Require exact compiler version and audit actual HotSpot/library compiler paths. Static C++ runtime selection and all dynamic ELF dependency versions checked against Debian 13, no private compiler prefix dependency. Warnings remain visible, but are not automatically fatal for the new compiler.
- Add 16 native LTO/IPA targets to the R4 set, preserve upstream optimization levels; add HotSpot LTRANS devirtualization. Retain Zen 3 targeting, no-PLT, RELR, zlib-ng and existing test gates. Whole-source component and native definition inventory plus actual native compile coverage and dependency reports. No blanket source changes or forced JIT/GC tuning.
- R4 was still running during development. R5 needs its own compiler build, CI and physical-machine validation. No performance claims.

## R4 consolidated native/linker batch — unvalidated

- R3 passed targeted jtreg and was published (run 47530238031; 70,542,757 bytes).
- Extend full LTO and IPA-PTA to libverify, libjli, libjavajpeg, liblcms, libawt_xawt, libawt_headless and libsplashscreen; enable IPA for AWT/fontmanager. Retain O2/SIZE upstream defaults where appropriate.
- Add native no-PLT, packed ELF relative relocations with execution preflight and DT_RELR inspection, generic zlib-ng LTO with per-ISA exclusions intact and actual archive LTO audit.
- Add JPEG/color conversion smoke and targeted upstream image tests. Add local GCC 15/16 source construction helper, O2 and minimal debugging/module trials, additional Zen 3 thread/cache/huge-page/runtime tests and real repeatable Java-process timing harness.
- No hardware benchmark results or source-level JIT/GC gains claimed; R4 awaits CI. No runtime flags forced.

## R3 regression harness repair — 2026-12-05

- Run 47527830780 compiled R3 and passed native command audits, 69 zlib-ng tests, all Java/GC/CDS/native dependency checks and graphical AWT smoke. Publication stopped before jtreg execution because the checksum-verified provider archive jtreg-8.3+1.zip internally reports jtreg 8.3-dev+0.
- Accept the two exact reviewed internal version strings, preflight the harness with verified bootstrap before JDK compilation, retain mandatory upstream regression tests, print failed JTR diagnostics and upload reports. Save audited smoke-tested JDK/source caches after later failures; release gates remain mandatory. No performance optimizations removed.

## R3 consolidated candidate — unvalidated

- R2 published successfully (run 47523708839), archive 70,616,377 bytes.
- Apply HotSpot GCC IPA-PTA, 256-bit preferred vector width, 32-byte loop/function alignment and loop-nest optimization. Extend full LTO to AWT/fontmanager; preserve existing source flags. Scope no-semantic-interposition to libjimage, not JNI/HotSpot globally.
- Omit demo build and remove two Graal placeholder modules, retain JVMCI. Add pinned source cache, exact-input audited compiled JDK cache and Buildx layer cache.
- Add targeted upstream jtreg regression tests and Xvfb graphical AWT test; add local runtime tuning profiles, native compiler comparison probe and more Java workloads. No forced GC/JIT flags; no PGO.
- Actual Zen 3 C2 and GC source tuning requires physical-machine measurements. GCC 15/16 support is an experimental CC/CXX path, not a validated alternate toolchain. R3 remains unvalidated until CI and real Minecraft tests.

## R2 optimization batch — unvalidated candidate

- R1 published successfully (run 47519500409); owner reports Minecraft works.
- Add private pinned static zlib-ng 2.3.3, Zen 3 O3, compatible API, upstream CTest, AVX512 disabled, corresponding source and license.
- Add full LTO and IPA-PTA for libjava, libzip, libjimage, libnet and libnio; promote libnet to O3. Verify actual compiler/link flags and static linkage.
- Remove US-unneeded locale module and selected developer modules; preserve Unicode, charsets and runtime APIs. Expand compression, PNG, locale, and dependency smoke tests.
- Increase ccache to 4 GB, record cache stats and JDK build duration, use previous compiler cache fallback. Add local A/B workload harness. Document all remaining source and compiler optimization experiments.
- R2 needs CI and real Minecraft validation; no measured performance gains claimed.

## Native dependency audit repair — 2026-12-05

- Run 47517469652 successfully compiled the complete optimized JDK in 18m38s, passed the compiler-command audit, generated the JRE and compact-header CDS archives, and passed all five Java smoke executions plus CDS and explicit logging checks. Publication was blocked only by standalone ldd resolving libjvm.so outside the Java launcher context.
- Scope LD_LIBRARY_PATH to the packaged runtime directories for ldd alone; reject genuinely unresolved dependencies and verify any resolved libjvm.so is from the packaged JRE. No change to the installed runtime or launcher environment.
- Preserve verified bootstrap and compiler caches when compilation/validation fails, without releasing unvalidated binaries.
- Full release pipeline and real Minecraft performance still require validation.

## First CI repair — 2026-12-05

- First run 47517059077 failed before compilation: container UID 1001 had no passwd entry, causing OpenJDK configure to reject an empty build-user. Register host UID/GID, preflight whoami, provide explicit build-user and USER fallback.
- Generate both compact-header CDS variants and test ZGC with compact headers and CDS; audit C/C++ translation units separately from assembly/PCH.
- No changes to Zen 3, O3, full LTO or linker GC settings. Replacement build not yet validated.

## Initial implementation — 2026-12-05 (unvalidated)

- Pinned the stable Temurin 25.0.5.1+2 source tag to d748fac9683a445a8d76c40f132a83604df82efb, verified against OpenJDK mirror.
- Added Debian 13/GCC 14+ native build with explicit Zen 3 targeting, HotSpot O3 and upstream full LTO plus section GC.
- Added exact-context O3 promotions for libzip and libjimage and opt-in unified logging patch.
- Added standalone jlink packaging with CDS, native/JIT/GC/crypto/ZIP/Unicode/instrumentation/AWT smoke tests, build reports, checksums and corresponding source.
- Added stable upstream detection with duplicate suppression, bootstrap/ccache caching and a single workflow.
- Preserved runtime APIs, full locale data pending compatibility tests, and diagnostic tools.
- No compiled binary or physical-hardware benchmark verified at authoring time.

R3 supplemental tooling (same consolidated commit): opt-in local allocator comparison, JIT/GC/perf profiling, application CDS and class-only AOT without method-profile training/replay, local jlink compression and GCC 15+ incremental LTO experiments. Weekly apt cache refresh. No speculative runtime defaults or global allocator changes.

R4 supplemental tooling in the same batch: isolated sequential full JRE variant runner, opt-in full tier1 build/test, effective JVM flag capture and report any excluded modules restored by jlink dependency closure.

R6 promoted directly at owner request; supersede R5 with a single main push. No claims of successful compilation yet.

R7 ELF inventory also identified lib/jexec and lib/jspawnhelper, two shipped native support executables in addition to the four bin launchers. All six receive the common native policy; the audit covers both locations. ProcessBuilder loopback smoke checks jspawnhelper. Signal/lookup exceptions explicitly override upstream global linker GC with --no-gc-sections and verify the last effective linker flag. Staged, not built.

R7 also includes an exported-symbol ABI gate using the actual published R6 runtime, pinned by release asset SHA-256. For the same upstream source commit, compare defined GLOBAL/WEAK/UNIQUE dynamic symbols and versioned names in every baseline shared library; reject missing libraries or symbols (except linker-generated end markers), record added/removed exports. Different upstream source commits are explicitly reported as skipped because deliberate upstream ABI evolution needs separate review. Local experimental minimal-debug images skip this baseline gate. Failure reports uploaded. New gate is staged, not executed. Static source-context checks against the pinned OpenJDK tag and synthetic GNU Make policy expansion passed without compiling anything.

R7 staged supplemental optimization: 90 l9 SVML entry points aligned to 32 bytes; all 36 source files checked, arithmetic unchanged. Add linked-symbol alignment audit, 18-operator vector smoke and paired throughput probe, additional JIT alignment/fill/prefetch trials and final targeted native/generated-code review. No build triggered.


## R8 C2 scheduling candidate

R8 introduces two independently reversible C2 local scheduling changes for AuthenticAMD family 19h model 44h (Rembrandt / Rembrandt-R). Prefer a ready primitive load only when existing priority, latency and input-count score tie during low-pressure scheduling with register-pressure tracking enabled. Compute speculative register-pressure deltas only when pressure scoring is active, and pack the two signed 16-bit deltas without sign contamination. Selected-node pressure updates, cache invalidation, graph dependencies, null-check and flag constraints remain unchanged. Both switches default off elsewhere and can be forced in CI. No PGO, no new heap/GC defaults, no post-register-allocation scheduling enablement, no GC barrier or arithmetic changes. R7 remains fallback; the ABI gate now pins the published R7 archive.
Mandatory interpreter/C2 differential test, four flag combinations, four collectors, two scheduling stress seeds and explicit C2 compilation proof. See docs/R8-C2-AUDIT.md. Uncompiled at staging; performance requires physical testing.
