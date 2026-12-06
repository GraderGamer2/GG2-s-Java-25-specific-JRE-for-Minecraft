# Compatibility

Required: Cleanroom, Forge, Mixin/MixinBooter, LWJGL/JNI, Celeritas, Distant Horizons, TimeWalk, arbitrary resource packs/mods, instrumentation, reflection, dynamic class loading, Unicode, cryptography, networking and graphical dependencies. Linux AWT X11 libraries remain even on Wayland. Test actual graphical Minecraft and all required mods separately; CI headless AWT is not a desktop validation. Keep broad modules and locales until verified. jdk.compiler module retained for dynamic compiler APIs but javac removed; selected developer modules/commands excluded. Restore any module if a real mod needs it. Native Linux dependencies must be installed on the system. No system Java changes.

CI smoke test checks JNI, Java instrumentation, C1/C2 warmup arithmetic, ZIP, AES, UTF-8, NIO, font/AWT, loopback networking, GC allocation/collection with G1/ZGC/Shenandoah/Parallel, ZGC + compact-header invocation, CDS normal/compact and explicit unified logging. These tests are not exhaustive jtreg or TCK. Do not represent the build as official Temurin or certified Java SE.

The Java 25 jlink CDS plugin emits ordinary and non-compressed-oop archives; the build additionally dumps classes_coh.jsa and classes_nocoops_coh.jsa using the packaged runtime. Smoke tests explicitly exercise compact headers with ZGC and CDS together.

Standalone ldd checks use a command-scoped library search path pointing to the packaged lib/server and lib directories, because libjvm.so is normally loaded by Java before AWT loads. Missing dependencies still fail the gate and any libjvm.so resolution must match the packaged runtime. No permanent LD_LIBRARY_PATH is required for Freesm or added to the runtime. Run 47517469652 passed Java smoke executions and CDS checks before the original standalone ldd false failure.

R2 changes: jdk.localedata removed (java.base contains US locale data; Unicode and jdk.charsets retained); jdk.editpad, jdk.internal.ed, jdk.jstatd, jdk.hotspot.agent removed. Non-US date/number/collation formatting may fall back to US or root. Keep R1 if mods require those modules. Private zlib-ng is static; system libraries may still use Debian zlib. Expanded Java smoke includes raw and wrapped deflate, several compression levels, PNG, and US locale; tests do not replace upstream jtreg or graphical Cleanroom validation.

R3 removes empty Graal compiler placeholders only, not JVMCI itself. Adds graphical AWT/Swing test using Xvfb, expanded ldd and upstream targeted tests. The Xvfb test does not establish actual Wayland/LWJGL compatibility. Any removed module required by a mod must be restored. R3 retains R2 as fallback.

R4 packs ELF relative relocations, intentionally targeting Debian 13 (not older glibc distributions). R4 keeps debug and major runtime modules by default; optional local minimal-debug build may remove debugger functionality and must be tested separately. Extra image codec/ICC smoke and upstream image tests guard the wider native LTO. R3 is a fallback. No Minecraft settings changed.

R5 requires GCC 16.2.0 and links C++ runtime statically as supported by OpenJDK configure, preserving Debian 13 glibc target. Each dynamically linked runtime ELF is checked with ldd -v using packaged Java library directories plus normal system lookup; reject unresolved libraries/symbol versions and compiler prefix paths. This does not prove all dlopen paths or actual Minecraft compatibility. GCC 16 build and new LTO targets remain unvalidated until CI completes.

R6 keeps AVX512 sorting implementation for runtime dispatch on capable CPUs but excludes that translation unit from LTO; AVX2 implementation receives LTO for Zen 3 target. Adds sorting checks. No system allocator, game settings, collector defaults or language semantics changed. Full candidate remains uncompiled.

A separate forced UseAVX=2 smoke invocation uses ZGC, compact headers and Xbatch on CI, even if the runner supports AVX512. Integer sort checks compare exact results against independent boxed-object sorting. These tests do not replace a real Ryzen machine or prove the intrinsic is always selected.
