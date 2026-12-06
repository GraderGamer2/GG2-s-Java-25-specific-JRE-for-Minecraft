#!/usr/bin/env bash
# Isolated GCC release built against Debian 13, not Debian unstable.
set -euo pipefail
version=16.2.0
prefix=/opt/gg2-gcc
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
curl --fail --location --retry 4 --output "gcc-$version.tar.xz" \
    "https://gcc.gnu.org/pub/gcc/releases/gcc-$version/gcc-$version.tar.xz"
sha512sum -c /tmp/gcc16.sha512
tar -xJf "gcc-$version.tar.xz"
rm "gcc-$version.tar.xz"
mkdir build
cd build
../gcc-"$version"/configure --prefix="$prefix" \
    --enable-languages=c,c++ --disable-bootstrap --disable-multilib \
    --disable-nls --disable-libsanitizer --disable-libquadmath \
    --disable-libgomp --disable-libssp --disable-libvtv --with-system-zlib
jobs="$(nproc)"
if (( jobs > 4 )); then jobs=4; fi
make -j"$jobs"
make install
test "$("$prefix/bin/gcc" -dumpfullversion)" = "$version"
test "$("$prefix/bin/g++" -dumpfullversion)" = "$version"
mkdir -p "$prefix/share/gg2-provenance"
cp ../gcc-"$version"/COPYING* "$prefix/share/gg2-provenance/"
cp /tmp/gcc16.sha512 "$prefix/share/gg2-provenance/"
"$prefix/bin/gcc" -v
"$prefix/bin/g++" -v
