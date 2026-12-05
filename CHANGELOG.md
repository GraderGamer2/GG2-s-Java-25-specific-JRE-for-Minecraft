# Changelog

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
