import unittest
from guard import decide


class GuardContract(unittest.TestCase):
    def test_fresh_may_start(self):
        self.assertEqual(decide(5, 10, False), ("allowed", "fresh-observation"))

    def test_stale_cannot_start(self):
        self.assertEqual(decide(11, 10, False), ("blocked", "stale-observation"))
