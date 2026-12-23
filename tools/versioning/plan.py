#!/usr/bin/env python3
"""Calcula qué servicios publican versión y cuál es la siguiente.

Compara cada servicio con su último tag (booking-v1.2.0). El salto lo marca la etiqueta semver:* de los PR.
plan.py [--rc SERVICIO]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import affected  # noqa: E402

ORDER = ["semver:patch", "semver:minor", "semver:major"]


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


def last_tag(service):
    tags = [t for t in run("git", "tag", "--list", f"{service}-v*").split() if "-rc." not in t]
    return max(tags, key=lambda t: version(t), default=None)


def version(tag):
    return tuple(int(x) for x in tag.rsplit("-v", 1)[1].split("."))


def bump(current, labels):
    major, minor, patch = current
    level = max((ORDER.index(x) for x in labels if x in ORDER), default=0)
    return [(major, minor, patch + 1), (major, minor + 1, 0), (major + 1, 0, 0)][level]


def pull_requests(service, tag):
    paths = [f"services/{service}/src", f"services/{service}/Dockerfile", *affected.EVERYTHING,
             *(f"libs/{x}" for x in affected.libs_of(service, runtime=True))]
    log = run("git", "log", "--format=%s", *([f"{tag}..HEAD"] if tag else ["HEAD"]), "--", *paths)
    return sorted({int(n) for n in re.findall(r"\(#(\d+)\)$", log, re.M)})


def labels_of(pr):
    return json.loads(run("gh", "pr", "view", str(pr), "--json", "labels", "-q", "[.labels[].name]"))


def plan(rc=None):
    result = []
    for service in [rc] if rc else affected.SERVICES:
        tag = last_tag(service)
        if tag and not rc and service not in affected.affected(affected.changed(tag), runtime=True):
            continue
        prs = pull_requests(service, tag)
        labels = [label for pr in prs for label in labels_of(pr) if label != "release:none"]
        if tag and not rc and prs and not any(x in ORDER for x in labels):
            continue
        new = ".".join(map(str, bump(version(tag), labels) if tag else (1, 0, 0)))
        if rc:
            n = len(run("git", "tag", "--list", f"{service}-v{new}-rc.*").split()) + 1
            new += f"-rc.{n}"
        result.append({"service": service, "version": new, "previous": tag or "", "prs": prs})
    return result


if __name__ == "__main__":
    print(json.dumps(plan(sys.argv[2] if "--rc" in sys.argv else None)))
