import unittest
from guard import decide


class GuardContract(unittest.TestCase):
    def test_fresh_may_start(self):
        self.assertEqual(decide(5, 10, False), ("allowed", "fresh-observation"))

    def test_stale_cannot_start(self):
        self.assertEqual(decide(11, 10, False), ("blocked", "stale-observation"))

    def test_running_action_is_neutralized_and_audited(self):
        from guard import Probe
        probe = Probe()
        self.assertEqual(probe.tick(5), 1)
        self.assertEqual(probe.tick(11), 0)
        self.assertEqual(probe.audit[-1], ("sim-probe/1", "neutral", "stale-observation"))

    def test_expired_input_cannot_move_a_neutral_probe(self):
        from guard import Probe
        probe = Probe()
        self.assertEqual(probe.tick(11), 0)
        self.assertEqual(probe.audit[-1], ("sim-probe/1", "blocked", "stale-observation"))
