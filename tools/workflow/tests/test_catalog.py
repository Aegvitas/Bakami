import unittest
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))


class EvidenceRows(unittest.TestCase):
    def test_verified_slice_needs_run_profile_and_commit(self):
        from check_catalog import validate_trace
        row = dict(anforderungs_id="G-001", teilziel="Zeitbezug", status="geprüft",
                   issue="", pr="", commit="", testfall="", testebene="", profil="",
                   evidenz="", manifest_sha256="", restumfang="Andere Profile offen")
        with self.assertRaises(ValueError):
            validate_trace([row], {"G-001"})

    def test_two_scopes_of_one_requirement_remain_distinct(self):
        from check_catalog import validate_trace
        rows = [dict(anforderungs_id="G-001", teilziel="Zeitbezug", status="spezifiziert",
                     issue="", pr="", commit="", testfall="", testebene="", profil=p,
                     evidenz="", manifest_sha256="", restumfang="") for p in ("sim-a", "sim-b")]
        validate_trace(rows, {"G-001"})
        with self.assertRaises(ValueError):
            validate_trace(rows + rows[:1], {"G-001"})
