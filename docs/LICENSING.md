# Licensing and source

OpenJDK is distributed under GPL version 2 with the Classpath Exception where applicable; individual components and notices have their original licenses. Review https://openjdk.org/legal/gplv2+ce.html and upstream source LICENSE, ASSEMBLY_EXCEPTION and legal notices. All distributed runtime legal notices are retained. The release process includes the complete corresponding modified OpenJDK source, build/packaging scripts, patch and exact resolved source metadata with each binary release. This is an unofficial derived build, not an official or certified Eclipse Temurin release; no Eclipse Temurin marks are used to brand the output. GPLv2 obligations remain applicable, including to changes.

Optional private-only cleanup: run `bash scripts/remove-private-legal.sh /absolute/path/to/extracted-gg2-java25-zen3-minecraft` only for a personal installation. Never redistribute that stripped installation; the published artifacts retain legal notices.

R2 includes private static zlib-ng (zlib license); the pinned dependency source and LICENSE.md are bundled in corresponding-source and runtime legal/gg2.zlib-ng respectively. Do not remove these notices from public artifacts.

GCC 16.2.0 built from unmodified official source in CI, not distributed as a compiler executable in the JRE. Preserve GCC COPYING files (including runtime library exception) and exact upstream source URL/digest under legal/gg2.gcc-runtime. See https://www.gnu.org/licenses/gcc-exception-3.1.html. Keep full corresponding OpenJDK and zlib-ng source distribution as before.
