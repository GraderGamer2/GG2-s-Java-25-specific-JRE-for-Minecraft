#!/usr/bin/env bash
set -euo pipefail
jdk="$(realpath "$1")"
jre="$(realpath "$2")"
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"$jdk/bin/javac" -d "$tmp" "$here/Smoke.java" "$here/SmokeAgent.java"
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
"$jre/bin/java" -Xshare:on -version
"$jre/bin/java" -Xshare:on -XX:+UseCompactObjectHeaders -version
"$jre/bin/java" -Xshare:on -XX:+UseCompactObjectHeaders -XX:+UseZGC -version
"$jre/bin/java" -Xlog:gc=info -XX:+UseG1GC -version > "$tmp/log" 2>&1
grep -q 'Using G1' "$tmp/log"
"$jre/bin/java" -Xlog:disable -version
test -f "$jre/lib/libawt_xawt.so"
for lib in "$jre/lib/server/libjvm.so" "$jre/lib/libawt_xawt.so" "$jre/lib/libfontmanager.so"; do
    ldd "$lib" > "$tmp/ldd"
    if grep -q 'not found' "$tmp/ldd"; then cat "$tmp/ldd"; exit 1; fi
done
echo 'All runtime smoke checks passed.'
