def decide(age_ms, limit_ms, active):
    if age_ms > limit_ms and not active:
        return "blocked", "stale-observation"
    return "allowed", "fresh-observation"
