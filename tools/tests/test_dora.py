import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

os.environ.setdefault("GH_TOKEN", "-")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "platform/ops"))
import dora  # noqa: E402

NOW = datetime(2026, 1, 31, tzinfo=timezone.utc)


def ago(hours):
    return NOW - timedelta(hours=hours)


def deployment(i, hours, kind="release", ok=True, prs=(), service="booking"):
    return {"id": i, "service": service, "version": f"1.{i}.0", "kind": kind, "ok": ok, "at": ago(hours), "prs": prs}


class DoraTests(unittest.TestCase):
    def setUp(self):
        deployments = [deployment(1, 10, prs=[7]), deployment(2, 8, prs=[7, 8], service="audit"),
                       deployment(3, 6), deployment(4, 5, ok=False), deployment(5, 4, kind="rollback"),
                       deployment(6, 24 * 40)]
        incidents = [{"number": 20, "service": "booking", "deployment_id": 3, "started": ago(5), "resolved": ago(4)},
                     {"number": 21, "service": "audit", "deployment_id": None, "started": ago(3), "resolved": ago(0)},
                     {"number": 22, "service": "audit", "deployment_id": None, "started": ago(1), "resolved": None}]
        self.m = dora.compute(deployments, incidents, {7: ago(12), 8: ago(9)}, 28, NOW)

    def test_frecuencia_solo_cuenta_versiones_que_llegaron_a_produccion(self):
        self.assertEqual(self.m["deployments"], 3)
        self.assertEqual(self.m["deployments_per_week"], 0.75)

    def test_lead_time_hasta_el_ultimo_servicio_del_cambio(self):
        self.assertEqual(self.m["lead_time"], {7: 4 * 3600, 8: 3600})

    def test_cfr_suma_despliegues_fallidos_y_los_que_causan_incidente(self):
        self.assertEqual(self.m["change_failure_rate"], 0.5)

    def test_mttr_ignora_incidentes_abiertos(self):
        self.assertEqual(self.m["mttr"], 2 * 3600)
        self.assertEqual(self.m["open_incidents"], 1)

    def test_solo_culpa_al_despliegue_si_se_mantiene_la_etiqueta(self):
        body = '<!-- incident {"service": "audit", "started_at": "2026-01-01T10:00:00Z", ' \
               '"resolved_at": null, "deployment_id": 9, "environment": "laboratorio"} -->'
        issues = [{"number": 1, "body": body, "labels": [{"name": "incident"}, {"name": "change-failure"}]},
                  {"number": 2, "body": body, "labels": [{"name": "incident"}]}]
        with mock.patch.object(dora.github, "deployments", return_value=[]), \
                mock.patch.object(dora.github, "pages", return_value=issues):
            _, incidents, _ = dora.collect()
        self.assertEqual([i["deployment_id"] for i in incidents], [9, None])

    def test_separa_los_incidentes_por_entorno(self):
        meta = '{"service": "audit", "started_at": "2026-01-01T10:00:00Z", "resolved_at": null, "deployment_id": 9%s}'
        issues = [{"number": n, "body": f"<!-- incident {meta % extra} -->", "labels": []}
                  for n, extra in ((1, ""), (2, ', "environment": "laboratorio"'))]
        for environment, expected in (("production", [1]), ("laboratorio", [2])):
            with mock.patch.object(dora.github, "ENVIRONMENT", environment), \
                    mock.patch.object(dora.github, "deployments", return_value=[]), \
                    mock.patch.object(dora.github, "pages", return_value=issues):
                self.assertEqual([i["number"] for i in dora.collect()[1]], expected)

    def test_sin_datos_no_inventa_ceros(self):
        empty = dora.compute([], [], {}, 30, NOW)
        self.assertIsNone(empty["change_failure_rate"])
        self.assertIn("sin datos", dora.markdown(empty))


if __name__ == "__main__":
    unittest.main()
