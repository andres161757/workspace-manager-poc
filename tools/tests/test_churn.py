import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import churn  # noqa: E402


class ChurnTests(unittest.TestCase):
    def test_un_fichero_movido_cuenta_en_su_ruta_nueva(self):
        self.assertEqual(churn.destination("{old/Booking => services/booking/src}/Program.cs"),
                         "services/booking/src/Program.cs")
        self.assertEqual(churn.destination("services/booking/{src => }/Program.cs"), "services/booking/Program.cs")
        self.assertEqual(churn.destination("ci.yml => tools/ci.yml"), "tools/ci.yml")
        self.assertEqual(churn.destination("libs/DTOs/A.cs"), "libs/DTOs/A.cs")

    def test_mover_solo_suma_las_lineas_que_cambian(self):
        log = "2\t1\t{old => services/booking/src}/Program.cs\n5\t0\tservices/booking/src/Program.cs\n" \
              "-\t-\tdocs/x.png\n90\t0\t{old => docs}/x.md\n"
        with mock.patch.object(churn, "git", return_value=log):
            added, deleted, touched = churn.numstat("log")
        self.assertEqual((added, deleted), ({"services/booking": 7}, {"services/booking": 1}))
        self.assertEqual(touched, {"services/booking/src/Program.cs": 2})


if __name__ == "__main__":
    unittest.main()
