import os
import sys
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("GH_TOKEN", "-")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "platform/ops"))
import incident_bot as bot  # noqa: E402


class IncidentBotTests(unittest.TestCase):
    def test_cierra_un_ticket_que_github_aun_no_lista(self):
        calls = []

        def api(path, method="GET", body=None):
            calls.append((method, path, body))
            return {"number": 41, "html_url": "url", "body": (body or {}).get("body")}

        with mock.patch.object(bot.github, "api", api), mock.patch.object(bot.github, "pages", return_value=[]), \
                mock.patch.object(bot.github, "deployments", return_value=[]):
            bot.fire("space", "2026-12-24T13:24:05Z")
            bot.fire("space", "2026-12-24T13:24:05Z")  # Alertmanager puede repetir el aviso
            bot.resolve("space", "2026-12-24T13:24:15Z")

        self.assertEqual([(m, p) for m, p, _ in calls],
                         [("POST", "issues"), ("POST", "issues/41/comments"), ("PATCH", "issues/41")])
        self.assertIn('"resolved_at": "2026-12-24T13:24:15Z"', calls[-1][2]["body"])
        self.assertEqual(bot.opened, {})


if __name__ == "__main__":
    unittest.main()
