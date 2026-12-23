#!/usr/bin/env python3
"""Cobertura de líneas del código propio del servicio. coverage.py SERVICIO CARPETA_RESULTADOS"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main(service, results):
    lines = {}
    for report in Path(results).rglob("coverage.cobertura.xml"):
        for cls in ET.parse(report).getroot().iter("class"):
            name = cls.get("filename")
            if "/obj/" in name or "libs/" in name:
                continue
            for line in cls.iter("line"):
                key = (name, line.get("number"))
                lines[key] = lines.get(key, False) or int(line.get("hits")) > 0
    pct = 100 * sum(lines.values()) / len(lines) if lines else 0
    minimum = json.loads(Path(f"services/{service}/quality.json").read_text())["minCoverage"]
    print(f"### Cobertura unitaria: `{service}` {'✅' if pct >= minimum else '❌'}\n\n"
          f"{pct:.1f} % de {len(lines)} líneas (mínimo {minimum} %)")
    return 0 if pct >= minimum else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
