"""Convierte las alertas de Alertmanager en tickets (GitHub Issues) y los cierra al recuperarse."""
import json
import re
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

import github

META = re.compile(r"<!-- incident (\{.*?\}) -->")
SUSPECT_WINDOW = timedelta(hours=1)
opened = {}  # tickets abiertos por este proceso: GitHub tarda unos segundos en incluirlos en la lista


def when(text):
    """Fecha ISO (con o sin nanosegundos) a datetime."""
    return datetime.fromisoformat(re.sub(r"\.\d+", "", text).replace("Z", "+00:00"))


def suspect(service, started):
    """Último despliegue correcto del servicio en la hora anterior a la alerta."""
    for d in github.deployments():  # del más nuevo al más antiguo
        if d["payload"]["service"] != service:
            continue
        for s in github.statuses(d["id"]):
            if s["state"] == "success" and timedelta(0) <= started - when(s["created_at"]) <= SUSPECT_WINDOW:
                return d
    return None


def open_incident(service):
    if service in opened:
        return opened[service]
    for issue in github.pages("issues?state=open&labels=incident"):
        match = META.search(issue["body"] or "")
        meta = json.loads(match[1]) if match else {}
        if meta.get("service") == service and meta.get("environment", "production") == github.ENVIRONMENT:
            return issue, meta
    return None, None


def fire(service, started):
    if open_incident(service)[0]:
        return
    cause = suspect(service, when(started))
    release = cause if cause and cause["payload"]["kind"] == "release" else None
    meta = {"service": service, "environment": github.ENVIRONMENT, "started_at": started, "resolved_at": None,
            "deployment_id": release["id"] if release else None}
    text = (f"Posible causa: despliegue de **{cause['description']}**, menos de una hora antes. "
            f"Volver atrás: *Actions > Desplegar una versión publicada*. "
            f"Si al analizarlo la causa es otra, quitar la etiqueta `change-failure`.") if cause else "Sin despliegues recientes."
    issue = github.api("issues", "POST", {
        "title": f"[INC] {service} no responde", "labels": ["incident", f"area:{service}"]
        + (["change-failure"] if release else []),
        "body": f"Alerta de Prometheus: `/health` de **{service}** falla en `{github.ENVIRONMENT}`.\n\nInicio: {started}\n\n{text}\n\n"
                f"<!-- incident {json.dumps(meta)} -->"})
    opened[service] = issue, meta
    print("abierto", issue["html_url"], flush=True)


def resolve(service, ended):
    issue, meta = open_incident(service)
    if not issue:
        print("sin ticket abierto para", service, flush=True)
        return
    meta["resolved_at"] = ended
    minutes = (when(ended) - when(meta["started_at"])).total_seconds() / 60
    github.api(f"issues/{issue['number']}/comments", "POST",
               {"body": f"Servicio recuperado: {ended}. Tiempo de recuperación: **{minutes:.1f} min**."})
    github.api(f"issues/{issue['number']}", "PATCH", {
        "state": "closed", "state_reason": "completed",
        "body": META.sub(lambda _: f"<!-- incident {json.dumps(meta)} -->", issue["body"])})
    opened.pop(service, None)
    print("cerrado", issue["html_url"], flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        code = 200
        try:
            for alert in json.loads(self.rfile.read(int(self.headers["Content-Length"])))["alerts"]:
                service = alert["labels"]["service"]
                if alert["status"] == "firing":
                    fire(service, alert["startsAt"])
                else:
                    resolve(service, alert["endsAt"])
        except OSError as error:
            print("error", error, flush=True)
            code = 503  # Alertmanager lo reintenta
        self.send_response(code)
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("", 9000), Handler).serve_forever()
