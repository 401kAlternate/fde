"""FDE decision packet: frozen synthetic evaluation and review-capacity replay.

No customer records, provider calls, or routing changes. A synthetic pass
would only permit a discussion of controlled shadow validation, not promotion.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

import candidate_classifier as candidate
import evaluation_lab
import shadow_evaluation
from triage import CATEGORIES, classify


@dataclass(frozen=True)
class Policy:
    version: str = "relay-release-policy-v1"
    min_accuracy: float = 0.95
    min_recall: float = 0.90
    min_support: int = 15
    max_recall_regression: float = 0.0


POLICY = Policy()
DATASETS = (
    ("regression_v1", evaluation_lab.FIXTURE),
    ("challenge_v2", shadow_evaluation.CHALLENGE),
)
ATTENTION_ORDER = {"low_evidence": 0, "close_margin": 1, "standard_review": 2}


def read_fixture(path):
    """Validate the exact bytes used, not a later re-read of a mutable file."""
    path = Path(path)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Fixture checksum mismatch")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if reader.fieldnames != ["id", "message", "expected_category"]:
        raise ValueError("Invalid fixture columns")
    seen_ids, seen_messages, rows = set(), set(), []
    for row in reader:
        key, message, expected = (row.get("id"), row.get("message"), row.get("expected_category"))
        normalized = (message or "").strip().casefold()
        if (None in row or not key or key.strip() != key or key in seen_ids
                or not normalized or normalized in seen_messages or len(message) > 10000
                or expected not in CATEGORIES):
            raise ValueError("Invalid or duplicate fixture example")
        seen_ids.add(key)
        seen_messages.add(normalized)
        rows.append(row)
    if not rows:
        raise ValueError("Empty fixture")
    return rows, digest


def pair_rows(rows, incumbent=classify, challenger=candidate.predict):
    pairs = []
    for row in rows:
        old = incumbent(row["message"])
        old = old[0] if isinstance(old, tuple) else old
        new = challenger(row["message"])
        margin = new.get("margin")
        if (old not in CATEGORIES or new.get("category") not in CATEGORIES
                or new.get("attention") not in ATTENTION_ORDER
                or isinstance(margin, bool) or not isinstance(margin, (int, float))
                or not math.isfinite(margin) or not 0 <= margin <= 1
                or new.get("version") != candidate.VERSION or new.get("requires_review") is not True):
            raise ValueError("Invalid or incompatible model output")
        pairs.append({"id": row["id"], "expected": row["expected_category"], "incumbent": old,
                      "candidate": new["category"], "attention": new["attention"], "margin": margin})
    return pairs


def priority(pair):
    # Prediction-time information ONLY. Fixture order is the stable tie break.
    # Disagreement is a prioritization hypothesis; both signals are heuristic,
    # not a calibrated estimate of correctness.
    return (ATTENTION_ORDER[pair["attention"]],
            pair["incumbent"] == pair["candidate"], pair["margin"])


def replay(pairs, capacity_percent):
    if type(capacity_percent) is not int or not 0 <= capacity_percent <= 100:
        raise ValueError("Review capacity must be a whole percentage from 0 to 100")
    n = len(pairs)
    capacity = n * capacity_percent // 100
    errors = sum(p["candidate"] != p["expected"] for p in pairs)

    def summarize(order):
        selected = order[:capacity]
        captured = sum(p["candidate"] != p["expected"] for p in selected)
        return {"priority_examples": len(selected), "priority_ids": [p["id"] for p in selected],
                "candidate_errors_in_priority": captured,
                "candidate_errors_outside_priority": errors-captured,
                "error_capture": captured/errors if errors else None,
                "priority_error_rate": captured/capacity if capacity else None}

    fifo = summarize(pairs)
    ranked = summarize(sorted(pairs, key=priority))
    return {"capacity_percent": capacity_percent, "priority_slots": capacity,
            "all_cases_require_human_approval": True, "total_required_reviews": n,
            "standard_review_cases": n-capacity, "candidate_errors": errors,
            "fifo": fifo, "prediction_only_priority": ranked,
            "delta_errors_captured": ranked["candidate_errors_in_priority"]-fifo["candidate_errors_in_priority"],
            "method": "attention ascending risk rank, model disagreement first within rank, smaller margin first, stable fixture order",
            "caveat": "Fixture row order is an artificial FIFO baseline, not measured customer arrivals. No automatic routing; priority does not reduce total human reviews."}


def assess(pairs, policy=POLICY, capacity_percent=30):
    if not pairs:
        raise ValueError("Empty paired evaluation")
    n = len(pairs)
    old_correct = sum(p["incumbent"] == p["expected"] for p in pairs)
    new_correct = sum(p["candidate"] == p["expected"] for p in pairs)
    gains = [p["id"] for p in pairs if p["incumbent"] != p["expected"] and p["candidate"] == p["expected"]]
    regressions = [p["id"] for p in pairs if p["incumbent"] == p["expected"] and p["candidate"] != p["expected"]]
    support = Counter(p["expected"] for p in pairs)
    per_category = {}
    failures = []
    if new_correct/n < policy.min_accuracy:
        failures.append("candidate_accuracy_below_target")
    for category in CATEGORIES:
        count = support[category]
        old = sum(p["expected"] == p["incumbent"] == category for p in pairs)
        new = sum(p["expected"] == p["candidate"] == category for p in pairs)
        old_recall, new_recall = (old/count, new/count) if count else (None, None)
        per_category[category] = {"support": count, "incumbent_correct": old, "candidate_correct": new,
                                  "incumbent_recall": old_recall, "candidate_recall": new_recall}
        if count < policy.min_support:
            failures.append(f"{category}_insufficient_support")
        if new_recall is None or new_recall < policy.min_recall:
            failures.append(f"{category}_recall_below_target")
        if count and new_recall < old_recall-policy.max_recall_regression-1e-12:
            failures.append(f"{category}_recall_regression")
    return {"samples": n, "incumbent_correct": old_correct, "candidate_correct": new_correct,
            "incumbent_accuracy": old_correct/n, "candidate_accuracy": new_correct/n,
            "paired_corrected_errors": len(gains), "paired_new_errors": len(regressions),
            "corrected_example_ids": gains, "regressed_example_ids": regressions,
            "per_category": per_category, "gate": {"passed": not failures, "failures": failures},
            "review_replay": replay(pairs, capacity_percent),
            "pairs": pairs}


def run(capacity_percent=30, datasets=DATASETS, development=candidate.DEVELOPMENT,
        incumbent=classify, challenger=candidate.predict):
    if type(capacity_percent) is not int or not 0 <= capacity_percent <= 100:
        raise ValueError("Review capacity must be a whole percentage from 0 to 100")
    # The named regression and challenge must both be present; never accept
    # a partial evaluation by accidentally dropping the hard set.
    datasets = tuple(datasets)
    if len(datasets) != 2 or {name for name, _ in datasets} != {name for name, _ in DATASETS}:
        raise ValueError("Both required evaluation datasets must be present")
    dev, dev_sha = read_fixture(development)
    dev_messages = {r["message"].strip().casefold() for r in dev}
    reports = {}
    seen = set()
    for name, path in datasets:
        rows, digest = read_fixture(path)
        messages = {r["message"].strip().casefold() for r in rows}
        if messages & (dev_messages | seen):
            raise ValueError("Overlapping development/evaluation examples")
        seen |= messages
        report = assess(pair_rows(rows, incumbent, challenger), capacity_percent=capacity_percent)
        reports[name] = {"fixture_sha256": digest, **report}
    passed = all(r["gate"]["passed"] for r in reports.values())
    return {"scope": "frozen synthetic fixtures; not independent customer ground truth",
            "policy": asdict(POLICY), "development_sha256": dev_sha,
            "candidate_version": candidate.VERSION, "datasets": reports,
            "synthetic_gate_passed": passed,
            "decision": "ELIGIBLE_FOR_CONTROLLED_SHADOW_VALIDATION" if passed else "HOLD_SHADOW_ONLY",
            "production_promotion_allowed": False,
            "human_approval_required": True,
            "next_gate": "Independently adjudicated representative customer evaluation; approved staging, security and human workflow validation; written sponsor sign-off.",
            "rollback_plan": "Keep incumbent routing; quiesce old processes, restart intake and workers with RELAY_SHADOW_PAUSED=1, preserve queued jobs and inspect historical evidence. Never bypass human review."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-capacity", type=int, default=30)
    parser.add_argument("--require-pass", action="store_true",
                        help="Exit 2 if synthetic release criteria fail")
    args = parser.parse_args()
    try:
        report = run(args.review_capacity)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        parser.exit(1, "Release evidence invalid or unavailable: hold shadow-only.\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    if args.require_pass and not report["synthetic_gate_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
