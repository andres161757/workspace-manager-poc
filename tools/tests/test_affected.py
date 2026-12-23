import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import affected  # noqa: E402


class AffectedTests(unittest.TestCase):
    def test_un_servicio_no_arrastra_a_los_demas(self):
        self.assertEqual(affected.affected(["services/booking/src/Program.cs"]), ["booking"])

    def test_una_libreria_arrastra_a_quien_la_usa(self):
        self.assertEqual(affected.affected(["libs/DTOs/BookingDTOs.cs"]), ["audit", "booking", "identity", "space"])

    def test_las_pruebas_no_publican_version(self):
        files = ["services/booking/tests/Unit/X.cs", "libs/Testing/ServiceFactory.cs"]
        self.assertIn("booking", affected.affected(files))
        self.assertEqual(affected.affected(files, runtime=True), [])

    def test_el_presupuesto_de_calidad_no_publica_version(self):
        self.assertEqual(affected.affected(["services/booking/quality.json"], runtime=True), [])
        self.assertEqual(affected.affected(["services/booking/Dockerfile"], runtime=True), ["booking"])

    def test_la_documentacion_no_afecta(self):
        self.assertEqual(affected.affected(["README.md", "docs/x.md"]), [])


if __name__ == "__main__":
    unittest.main()
