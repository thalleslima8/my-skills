"""Resolve the immutable platform manifest digest of the runner image (CI only).

Reads the official registry through `docker buildx imagetools`, picks the
manifest for one platform, pulls it by digest and checks that the engine
reports the same digest. Prints a JSON record. It changes no repository file.
"""
import json
import subprocess
import sys
from pathlib import Path

PIN = Path(__file__).resolve().parents[2] / "core/runner-image.json"


def run(*argv):
    return subprocess.run(argv, check=True, capture_output=True, text=True).stdout


def main():
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    ref = f"{pin['source']}:{pin['tag']}"
    os_name, arch = pin["platform"].split("/")
    index = json.loads(run("docker", "buildx", "imagetools", "inspect", ref, "--raw"))
    found = [m for m in index.get("manifests", [])
             if m.get("platform", {}).get("os") == os_name
             and m.get("platform", {}).get("architecture") == arch
             and "variant" not in m.get("platform", {})
             and "unknown" != m.get("platform", {}).get("os")]
    if len(found) != 1:
        raise SystemExit(f"expected one {pin['platform']} manifest, found {len(found)}")
    digest = found[0]["digest"]
    image = f"{pin['source']}@{digest}"
    run("docker", "pull", "--quiet", image)
    repo_digests = json.loads(run("docker", "image", "inspect", image, "--format",
                                  "{{json .RepoDigests}}"))
    short = image.removeprefix("docker.io/library/")  # the engine prints the short name
    if short not in repo_digests and image not in repo_digests:
        raise SystemExit(f"engine reports {repo_digests}, not {image}")
    print(json.dumps({"source": pin["source"], "tag": pin["tag"], "platform": pin["platform"],
                      "digest": digest, "image": image, "verified_by": "docker pull by digest, "
                      "RepoDigests match"}, indent=2))


if __name__ == "__main__":
    sys.exit(main())
