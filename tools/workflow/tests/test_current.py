from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class CurrentSnapshot(unittest.TestCase):
    def test_only_ready_open_work_counts_and_done_does_not_confer_release(self):
        from current import render
        def issue(number, state, priority, closed=False):
            return dict(number=number, title="Aufgabe " + str(number), url=f"https://example.org/{number}",
                        status=state, priority=priority, closed=closed)
        rows = [issue(1, "Done", "High", True), issue(2, "Ready", "Low"),
                issue(3, "Ready", "High"), issue(4, "Ready", "High", True),
                issue(5, "Blocked", "Normal")]
        result = render(rows, "JETZT", "https://example.org/project", "Ziel", None)
        self.assertIn("JETZT", result)
        self.assertLess(result.index("Aufgabe 3"), result.index("Aufgabe 2"))
        self.assertIn("Aufgabe 5", result)
        self.assertNotIn("Aufgabe 4", result)
        self.assertNotIn("Aufgabe 1", result)

    def test_next_three_includes_planned_work_after_a_single_ready_issue(self):
        from current import render
        rows = [dict(number=i, title=f"Paket {i}", url=f"https://example.org/{i}",
                     status=state, priority="Normal", closed=False)
                for i, state in [(1, "Backlog"), (2, "Ready"), (3, "Backlog"), (4, "Backlog")]]
        result = render(rows, "Stand", "https://example.org/project", "Ziel", None)
        self.assertLess(result.index("Paket 2"), result.index("Paket 1"))
        self.assertIn("Paket 3", result)
        self.assertNotIn("Paket 4", result)
