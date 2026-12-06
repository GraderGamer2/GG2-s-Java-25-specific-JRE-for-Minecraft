#!/usr/bin/env bash
# Local, opt-in GCC 15/16 compiler construction on Debian 13; no PGO.
# Usage: bash scripts/build-gcc.sh /path/gcc-15.x.y.tar.xz VERIFIED_SHA256 /private/absolute/prefix
set -euo pipefail
[[ $# == 3 ]] || { echo "Usage: $0 gcc-source.tar.xz verified-sha256 private-prefix" >&2; exit 2; }
archive="$(realpath "$1")"
sha="$2"
prefix="$(realpath -m "$3")"
[[ "$sha" =~ ^[a-fA-F0-9]{64}$ ]] || { echo 'Supply independently verified SHA-256' >&2; exit 2; }
[[ "$prefix" != / && "$prefix" != /usr && "$prefix" != /usr/local && "$prefix" != /opt && ! -e "$prefix" ]] || { echo 'Choose a new private compiler prefix' >&2; exit 2; }
[[ "$EUID" != 0 ]] || { echo 'Run as non-root' >&2; exit 2; }
. /etc/os-release
[[ "$ID" == debian && "$VERSION_ID" == 13 && "$(uname -m)" == x86_64 ]]
name="$(basename "$archive" .tar.xz)"
[[ "$name" =~ ^gcc-(15|16)\.[0-9]+\.[0-9]+$ ]] || { echo 'Expected official GCC 15/16 source archive' >&2; exit 2; }
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
tar -xJf "$archive" -C "$work"
mkdir "$work/build"
cd "$work/build"
# Dependencies: Debian stable build-essential, libgmp-dev, libmpfr-dev,
# libmpc-dev, flex, bison, texinfo, zlib1g-dev, binutils and xz-utils.
"$work/$name/configure" --prefix="$prefix" --enable-languages=c,c++ \
  --disable-multilib --disable-bootstrap --disable-nls --disable-libsanitizer \
  --disable-libquadmath --disable-libgomp --with-system-zlib
make -j"${GG2_GCC_JOBS:-4}"
make install
"$prefix/bin/gcc" --version
"$prefix/bin/g++" --version
echo "Experimental compiler ready. Use CC/CXX for an isolated local JDK build."
