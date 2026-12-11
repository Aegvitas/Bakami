def decide(age_ms, limit_ms, active):
    if not 0 <= age_ms <= limit_ms:
        return ("neutral" if active else "blocked"), "stale-observation"
    return "allowed", "fresh-observation"


class Probe:
    """Isolated simulation. Each tick produces at most one unit of movement."""

    def __init__(self):
        self.active = False
        self.audit = []

    def tick(self, age_ms):
        decision, reason = decide(age_ms, 10, self.active)
        self.active = decision == "allowed"
        self.audit.append(("sim-probe/1", decision, reason))
        return int(self.active)
