import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "versioning"))
import plan  # noqa: E402


class PlanTests(unittest.TestCase):
    def test_salto_de_version_segun_la_etiqueta_mas_alta(self):
        self.assertEqual(plan.bump((1, 2, 3), []), (1, 2, 4))
        self.assertEqual(plan.bump((1, 2, 3), ["semver:patch", "semver:minor"]), (1, 3, 0))
        self.assertEqual(plan.bump((1, 2, 3), ["semver:major", "area:web"]), (2, 0, 0))

    def test_compara_versiones_como_numeros(self):
        self.assertGreater(plan.version("booking-v1.10.0"), plan.version("booking-v1.9.0"))


if __name__ == "__main__":
    unittest.main()
