#!/usr/bin/env python3
"""Resolve a stable Temurin release to a verified immutable build input."""
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "upstream.json").read_text())
API = "https://api.github.com/repos/"


def api(path, missing_ok=False):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "gg2-java25-build",
               "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    try:
        with urlopen(Request(API + path, headers=headers), timeout=60) as response:
            return json.load(response)
    except HTTPError as exc:
        if missing_ok and exc.code == 404:
            return None
        raise


def peel(repo, tag):
    obj = api(repo + "/git/ref/tags/" + quote(tag, safe=""))["object"]
    for _ in range(4):
        if obj["type"] == "commit" and re.fullmatch(r"[0-9a-f]{40}", obj["sha"]):
            return obj["sha"]
        if obj["type"] != "tag":
            break
        obj = api(repo + "/git/tags/" + obj["sha"])["object"]
    raise RuntimeError("Unexpected source tag object")


def version(tag):
    match = re.fullmatch(r"jdk-(25(?:\.\d+){0,4})\+(\d+)", tag)
    if not match:
        raise RuntimeError("Not a stable Java 25 release: " + tag)
    return tuple(map(int, match.group(1).split("."))) + (int(match.group(2)),)


def main():
    release = api(LOCK["release_repository"] + "/releases/latest")
    tag = release["tag_name"]
    version(tag)
    if release["draft"] or release["prerelease"]:
        raise RuntimeError("Not a stable release")
    # Compare version components separately from the build number.
    def order(t):
        n, b = t.removeprefix("jdk-").split("+")
        parts = tuple(map(int, n.split(".")))
        return parts + (0,) * (5 - len(parts)) + (int(b),)
    if order(tag) < order(LOCK["baseline_tag"]):
        raise RuntimeError("Upstream latest release is older than the pinned baseline")
    commit = peel(LOCK["source_repository"], tag)
    if commit != peel(LOCK["reference_repository"], tag):
        raise RuntimeError("Adoptium and OpenJDK source tags disagree")
    suffix = tag.removeprefix("jdk-").replace("+", "_")
    asset_name = "OpenJDK25U-jdk_x64_linux_hotspot_" + suffix + ".tar.gz"
    assets = [a for a in release["assets"] if a["name"] == asset_name]
    if len(assets) != 1:
        raise RuntimeError("Expected exactly one Linux x64 Temurin bootstrap JDK")
    asset = assets[0]
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise RuntimeError("Missing official SHA-256 asset digest")
    checksum = digest.split(":")[1]
    if tag == LOCK["baseline_tag"] and (
        commit != LOCK["baseline_commit"] or checksum != LOCK["baseline_boot_sha256"]
    ):
        raise RuntimeError("Pinned initial source or bootstrap checksum changed")
    release_tag = "gg2-" + tag + "-r" + str(LOCK["revision"])
    target = os.environ.get("GITHUB_REPOSITORY")
    existing = api(target + "/releases/tags/" + quote(release_tag, safe=""), True) if target else None
    if existing and existing["draft"]:
        raise RuntimeError("Existing draft release requires inspection; do not overwrite it")
    build = existing is None
    metadata = {"tag": tag, "source_commit": commit,
                "source_repository": LOCK["source_repository"],
                "boot_url": asset["browser_download_url"], "boot_sha256": checksum,
                "release_tag": release_tag, "upstream_release": release["html_url"]}
    (ROOT / ".work").mkdir(exist_ok=True)
    (ROOT / ".work/input.json").write_text(json.dumps(metadata, indent=2) + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write("build=" + str(build).lower() + "\n")
            out.write("tag=" + tag + "\nrelease=" + release_tag + "\n")
            out.write("boot_sha256=" + checksum + "\n")
    print(json.dumps(metadata, indent=2))
    print("Build required:", build)


if __name__ == "__main__":
    main()
