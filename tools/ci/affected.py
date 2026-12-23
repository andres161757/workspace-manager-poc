#!/usr/bin/env python3
"""Decide qué entregables afecta un cambio, siguiendo las ProjectReference de los csproj.

affected.py BASE [HEAD] [--runtime]
--runtime ignora lo que no llega a la imagen (pruebas, documentación, pipeline).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVICES = sorted(p.name for p in (ROOT / "services").iterdir() if (p / "Dockerfile").exists())
EVERYTHING = ("Directory.Build.props",)
PIPELINE = (".github/workflows/ci.yml", "tools/ci/", ".editorconfig", ".dockerignore")


def references(csproj: Path, seen=None) -> set[str]:
    """Librerías de libs/ que usa un proyecto, directa o indirectamente."""
    seen = set() if seen is None else seen
    for ref in re.findall(r'ProjectReference Include="([^"]+)"', csproj.read_text()):
        target = (csproj.parent / ref.replace("\\", "/")).resolve()
        parts = target.relative_to(ROOT).parts
        if parts[0] == "services" and parts[1] != csproj.relative_to(ROOT).parts[1]:
            sys.exit(f"ERROR: {csproj.relative_to(ROOT)} referencia a otro servicio: {target.name}")
        if parts[0] == "libs" and parts[1] not in seen:
            seen.add(parts[1])
            references(target, seen)
    return seen


def libs_of(service: str, runtime: bool) -> set[str]:
    pattern = "src/*.csproj" if runtime else "**/*.csproj"
    return set().union(*(references(p) for p in (ROOT / "services" / service).glob(pattern)))


def affected(files: list[str], runtime: bool = False) -> list[str]:
    result = set()
    for service in SERVICES:
        libs = libs_of(service, runtime)
        own = f"services/{service}/"
        for f in files:
            if f.startswith(own) and not (runtime and f.startswith(own + "tests/")):
                result.add(service)
            elif f.startswith("libs/") and f.split("/")[1] in libs:
                result.add(service)
            elif f in EVERYTHING or (not runtime and f.startswith(PIPELINE)):
                result.add(service)
    return sorted(result)


def changed(base: str, head: str = "HEAD") -> list[str]:
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...{head}"],
                         cwd=ROOT, check=True, capture_output=True, text=True).stdout
    return out.split()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    print(json.dumps(affected(changed(*args), "--runtime" in sys.argv)))
