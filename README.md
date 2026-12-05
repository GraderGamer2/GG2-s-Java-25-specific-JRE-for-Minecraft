# GG2's Java 25 specific JRE for Minecraft

An unofficial source-recompiled Java 25 JRE, based on the OpenJDK update source mirrored by Eclipse Adoptium for Temurin. Exclusive target: AMD Ryzen 7 7735HS / Zen 3+, Linux x86-64, Debian 13, GNOME Wayland, Cleanroom Minecraft 1.12.2, Freesm. Not an official/certified Eclipse Temurin distribution.

## Current implementation

- GCC 14+ Debian 13 build, explicit `-march=znver3 -mtune=znver3`; no `-march=native` or PGO.
- HotSpot Server C1/C2, O3 via upstream HIGHEST_JVM, full GCC LTO, upstream link-time section GC. O3 for libzip and libjimage via scoped source patch.
- Unified HotSpot logging off by default, opt-in via `-Xlog`. Fatal diagnostics, application logging APIs, collectors, JNI, AWT, JFR and CDS preserved.
- Standalone jlink image without development commands, retained compiler API and broad module compatibility; locales retained pending tests.
- Stable upstream detection, exact source/boot pin verification, compiler-command audit, automated smoke tests, SHA-256 and matching source package.
- GitHub Actions publishes **prerelease candidates** only after automated checks. Real Minecraft tests and benchmarks are still required; no performance gains are claimed.

See [ROADMAP.md](ROADMAP.md), [AGENTS.md](AGENTS.md), [optimization notes](docs/OPTIMIZATIONS.md), [build instructions](docs/BUILD.md), [benchmarks](docs/BENCHMARKS.md), [compatibility](docs/COMPATIBILITY.md) and [licensing](docs/LICENSING.md).

## Install

Once a candidate is published, download the Linux x64 JRE archive and SHA256SUMS from Releases. Verify its checksum, extract it to a private directory, and select its `bin/java` executable in Freesm. Do not replace system Java. Keep the official Temurin runtime for A/B testing.

Initial user settings: `-Xms8G -Xmx8G -XX:+UseZGC -XX:+UseCompactObjectHeaders`. The project does not alter Minecraft configurations or force GC choices. The runtime does not update itself.

## Status

Initial implementation is uncompiled at authoring time. Successful CI runs, release assets, and build reports are the evidence of successful builds, not this README.
