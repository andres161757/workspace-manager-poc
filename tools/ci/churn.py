#!/usr/bin/env python3
"""Code churn de un cambio y de los últimos 30 días, por entregable.

churn.py BASE [HEAD]  -> Markdown
churn del cambio  = líneas añadidas + borradas
retrabajo (30 d)  = líneas borradas / añadidas: cuánto de lo escrito se ha tirado o reescrito
"""
import re
import subprocess
import sys
from collections import Counter, defaultdict

IGNORED = re.compile(r"(packages\.lock\.json|package-lock\.json|\.png|\.svg|\.sln)$|^docs/")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def area(path):
    parts = path.split("/")
    return "/".join(parts[:2]) if parts[0] in ("services", "libs", "apps") else parts[0]


def numstat(*args):
    added, deleted, touched = Counter(), Counter(), defaultdict(int)
    for line in git(*args).splitlines():
        cols = line.split("\t")
        if len(cols) != 3 or cols[0] == "-" or IGNORED.search(cols[2]):
            continue
        added[area(cols[2])] += int(cols[0])
        deleted[area(cols[2])] += int(cols[1])
        touched[cols[2]] += 1
    return added, deleted, touched


def main(base, head="HEAD"):
    add, rem, _ = numstat("diff", "--numstat", "-M", f"{base}...{head}")
    month_add, month_rem, touched = numstat(
        "log", "--since=30.days", "--no-merges", "--no-renames", "--format=", "--numstat", head, "--", ".")
    total = sum(add.values()) + sum(rem.values())
    print(f"### Code churn\n\nEste cambio: **{total} líneas** (+{sum(add.values())} / -{sum(rem.values())})\n")
    print("| Zona | + | - | Churn | Retrabajo 30 días |\n|---|--:|--:|--:|--:|")
    for a in sorted(set(add) | set(rem), key=lambda a: -(add[a] + rem[a])):
        ratio = f"{month_rem[a] / month_add[a]:.0%}" if month_add[a] else "-"
        print(f"| `{a}` | {add[a]} | {rem[a]} | {add[a] + rem[a]} | {ratio} |")
    hot = [f for f in sorted(touched, key=lambda f: -touched[f]) if touched[f] > 2][:5]
    if hot:
        print("\nFicheros más modificados en 30 días: " + ", ".join(f"`{f}` ({touched[f]})" for f in hot))
    if total > 800:
        print("\n> :warning: Cambio grande (más de 800 líneas): mejor dividirlo.")


if __name__ == "__main__":
    main(*sys.argv[1:])
