import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import quality  # noqa: E402

LOG = """/w/services/audit/src/AuditService.csproj : warning NU1903: Package 'X' has a vulnerability
/w/libs/Common/ApiResponse.cs(4,11): warning CA1716: Rename namespace [/w/libs/Common/Common.csproj]
/w/services/audit/src/Program.cs(9,1): warning CA1506: Demasiado acoplado [/w/services/audit/src/AuditService.csproj]
"""


class QualityTests(unittest.TestCase):
    def test_solo_cuenta_avisos_del_codigo_del_servicio(self):
        found = [m.groups()[:4] for m in quality.WARNING.finditer(LOG)]
        self.assertEqual(found, [("services/audit/src/Program.cs", "9", "1", "CA1506")])


if __name__ == "__main__":
    unittest.main()
