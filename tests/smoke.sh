#!/usr/bin/env bash
set -euo pipefail
jdk="$(realpath "$1")"
jre="$(realpath "$2")"
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$jdk/bin/javac" --add-modules jdk.incubator.vector -d "$tmp" "$here/Smoke.java" "$here/SmokeAgent.java" "$here/DesktopSmoke.java" "$here/NativeCoverageSmoke.java" "$here/VectorMathProbe.java"
printf 'Premain-Class: SmokeAgent\n' > "$tmp/manifest"
"$jdk/bin/jar" --create --file "$tmp/agent.jar" --manifest "$tmp/manifest" -C "$tmp" SmokeAgent.class
gcc -shared -fPIC -O3 -march=znver3 -I"$jdk/include" -I"$jdk/include/linux" "$here/smoke.c" -o "$tmp/libsmoke.so"
for gc in UseG1GC UseZGC UseShenandoahGC UseParallelGC; do
    "$jre/bin/java" -Xms256m -Xmx512m -Xbatch -XX:+"$gc" \
        -Djava.awt.headless=true --enable-native-access=ALL-UNNAMED \
        -javaagent:"$tmp/agent.jar" -cp "$tmp" Smoke "$tmp/libsmoke.so"
done
"$jre/bin/java" -Xms256m -Xmx512m -XX:+UseZGC -XX:+UseCompactObjectHeaders \
    -Djava.awt.headless=true --enable-native-access=ALL-UNNAMED \
    -javaagent:"$tmp/agent.jar" -cp "$tmp" Smoke "$tmp/libsmoke.so"
# Exercise the actual Zen 3 maximum AVX level even on an AVX512 CI host.
"$jre/bin/java" -Xms256m -Xmx512m -Xbatch -XX:UseAVX=2 -XX:+UseZGC -XX:+UseCompactObjectHeaders \
    -Djava.awt.headless=true --enable-native-access=ALL-UNNAMED \
    -javaagent:"$tmp/agent.jar" -cp "$tmp" Smoke "$tmp/libsmoke.so"
xvfb-run -a "$jre/bin/java" -Djava.awt.headless=false -cp "$tmp" DesktopSmoke
# Exercise the signal interposer with the exact packaged libjsig preloaded,
# RMI loopback, FFM lookup and vector math at the target CPU's AVX ceiling.
timeout 90 env LD_PRELOAD="$jre/lib/libjsig.so" "$jre/bin/java" -Xms128m -Xmx512m \
    -Xbatch -XX:UseAVX=2 -XX:+UseZGC -XX:+UseCompactObjectHeaders \
    --add-modules jdk.incubator.vector --enable-native-access=ALL-UNNAMED \
    -cp "$tmp" NativeCoverageSmoke
timeout 180 "$jre/bin/java" -Xms128m -Xmx512m -Xbatch -XX:UseAVX=2 -XX:+UseZGC \
    -XX:+UseCompactObjectHeaders --add-modules jdk.incubator.vector -cp "$tmp" VectorMathProbe
"$jre/bin/keytool" -help > "$tmp/keytool-help" 2>&1
"$jre/bin/jcmd" -l > "$tmp/jcmd-list"
"$jre/bin/jfr" help > "$tmp/jfr-help"
"$jre/bin/java" -Xshare:on -version
"$jre/bin/java" -Xshare:on -XX:+UseCompactObjectHeaders -version
"$jre/bin/java" -Xshare:on -XX:+UseCompactObjectHeaders -XX:+UseZGC -version
"$jre/bin/java" -Xlog:gc=info -XX:+UseG1GC -version > "$tmp/log" 2>&1
grep -q 'Using G1' "$tmp/log"
"$jre/bin/java" -Xlog:disable -version
# The static zlib-ng archive must not introduce an external libz dependency.
test -f "$jre/legal/gg2.zlib-ng/LICENSE.md"
if readelf -d "$jre/lib/libzip.so" | grep -E '\(NEEDED\).*\[libz\.so'; then
    echo 'Unexpected dynamic zlib dependency' >&2; exit 1
fi
"$jre/bin/java" --list-modules > "$tmp/modules"
for module in jdk.localedata jdk.editpad jdk.internal.ed jdk.jstatd jdk.hotspot.agent jdk.graal.compiler jdk.graal.compiler.management; do
    if grep -q "^$module@" "$tmp/modules"; then echo "Unexpected module: $module" >&2; exit 1; fi
done
test -f "$jre/lib/libawt_xawt.so"
for lib in "$jre/lib/server/libjvm.so" "$jre/lib/libawt_xawt.so" "$jre/lib/libawt.so" "$jre/lib/libfontmanager.so" "$jre/lib/libjava.so" "$jre/lib/libzip.so" "$jre/lib/libjimage.so" "$jre/lib/libnio.so" "$jre/lib/libnet.so" "$jre/lib/libverify.so" "$jre/lib/libjli.so" "$jre/lib/libjavajpeg.so" "$jre/lib/liblcms.so" "$jre/lib/libawt_headless.so" "$jre/lib/libsplashscreen.so"; do
    # Standalone ldd does not inherit the JVM's already-loaded libjvm.so.
    # Resolve dependencies using only the packaged Java library directories
    # plus the system loader defaults. Do not change the launch environment.
    LD_LIBRARY_PATH="$jre/lib/server:$jre/lib" ldd "$lib" > "$tmp/ldd"
    if grep -q 'not found' "$tmp/ldd"; then
        printf 'Unresolved dependency in %s\n' "$lib" >&2
        cat "$tmp/ldd" >&2
        exit 1
    fi
    if grep -q 'libjvm\.so =>' "$tmp/ldd"; then
        resolved="$(awk '$1 == "libjvm.so" && $2 == "=>" {print $3; exit}' "$tmp/ldd")"
        if [[ "$(realpath -- "$resolved")" != "$jre/lib/server/libjvm.so" ]]; then
            printf 'Unexpected JVM dependency in %s: %s\n' "$lib" "$resolved" >&2
            exit 1
        fi
    fi
done
echo 'All runtime smoke checks passed.'
