# Compatibility

Required: Cleanroom, Forge, Mixin/MixinBooter, LWJGL/JNI, Celeritas, Distant Horizons, TimeWalk, arbitrary resource packs/mods, instrumentation, reflection, dynamic class loading, Unicode, cryptography, networking and graphical dependencies. Linux AWT X11 libraries remain even on Wayland. Test actual graphical Minecraft and all required mods separately; CI headless AWT is not a desktop validation. Keep broad modules and locales until verified. jdk.compiler module retained for dynamic compiler APIs but javac removed; selected developer modules/commands excluded. Restore any module if a real mod needs it. Native Linux dependencies must be installed on the system. No system Java changes.

CI smoke test checks JNI, Java instrumentation, C1/C2 warmup arithmetic, ZIP, AES, UTF-8, NIO, font/AWT, loopback networking, GC allocation/collection with G1/ZGC/Shenandoah/Parallel, ZGC + compact-header invocation, CDS normal/compact and explicit unified logging. These tests are not exhaustive jtreg or TCK. Do not represent the build as official Temurin or certified Java SE.

The Java 25 jlink CDS plugin emits ordinary and non-compressed-oop archives; the build additionally dumps classes_coh.jsa and classes_nocoops_coh.jsa using the packaged runtime. Smoke tests explicitly exercise compact headers with ZGC and CDS together.
