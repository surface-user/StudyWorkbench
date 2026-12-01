"""Prepare or check the version of an unreleased StudyWorkbench build."""

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMVER = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
VERSION = re.compile(rf"^version: +({SEMVER})\+([1-9][0-9]*) *$", re.MULTILINE)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True, encoding="utf-8")


def parse_version(text):
    match = VERSION.search(text)
    if not match or len(re.findall(r"^version:", text, re.MULTILINE)) != 1:
        raise ValueError("Expected one version: MAJOR.MINOR.PATCH+BUILD in the root pubspec.yaml")
    return tuple(map(int, match[1].split("."))), int(match[2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare"])
    parser.add_argument("--bump", choices=["patch", "minor", "major"],
                        help="Update the root version from the latest formal tag")
    args = parser.parse_args()
    path = ROOT / "pubspec.yaml"
    raw = path.read_bytes()
    content = raw.decode("utf-8").replace("\r\n", "\n")
    number, build = parse_version(content)
    history = {}
    for tag in git("tag", "--list", "v*").splitlines():
        if re.fullmatch(rf"v{SEMVER}", tag):
            previous, previous_build = parse_version(git("show", f"{tag}:pubspec.yaml"))
            if tag != "v" + ".".join(map(str, previous)):
                raise ValueError(f"{tag} does not match its root pubspec.yaml")
            history[previous] = previous_build
    builds = [history[version] for version in sorted(history)]
    if any(first >= second for first, second in zip(builds, builds[1:])):
        raise ValueError("Formal tag history has non-increasing build numbers")
    if not history:
        if args.bump or (number, build) != ((1, 0, 0), 1):
            raise ValueError("The first official release must be 1.0.0+1")
    else:
        latest = max(history)
        if args.bump:
            part = ["major", "minor", "patch"].index(args.bump)
            number = (*latest[:part], latest[part] + 1, *((0,) * (2 - part)))
            build = builds[-1] + 1
        if number <= latest or build <= builds[-1]:
            raise ValueError("Both the version name and build number must increase")
    name = ".".join(map(str, number))
    if max(*number, build) > 65535:
        raise ValueError("Windows executable version fields must fit in 16 bits")
    if args.bump:
        updated = VERSION.sub(f"version: {name}+{build}", content)
        if b"\r\n" in raw:
            updated = updated.replace("\n", "\r\n")
        path.write_bytes(updated.encode("utf-8"))
    print(f"{name}+{build} (GitHub release tag: v{name})")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
