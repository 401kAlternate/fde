from datetime import datetime, timezone

def measure(cases, target_hours, now=None):
    if target_hours <= 0:
        raise ValueError("Positive SLA required")
    now = now or datetime.now(timezone.utc)
    met = missed = overdue = open_count = 0
    for case in cases:
        start = datetime.fromisoformat(case["created"])
        if case["status"] == "resolved":
            hours = (datetime.fromisoformat(case["resolved"]) - start).total_seconds()/3600
            if hours <= target_hours:
                met += 1
            else:
                missed += 1
        else:
            open_count += 1
            if (now-start).total_seconds()/3600 > target_hours:
                overdue += 1
    return {"met":met,"missed":missed,"overdue":overdue,"open":open_count,
            "attainment":100*met/(met+missed) if met+missed else None}
