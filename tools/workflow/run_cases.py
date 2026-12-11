"""Run a package's observable acceptance cases and emit JUnit for the controller."""
import argparse
import importlib.util
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET


def run(issue, count, output):
    if issue < 1 or count not in range(3, 6):
        raise ValueError("Positive Issue-Nummer und drei bis fünf Kriterien erforderlich.")
    root = Path.cwd()
    source = root / "tests/packages" / f"test_issue_{issue}.py"
    if not source.is_file() or output.exists():
        raise ValueError("Fallmodul fehlt oder Ergebnisdatei existiert bereits.")
    spec = importlib.util.spec_from_file_location(f"bakami_issue_{issue}", source)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(root))
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    class_name = f"Package{issue}"
    case_class = getattr(module, class_name)
    if not isinstance(case_class, type) or not issubclass(case_class, unittest.TestCase):
        raise ValueError(f"{class_name} muss die vereinbarten Verhaltenstests enthalten.")
    suite = ET.Element("testsuite", name=class_name, tests=str(count))
    passed = True
    for i in range(1, count + 1):
        method = f"test_ac_{i}"
        case = ET.SubElement(suite, "testcase", classname=class_name, name=method)
        result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([case_class(method)]))
        if result.skipped:
            kind, detail = "skipped", result.skipped[0][1]
        elif result.errors:
            kind, detail = "error", result.errors[0][1]
        elif result.failures:
            kind, detail = "failure", result.failures[0][1]
        elif result.testsRun != 1 or result.expectedFailures or result.unexpectedSuccesses:
            kind, detail = "error", "Kriterium wurde nicht regulär erfolgreich ausgeführt."
        else:
            continue
        ET.SubElement(case, kind).text = detail
        passed = False
    with output.open("xb") as stream:
        ET.ElementTree(suite).write(stream, encoding="utf-8", xml_declaration=True)
    return 0 if passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    sys.exit(run(options.issue, options.count, options.output))
