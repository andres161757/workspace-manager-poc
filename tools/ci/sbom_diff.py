#!/usr/bin/env python3
"""Cambios entre dos SBOM CycloneDX. sbom_diff.py SERVICIO ANTES.json DESPUES.json"""
import json
import sys


def load(path):
    data = json.load(open(path))
    result = {}
    for c in data.get("components", []):
        if c.get("type") == "library":
            ids = [x.get("license", {}).get("id") or x.get("expression", "") for x in c.get("licenses", [])]
            result[c["name"]] = (c.get("version", "?"), ", ".join(filter(None, ids)) or "-")
    return result


def main(service, before, after):
    old, new = load(before), load(after)
    rows = [("añadida", n, "-", new[n][0]) for n in sorted(new.keys() - old.keys())]
    rows += [("eliminada", n, old[n][0], "-") for n in sorted(old.keys() - new.keys())]
    rows += [("cambia", n, old[n][0], new[n][0]) for n in sorted(old.keys() & new.keys()) if old[n][0] != new[n][0]]
    print(f"### SBOM: `{service}`\n\n{len(new)} componentes, {len(rows)} cambios\n")
    if rows:
        print("| | Dependencia | Antes | Ahora |\n|---|---|---|---|")
        print("\n".join(f"| {a} | `{n}` | {o} | {v} |" for a, n, o, v in rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
