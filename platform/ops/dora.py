#!/usr/bin/env python3
"""Métricas DORA a partir de lo que ya registra GitHub: despliegues, PR e incidentes.

dora.py [--days 30] [--json FICHERO]   informe en Markdown
dora.py --serve                        las mismas métricas para Prometheus en :9100
"""
import argparse
import json
import re
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from statistics import mean, median

import github

META = re.compile(r"<!-- incident (\{.*?\}) -->")
finished, first_commits = {}, {}  # caché: un despliegue terminado y un PR fusionado ya no cambian


def when(text):
    return datetime.fromisoformat(re.sub(r"\.\d+", "", text).replace("Z", "+00:00"))


def first_commit(pr):
    if pr not in first_commits:
        first_commits[pr] = min(when(c["commit"]["author"]["date"]) for c in github.pages(f"pulls/{pr}/commits"))
    return first_commits[pr]


def collect():
    deployments = []
    for d in github.deployments():
        if d["id"] not in finished:
            states = {s["state"]: when(s["created_at"]) for s in reversed(github.statuses(d["id"]))}
            end = states.get("success") or states.get("failure") or states.get("error")
            if not end:
                continue
            finished[d["id"]] = {"id": d["id"], **d["payload"], "ok": "success" in states, "at": end}
        deployments.append(finished[d["id"]])
    incidents = []
    for issue in github.pages("issues?state=all&labels=incident"):
        match = META.search(issue["body"] or "")
        if match:
            meta = json.loads(match[1])
            if meta.get("environment", "production") != github.ENVIRONMENT:
                continue
            # El bot propone la causa por cercanía; manda la etiqueta, que se revisa al cerrar el incidente
            confirmed = any(label["name"] == "change-failure" for label in issue["labels"])
            incidents.append({"number": issue["number"], "service": meta["service"],
                              "deployment_id": meta["deployment_id"] if confirmed else None, "started": when(meta["started_at"]),
                              "resolved": when(meta["resolved_at"]) if meta["resolved_at"] else None})
    commits = {pr: first_commit(pr) for d in deployments for pr in d["prs"]}
    return deployments, incidents, commits


def compute(deployments, incidents, commits, days, now):
    since = now - timedelta(days=days)
    releases = [d for d in deployments if d["kind"] == "release" and d["at"] >= since]
    ok = [d for d in releases if d["ok"]]
    # Un cambio está entregado cuando llega a producción el último de sus servicios
    delivered = {}
    for d in ok:
        for pr in d["prs"]:
            delivered[pr] = max(delivered.get(pr, d["at"]), d["at"])
    lead = {pr: (at - commits[pr]).total_seconds() for pr, at in delivered.items()}
    blamed = {i["deployment_id"] for i in incidents}
    failed = [d for d in releases if not d["ok"] or d["id"] in blamed]
    recovery = {i["number"]: (i["resolved"] - i["started"]).total_seconds()
                for i in incidents if i["resolved"] and i["started"] >= since}
    return {
        "days": days,
        "deployments": len(ok),
        "deployments_per_week": len(ok) / (days / 7),
        "by_service": {s: sum(d["service"] == s for d in ok) for s in sorted({d["service"] for d in ok})},
        "lead_time": lead,
        "lead_time_median": median(lead.values()) if lead else None,
        "lead_time_mean": mean(lead.values()) if lead else None,
        "releases_finished": len(releases),
        "failed": [f"{d['service']} {d['version']}" for d in failed],
        "change_failure_rate": len(failed) / len(releases) if releases else None,
        "recovery": recovery,
        "mttr": mean(recovery.values()) if recovery else None,
        "open_incidents": sum(i["resolved"] is None for i in incidents),
    }


def human(seconds):
    if seconds is None:
        return "sin datos"
    return f"{seconds / 60:.1f} min" if seconds < 5400 else f"{seconds / 3600:.1f} h"


def markdown(m):
    cfr = "sin datos" if m["change_failure_rate"] is None else f"{m['change_failure_rate']:.1%}"
    lines = [f"## Métricas DORA: {github.ENVIRONMENT} (últimos {m['days']} días)", "", "| Métrica | Valor | Detalle |", "|---|---|---|",
             f"| Frecuencia de despliegue | {m['deployments']} ({m['deployments_per_week']:.1f} por semana) | "
             + ", ".join(f"{s}: {n}" for s, n in m["by_service"].items()) + " |",
             f"| Lead time for changes | {human(m['lead_time_median'])} (mediana) | "
             + ", ".join(f"#{pr}: {human(t)}" for pr, t in sorted(m["lead_time"].items())) + " |",
             f"| Change failure rate | {cfr} | {len(m['failed'])} de {m['releases_finished']}: "
             + (", ".join(m["failed"]) or "ninguno") + " |",
             f"| MTTR | {human(m['mttr'])} (media) | "
             + ", ".join(f"#{n}: {human(t)}" for n, t in sorted(m["recovery"].items())) + " |"]
    return "\n".join(lines)


def prometheus(m):
    rows = [("dora_deployments_per_week", "", m["deployments_per_week"]),
            ("dora_lead_time_seconds", "", m["lead_time_median"]),
            ("dora_change_failure_rate", "", m["change_failure_rate"]),
            ("dora_mttr_seconds", "", m["mttr"]), ("dora_open_incidents", "", m["open_incidents"])]
    rows += [("dora_deployments", f'{{service="{s}"}}', n) for s, n in m["by_service"].items()]
    return "".join(f"{name}{labels} {value}\n" for name, labels, value in rows if value is not None)


def serve(days):
    cache = {"at": 0, "text": ""}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if time.time() - cache["at"] > 120:
                try:
                    cache.update(text=prometheus(compute(*collect(), days, datetime.now(timezone.utc))), at=time.time())
                except OSError as error:
                    print("GitHub no responde:", error, flush=True)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(cache["text"].encode())

        def log_message(self, *_):
            pass

    HTTPServer(("", 9100), Handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--json")
    parser.add_argument("--serve", action="store_true")
    args = parser.parse_args()
    if args.serve:
        serve(args.days)
    else:
        metrics = compute(*collect(), args.days, datetime.now(timezone.utc))
        if args.json:
            json.dump(metrics, open(args.json, "w"), indent=2)
        print(markdown(metrics))
