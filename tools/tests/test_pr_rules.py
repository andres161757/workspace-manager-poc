import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import pr_rules  # noqa: E402

BEFORE = {"maxWarnings": 5, "minCoverage": 30}


class PrRulesTests(unittest.TestCase):
    def test_exige_una_sola_etiqueta_de_version(self):
        self.assertEqual(pr_rules.label_errors(["semver:patch", "hotfix", "area:booking"]), [])
        self.assertEqual(pr_rules.label_errors(["release:none"]), [])
        self.assertEqual(len(pr_rules.label_errors(["area:booking"])), 1)
        self.assertEqual(len(pr_rules.label_errors(["semver:patch", "release:none"])), 1)

    def test_los_limites_de_calidad_se_pueden_endurecer(self):
        self.assertEqual(pr_rules.budget_errors("booking", BEFORE, BEFORE), [])
        self.assertEqual(pr_rules.budget_errors("booking", BEFORE, {"maxWarnings": 4, "minCoverage": 35}), [])

    def test_los_limites_de_calidad_no_se_pueden_relajar(self):
        self.assertEqual(len(pr_rules.budget_errors("booking", BEFORE, {"maxWarnings": 6, "minCoverage": 30})), 1)
        self.assertEqual(len(pr_rules.budget_errors("booking", BEFORE, {"maxWarnings": 5, "minCoverage": 29})), 1)


if __name__ == "__main__":
    unittest.main()
