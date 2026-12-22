"""FDE interview exercise: rehearse a customer SLA change on disposable data.

No external calls, credentials, UI dependencies, or existing database needed.
The optional warning-policy check assesses a candidate-authored extension; it is
not part of the delivered application and is never required by normal CI.
"""
import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import escalation
import lifecycle as lc
import sla

CLOCK = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)
FIXTURE = (
    ("open-25h", 25, None),
    ("open-10h", 10, None),
    ("open-8h", 8, None),
    ("open-7h", 7, None),
    ("resolved-6h", 20, 6),
    ("resolved-9h", 20, 9),
)


def stamp(at):
    return at.isoformat()


def seed(path):
    """Use the actual lifecycle service with a frozen clock, not fabricated rows."""
    for key, age, resolved_after in FIXTURE:
        created = CLOCK - timedelta(hours=age)
        with patch("lifecycle.now", return_value=stamp(created)):
            lc.intake(path, key, "Synthetic support request", async_shadow=False,
                      idempotency_key=f"interview:{key}")
        if resolved_after is not None:
            with patch("lifecycle.now", return_value=stamp(created + timedelta(hours=1))):
                lc.approve(path, key, "general", "Synthetic operator")
            with patch("lifecycle.now", return_value=stamp(created + timedelta(hours=resolved_after))):
                lc.resolve(path, key, "Synthetic resolution")


def snapshot(path):
    with closing(lc.connect(path)) as conn, conn:
        conn.execute("BEGIN")
        return {
            "cases": [dict(r) for r in conn.execute("SELECT * FROM cases ORDER BY id")],
            "events": [dict(r) for r in conn.execute("SELECT * FROM case_events ORDER BY event_id")],
            "outbox": [dict(r) for r in conn.execute("SELECT * FROM notification_outbox ORDER BY case_id")],
        }


def run_lab():
    """Execute a before/after what-if and prove the change preserves lifecycle state."""
    with TemporaryDirectory(prefix="relay-interview-") as directory:
        path = str(Path(directory) / "interview.sqlite")
        seed(path)
        original = snapshot(path)
        old = sla.measure(original["cases"], 24, CLOCK)
        first = escalation.scan(path, 24, CLOCK)
        new = sla.measure(original["cases"], 8, CLOCK)
        added = escalation.scan(path, 8, CLOCK)
        repeated = escalation.scan(path, 8, CLOCK)
        history = {r["case_id"]: r["target_hours"] for r in escalation.queue(path)}
        after = snapshot(path)
        checks = {
            "old_policy_metrics": old == {"met": 2, "missed": 0, "overdue": 1,
                                          "open": 4, "attainment": 100.0},
            "new_policy_what_if": new == {"met": 1, "missed": 1, "overdue": 2,
                                          "open": 4, "attainment": 50.0},
            "new_escalation_only": first == 1 and added == 1,
            "repeat_scan_no_duplicate": repeated == 0,
            "boundary_and_history": history == {"open-25h": 24, "open-10h": 8},
            "lifecycle_unchanged": original == after,
        }
        return {
            "scope": "Synthetic customer change rehearsal; resolved metrics are what-if only.",
            "clock": stamp(CLOCK),
            "cases": len(original["cases"]),
            "before_24h": old,
            "what_if_8h": new,
            "new_escalations": {"old_policy": first, "new_policy": added, "repeat": repeated},
            "first_detection_target_hours": history,
            "checks": checks,
            "passed": all(checks.values()),
        }


def warning_fixture():
    """Additional boundary cases for the optional candidate-authored policy."""
    rows = []
    for key, age, resolved_after in FIXTURE:
        created = CLOCK - timedelta(hours=age)
        rows.append({
            "id": key,
            "created": stamp(created),
            "status": "resolved" if resolved_after is not None else "pending",
            "resolved": stamp(created + timedelta(hours=resolved_after)) if resolved_after is not None else None,
        })
    rows.extend([
        {"id": "open-6h", "created": stamp(CLOCK - timedelta(hours=6)),
         "status": "routed", "resolved": None},
        {"id": "open-5h", "created": stamp(CLOCK - timedelta(hours=5)),
         "status": "pending", "resolved": None},
        {"id": "resolved-within-window", "created": stamp(CLOCK - timedelta(hours=7)),
         "status": "resolved", "resolved": stamp(CLOCK - timedelta(hours=4))},
    ])
    return rows


def check_warning(policy):
    """Run disclosed acceptance checks for sla.warning_cases, without changing the repo."""
    if not callable(policy):
        return {"status": "NOT_IMPLEMENTED", "checks": {},
                "instruction": "Implement sla.warning_cases as specified in docs/interview-lab.md."}
    import copy
    checks = {}

    def evaluate(label, rows, target, warning, expected):
        baseline = copy.deepcopy(rows)
        try:
            result = policy(rows, target, warning, CLOCK)
            checks[label] = isinstance(result, list) and result == expected and rows == baseline
        except Exception:
            checks[label] = False

    # Includes exact deadline and exact warning start, excludes late/resolved.
    evaluate("two_hour_boundary", warning_fixture(), 8, 2,
             ["open-6h", "open-7h", "open-8h"])
    evaluate("one_hour_boundary", list(reversed(warning_fixture())), 8, 1,
             ["open-7h", "open-8h"])
    evaluate("no_cases", [], 8, 2, [])
    evaluate("none_in_window", warning_fixture(), 24, 2, [])
    for label, target, warning in (
        ("zero_target_rejected", 0, 1),
        ("zero_warning_rejected", 8, 0),
        ("warning_exceeds_target_rejected", 8, 9),
    ):
        try:
            policy(warning_fixture(), target, warning, CLOCK)
        except ValueError:
            checks[label] = True
        except Exception:
            checks[label] = False
        else:
            checks[label] = False
    return {"status": "PASS" if all(checks.values()) else "FAIL", "checks": checks}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-warning", action="store_true",
                        help="Assess the optional candidate-authored warning policy.")
    args = parser.parse_args(argv)
    if args.check_warning:
        result = check_warning(getattr(sla, "warning_cases", None))
        print(json.dumps(result, indent=2))
        return {"PASS": 0, "FAIL": 1, "NOT_IMPLEMENTED": 2}[result["status"]]
    result = run_lab()
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
