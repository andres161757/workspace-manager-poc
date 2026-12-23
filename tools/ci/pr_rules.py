#!/usr/bin/env python3
"""Reglas que tiene que cumplir un PR. pr_rules.py BASE [ETIQUETA...]

- Lleva una sola etiqueta de versión: sin ella, plan.py no publicaría el cambio y nadie se enteraría.
- No relaja quality.json respecto a BASE: el máximo de avisos solo baja y la cobertura mínima solo sube.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION_LABELS = ("semver:major", "semver:minor", "semver:patch", "release:none")


def label_errors(labels):
    found = [x for x in labels if x in VERSION_LABELS]
    if len(found) == 1:
        return []
    return [f"El PR necesita una sola etiqueta de versión ({', '.join(VERSION_LABELS)}). "
            f"Tiene: {', '.join(found) or 'ninguna'}. Al corregirla, relanza este trabajo."]


def budget_errors(service, before, after):
    errors = []
    if after["maxWarnings"] > before["maxWarnings"]:
        errors.append(f"{service}: maxWarnings sube de {before['maxWarnings']} a {after['maxWarnings']}")
    if after["minCoverage"] < before["minCoverage"]:
        errors.append(f"{service}: minCoverage baja de {before['minCoverage']} a {after['minCoverage']}")
    return errors


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def quality_errors(base):
    errors = []
    for path in git("ls-tree", "-r", "--name-only", base, "services/").splitlines():
        parts = path.split("/")
        if len(parts) != 3 or parts[2] != "quality.json":
            continue
        if (ROOT / path).exists():
            errors += budget_errors(parts[1], json.loads(git("show", f"{base}:{path}")),
                                    json.loads((ROOT / path).read_text()))
        elif (ROOT / "services" / parts[1]).exists():
            errors.append(f"{parts[1]}: falta quality.json")
    return errors


def main(base, *labels):
    errors = label_errors(labels) + quality_errors(base)
    print(f"### Reglas del PR {'❌' if errors else '✅'}\n")
    print("\n".join(f"- {e}" for e in errors) or "Etiqueta de versión y límites de calidad correctos")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
