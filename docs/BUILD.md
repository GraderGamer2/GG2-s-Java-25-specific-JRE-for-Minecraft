# Build and release

GitHub Actions uses ubuntu-latest and a Debian 13 Docker container with GCC 14+, no developer tools distributed. Build jobs limited to 2 for LTO memory pressure. Standard runner CPU must support core Zen 3 ISA features; the actual build and smoke tests are stronger checks but cannot establish Ryzen performance. Full LTO could hit RAM/disk/time limits; inspect logs and tune job count or resource usage before considering any LTO change.

Local from repo root (on a compatible Linux x86-64 Docker host):
```sh
python3 scripts/resolve.py
mkdir -p .cache/ccache
docker build --build-arg HOST_UID="$(id -u)" --build-arg HOST_GID="$(id -g)" -t gg2-java25 -f ci/Dockerfile .
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e CCACHE_DIR=/project/.cache/ccache -e CCACHE_MAXSIZE=4G -e CCACHE_COMPILERCHECK=content -v "$PWD:/project" gg2-java25 python3 scripts/build.py
(cd dist && sha256sum -c SHA256SUMS)
```

Resolver compares stable Temurin release tags against the Adoptium and OpenJDK source repositories; verifies initial pinned commit and boot digest, pins every resolved build to a SHA, and verifies the official bootstrap asset SHA-256. GitHub API/tag trust is not a cryptographic source signature; initial source tag is unsigned. New releases with changed patch contexts fail closed. Release metadata and package/toolchain versions are recorded in build-report.json. Debian tag and apt repositories are rolling within Debian 13, so the build is documented but not bit-reproducible. GitHub Actions caches bootstrap and compiler cache; bootstrap is always rehashed. Current revision is in upstream.json; bump revision when intentionally rebuilding an already published version. Existing published release is skipped, including manual runs. Source package contains exact patched source, original notices, build scripts and resolved metadata. Failed build/test does not reach release step.

Initial automation: push to main for build-related files, manual dispatch, daily upstream check; concurrency prevents parallel publication. Candidate releases are prereleases; they are not certified or real-Minecraft-validated.

The container registers the host UID/GID in passwd/group at image build time; CI verifies `whoami` before compilation. Configure also explicitly receives `--with-build-user=gg2` and a fallback USER environment variable. This fixes the first CI failure (unmapped UID 1001). The native audit applies to C/C++ translation units rather than assembly or precompiled-header generation.

On failed build/validation runs, CI attempts to save a checksum-verified bootstrap and available compiler cache for subsequent attempts. Cache failures are nonfatal and do not alter release gates. The first complete source compilation took 18m38s (run 47517469652); the initial dependency audit failed after successful Java smoke tests, so no release was published.

R2 uses CMake for the pinned zlib-ng dependency, runs its tests before integration, audits actual native library LTO and static zlib linkage. ccache is 4 GB and reports stats; previous compiler cache is eligible for a safe content-hashed partial restore. Whole compiled-image caching is still deferred pending exact input/provenance keying. R1 release remains published; R2 revision bump triggers one workflow.

R3 source cache retains shallow pinned Git objects and validates object integrity and commit before checkout. Buildx uses GHA layer caching; exact compiled JDK cache additionally checks image ID, patched tree, resolver input, lock, compiler versions, script hashes and archive SHA-256. Release smoke and targeted jtreg rerun on reuse. Cache retention and space remain subject to GitHub limits. GCC 14 remains default; local experimental builds may set CC/CXX to matching GCC 15/16 binaries installed within Debian 13. Do not mix Debian unstable runtime libs. The jtreg 8.3+1 binary is fetched from builds.shipilev.net over HTTPS and checked against the published SHA-1 list; SHA-256 recorded in report. This is not an independently pinned SHA-256 or source-built harness. A failed regression test blocks release. Full tier1 not yet implemented.

The Docker apt layer is refreshed weekly. For a local experimental GCC 15+ build, set CC/CXX and `GG2_EXPERIMENTAL_INCREMENTAL_LTO=1` to test `-flto-incremental`; release CI never sets this. `GG2_EXPERIMENTAL_JLINK_COMPRESSION=zip-1` (or zip-0/6/9) selects a local alternate module-image compression level for startup/size testing, never the release default. Exact compiled JDK cache hits are deliberately conservative and only applicable when no matching release exists. A published release still skips rebuilding.

R3 first run 47527830780 passed native build/audit, 69 zlib-ng tests, all runtime and Xvfb smoke, but rejected the provider's internal jtreg 8.3-dev+0 version string. The same checksum-verified 8.3+1 archive is accepted under exactly the reviewed internal labels 8.3+1 or 8.3-dev+0. Preflight uses the verified bootstrap JDK before compiling. JDK cache is created after compiler audit and runtime smoke, before jtreg; both smoke and jtreg remain required on every publication. Failure caches preserve source and audited images where possible and failed jtreg reports are uploaded for diagnosis.
