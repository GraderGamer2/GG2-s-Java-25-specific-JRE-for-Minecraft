# Changelog

## Initial implementation — 2026-12-05 (unvalidated)

- Pinned the stable Temurin 25.0.5.1+2 source tag to d748fac9683a445a8d76c40f132a83604df82efb, verified against OpenJDK mirror.
- Added Debian 13/GCC 14+ native build with explicit Zen 3 targeting, HotSpot O3 and upstream full LTO plus section GC.
- Added exact-context O3 promotions for libzip and libjimage and opt-in unified logging patch.
- Added standalone jlink packaging with CDS, native/JIT/GC/crypto/ZIP/Unicode/instrumentation/AWT smoke tests, build reports, checksums and corresponding source.
- Added stable upstream detection with duplicate suppression, bootstrap/ccache caching and a single workflow.
- Preserved runtime APIs, full locale data pending compatibility tests, and diagnostic tools.
- No compiled binary or physical-hardware benchmark verified at authoring time.
