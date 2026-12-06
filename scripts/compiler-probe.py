#!/usr/bin/env python3
"""Compare available GCC versions/flags; synthetic native probe, not a JVM benchmark."""
import argparse
import json
import pathlib
import subprocess
import tempfile
import time

SOURCE = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static uint32_t a[262144], b[262144];
__attribute__((noinline)) static uint64_t kernel(unsigned n) {
    uint64_t sum = 0;
    for (unsigned j=0;j<n;j++) {
        for (unsigned i=0;i<262144;i++) b[i]=(a[i]*31u+j)^i;
        for (unsigned i=0;i<262144;i++) sum+=b[i];
    }
    return sum;
}
int main(void) {
    for(unsigned i=0;i<262144;i++) a[i]=i*2654435761u;
    printf("%llu\n",(unsigned long long)kernel(512));
    return 0;
}
'''
FLAGS = ["-fipa-pta", "-fno-semantic-interposition", "-mprefer-vector-width=256",
         "-falign-functions=32", "-falign-loops=32", "-floop-nest-optimize",
         "-fno-plt", "-Wl,-z,pack-relative-relocs"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler", action="append", required=True)
    p.add_argument("--out", default="compiler-probe.json")
    args = p.parse_args()
    rows = []
    checksums = set()
    with tempfile.TemporaryDirectory() as temp:
        root = pathlib.Path(temp)
        src = root / "probe.c"
        src.write_text(SOURCE)
        exe = root / "probe"
        for cc in args.compiler:
            version = subprocess.check_output([cc, "--version"], text=True)
            major = int(subprocess.check_output([cc, "-dumpversion"], text=True).split(".")[0])
            variants = [[], *[[x] for x in FLAGS], FLAGS, ["-O2"], ["-O2", *FLAGS]]
            if major >= 15:
                cache = root / ("lto-" + str(major))
                cache.mkdir(exist_ok=True)
                variants += [[*FLAGS, "-flto-incremental=" + str(cache)]]
            for flags in variants:
                start = time.monotonic()
                subprocess.run([cc, "-O3", "-march=znver3", "-mtune=znver3",
                                "-flto=auto", *flags, str(src), "-o", str(exe)], check=True)
                compile_time = time.monotonic() - start
                incremental_rebuild = None
                if any(flag.startswith("-flto-incremental=") for flag in flags):
                    start = time.monotonic()
                    subprocess.run([cc, "-O3", "-march=znver3", "-mtune=znver3",
                                    "-flto=auto", *flags, str(src), "-o", str(exe)], check=True)
                    incremental_rebuild = time.monotonic() - start
                samples = []
                for _ in range(5):
                    start = time.monotonic()
                    checksum = subprocess.check_output([str(exe)], text=True).strip()
                    samples.append(time.monotonic() - start)
                    checksums.add(checksum)
                rows.append({"compiler": version, "flags": flags, "compile_seconds": compile_time,
                             "bytes": exe.stat().st_size, "samples_seconds": samples,
                             "incremental_rebuild_seconds": incremental_rebuild,
                             "checksum": checksum})
        if len(checksums) != 1:
            raise RuntimeError("Compiler probe checksum mismatch")
    pathlib.Path(args.out).write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
