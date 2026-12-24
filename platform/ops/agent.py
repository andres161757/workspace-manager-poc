"""Agente de despliegue: pregunta a GitHub qué debe estar en producción y lo aplica con Docker Compose.

Tira de GitHub en vez de recibir órdenes: no hay que abrir puertos ni dar acceso al servidor desde Actions.
"""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

import github

COMPOSE = ["docker", "compose", "-p", "wsm-prod", "-f", "/production/compose.yml",
           "--env-file", "/production/.env", "--env-file", "/state/versions.env"]
VERSIONS = Path("/state/versions.env")
TARGETS = Path("/state/targets.json")
done = set()


def log(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def versions():
    return dict(line.split("=", 1) for line in VERSIONS.read_text().split()) if VERSIONS.exists() else {}


def start(service, version):
    current = versions() | {f"{service.upper()}_VERSION": version}
    VERSIONS.write_text("".join(f"{k}={v}\n" for k, v in sorted(current.items())))
    subprocess.run([*COMPOSE, "up", "-d", "--no-deps", service], check=True, capture_output=True, text=True)


def healthy(service, seconds=90):
    """Tres respuestas correctas seguidas de /health antes de que acabe el plazo."""
    streak, deadline = 0, time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://{service}-service/health", timeout=3) as r:
                streak = streak + 1 if r.status == 200 else 0
        except OSError:
            streak = 0
        if streak == 3:
            return True
        time.sleep(2)
    return False


def status(deployment, state, text):
    log(f"#{deployment['id']} {deployment['description']}: {state} - {text}")
    github.api(f"deployments/{deployment['id']}/statuses", "POST",
               {"state": state, "description": text[:140], "auto_inactive": False})


def deploy(deployment):
    service, version = deployment["payload"]["service"], deployment["payload"]["version"]
    previous = versions().get(f"{service.upper()}_VERSION")
    status(deployment, "in_progress", f"Desplegando {version} (antes: {previous or 'nada'})")
    try:
        start(service, version)
        ok, reason = healthy(service), "no pasa /health"
    except subprocess.CalledProcessError as error:
        ok, reason = False, error.stderr.strip().splitlines()[-1]
    if ok:
        monitored = json.loads(TARGETS.read_text()) if TARGETS.exists() else []
        if service not in [t["labels"]["service"] for t in monitored]:
            monitored.append({"targets": [f"http://{service}-service/health"], "labels": {"service": service}})
            TARGETS.write_text(json.dumps(monitored))
        status(deployment, "success", f"{version} en {github.ENVIRONMENT}")
    else:
        if previous:
            start(service, previous)
        status(deployment, "failure", f"{reason}. Restaurada {previous}" if previous else reason)


def prepare():
    subprocess.run(["docker", "login", "ghcr.io", "-u", os.environ["GH_USER"], "--password-stdin"],
                   input=os.environ["GH_TOKEN"], text=True, check=True, capture_output=True)
    VERSIONS.touch()
    # identity y audit no crean la base de datos: tiene que existir antes
    query = "IF DB_ID('WorkSpaceManager') IS NULL CREATE DATABASE WorkSpaceManager"
    while subprocess.run(["sqlcmd", "-S", "db", "-U", "sa", "-C", "-Q", query], capture_output=True).returncode:
        time.sleep(3)


def main():
    prepare()
    log("Agente listo")
    while True:
        try:
            for deployment in sorted(github.deployments(), key=lambda d: d["id"]):
                if deployment["id"] in done:
                    continue
                if not github.statuses(deployment["id"]):
                    deploy(deployment)
                done.add(deployment["id"])
        except OSError as error:
            log(f"GitHub no responde: {error}")
        time.sleep(10)


if __name__ == "__main__":
    main()
