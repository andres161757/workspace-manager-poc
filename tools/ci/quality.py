#!/usr/bin/env python3
"""Clean code con trinquete: los avisos de los analizadores no pueden subir respecto al presupuesto.

quality.py SERVICIO build.log [--update]
El presupuesto está en services/<servicio>/quality.json. Bajar el número es bienvenido; subirlo, no.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

WARNING = re.compile(r"/(services/[^(\n]+)\((\d+),(\d+)\): warning (\w+): (.*) \[")


def main(service, log, update=False):
    found = {m.groups() for m in WARNING.finditer(Path(log).read_text())
             if m[1].startswith(f"services/{service}/")}
    rules = Counter(f[3] for f in found)
    path = Path(f"services/{service}/quality.json")
    if update:
        path.write_text(json.dumps({"maxWarnings": len(found), "minCoverage": 0}, indent=2) + "\n")
    budget = json.loads(path.read_text())["maxWarnings"]
    ok = len(found) <= budget
    print(f"### Clean code: `{service}` {'✅' if ok else '❌'}\n\n{len(found)} avisos, máximo permitido {budget}\n")
    if found:
        print("| Regla | Avisos |\n|---|--:|")
        for rule, n in rules.most_common():
            print(f"| [{rule}](https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/{rule.lower()}) | {n} |")
    if not ok:
        print("\n" + "\n".join(f"- `{f}:{line}` {rule}: {text}" for f, line, _, rule, text in sorted(found)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], "--update" in sys.argv))
