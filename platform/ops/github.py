"""Cliente mínimo de la API de GitHub (solo biblioteca estándar)."""
import json
import os
import urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "andres161757/workspace-manager-poc")
# Los despliegues e incidentes de antes del laboratorio son de "production" (contenedores en local)
ENVIRONMENT = os.environ.get("DEPLOY_ENVIRONMENT") or "laboratorio"


def api(path, method="GET", body=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "Accept": "application/vnd.github+json", "User-Agent": "workspace-manager-ops"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def pages(path):
    result, page = [], 1
    while True:
        chunk = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        result += chunk
        if len(chunk) < 100:
            return result
        page += 1


def deployments():
    return [d for d in pages(f"deployments?environment={ENVIRONMENT}") if isinstance(d["payload"], dict)
            and "service" in d["payload"]]


def statuses(deployment_id):
    return pages(f"deployments/{deployment_id}/statuses")
