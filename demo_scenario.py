"""Offline customer acceptance walkthrough; never contacts external providers."""
import json
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import crm_sync
import delivery
import escalation
import job_queue
import lifecycle as lc
import shadow_worker

SAMPLES = (
    ("billing", "Please refund my payment."),
    ("technical", "I cannot log in; the application reports an error."),
    ("general", "Where is my order?"),
)

def load_samples(path):
    """Load a stable sample set without deleting other cases or resetting their state."""
    return [
        lc.intake(path, uuid4().hex, message,
                  idempotency_key=f"relay-demo-v1:{category}")
        for category, message in SAMPLES
    ]

def run_demo():
    """Run an independent, disposable synthetic pilot with injected receivers."""
    checks = []
    def check(name, passed, evidence):
        checks.append({"check": name, "status": "PASS" if passed else "FAIL",
                       "evidence": evidence})

    with TemporaryDirectory(prefix="relay-acceptance-") as directory:
        db = str(Path(directory) / "demo.sqlite")
        cases = []
        for category, message in SAMPLES:
            case = lc.intake(db, uuid4().hex, message, async_shadow=True,
                             idempotency_key=f"demo:{category}")
            cases.append((case, category))
        check("Customer intake", lc.summary(db)["pending"] == 3, "Three synthetic cases")
        first, category = cases[0]
        repeated = lc.intake(db, uuid4().hex, first["message"], async_shadow=True,
                             idempotency_key=f"demo:{category}")
        check("Retry-safe integration", repeated == first and lc.summary(db)["pending"] == 3,
              "Repeated event returns original case; no duplicate")

        outcomes = [shadow_worker.run_once(db) for _ in cases]
        check("Background AI shadow", outcomes == ["succeeded"] * 3 and
              job_queue.summary(db)["succeeded"] == 3 and len(lc.shadow_predictions(db)) == 3,
              "Three durable jobs, three persisted advisory predictions")
        simulated_clock = max(datetime.fromisoformat(c["created"]) for c, _ in cases) + timedelta(hours=25)
        check("SLA escalation", escalation.scan(db, 24, simulated_clock) == 3,
              "Simulated clock: 25 hours after intake, target 24 hours")

        for case, category in cases:
            lc.approve(db, case["id"], category, "Synthetic operator")
            lc.resolve(db, case["id"], "Synthetic resolution")
        check("Human review and resolution", lc.summary(db)["resolved"] == 3,
              "Three scripted human decisions; three resolved cases")

        # Inject a receiver that accepted a notification but lost the response.
        received = set()
        def lose_response(payload):
            received.add(payload["case_id"])
            raise TimeoutError("Synthetic lost response")

        key = first["id"]
        uncertain = delivery.deliver(db, key, lose_response) == "unknown"
        blocked = False
        try:
            delivery.deliver(db, key, lambda payload: received.add(payload["case_id"]))
        except ValueError:
            blocked = True
        reconciled = delivery.reconcile(db, key, 1, "unknown", "received",
                                        "synthetic-receiver-record", sender_stopped=True)
        check("Ambiguous delivery recovery", uncertain and blocked and
              reconciled == "accepted" and key in received,
              "Mock receiver; retry blocked; verified synthetic receipt recorded")
        for case, _ in cases[1:]:
            delivery.deliver(db, case["id"], lambda payload: received.add(payload["case_id"]))
        check("Notification outbox", len(received) == 3 and
              len([r for r in delivery.receipts(db) if r["status"] == "accepted"]) == 3,
              "Three mock receiver acceptances; no external network calls")

        for case, _ in cases:
            crm_sync.sync(db, case["id"], lambda payload: "mock-crm-" + payload["case_id"])
        check("CRM reconciliation", len([r for r in crm_sync.records(db) if r["external_id"]]) == 3,
              "Three mocked CRM receipts")
        with closing(lc.connect(db)) as conn:
            events = conn.execute("SELECT count(*) FROM case_events").fetchone()[0]
        check("Audit and persisted state", events == 9 and
              all(r["status"] == "resolved" for r in escalation.queue(db)),
              f"{events} lifecycle events; escalation history retained")
    return {
        "scope": "Synthetic isolated local acceptance exercise; no live integrations or customer data",
        "passed": all(c["status"] == "PASS" for c in checks),
        "checks": checks,
    }

def main():
    report = run_demo()
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
