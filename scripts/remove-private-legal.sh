#!/usr/bin/env bash
# Optional, local personal installation only. Never run on distributed archives.
set -euo pipefail
if [[ $# != 1 ]]; then echo "Usage: bash $0 /path/to/extracted-gg2-jre" >&2; exit 2; fi
root="$(realpath -- "$1")"
[[ -x "$root/bin/java" && -f "$root/release" && -d "$root/legal" && ! -L "$root/legal" ]]
grep -q 'IMPLEMENTOR="GG2"' "$root/release"
rm -rf -- "$root/legal"
