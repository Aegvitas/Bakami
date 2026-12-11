from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

RUNNER = Path(__file__).resolve().parents[1] / "run_cases.py"
FIXTURE = """import unittest
class Package17(unittest.TestCase):
    def test_ac_1(self):
        self.assertEqual(4+3, 7)
    def test_ac_2(self):
        self.assertTrue(True)
    def test_ac_3(self):
        self.assertEqual('profile', 'profile')
"""


class CaseRunner(unittest.TestCase):
    def exercise(self, source):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            folder = root / "tests/packages"
            folder.mkdir(parents=True)
            (folder / "test_issue_17.py").write_text(source, encoding="utf-8")
            report = root / "evidence.xml"
            process = subprocess.run([sys.executable, "-I", "-B", str(RUNNER), "--issue", "17",
                                      "--count", "3", "--output", str(report)], cwd=root, capture_output=True)
            return process.returncode, ET.parse(report).getroot() if report.exists() else None

    def test_exact_case_names_observed(self):
        result, xml = self.exercise(FIXTURE)
        self.assertEqual(result, 0)
        self.assertEqual([x.get("classname") + "::" + x.get("name") for x in xml.findall("testcase")],
                         ["Package17::test_ac_1", "Package17::test_ac_2", "Package17::test_ac_3"])

    def test_skipped_and_failed_criteria_block_completion(self):
        code = FIXTURE.replace("self.assertTrue(True)", 'self.skipTest("kein Board")').replace("4+3, 7", "4+3, 8")
        result, xml = self.exercise(code)
        self.assertNotEqual(result, 0)
        self.assertIsNotNone(xml.find("./testcase/skipped"))
        self.assertIsNotNone(xml.find("./testcase/failure"))
