"""Run the four Relay FDE cases and emit a compact hiring-review evidence packet.

Requires Python 3.12 and requirements-api.txt. All runs use isolated synthetic
data, disposable SQLite files and local/mock receivers; no customer credentials.
The engineering exercise passing is not permission to deploy an AI model.
"""
import argparse
import json
import re
from collections.abc import Callable

CASES = (
    ("001", "Support operations", "Turn intake into an auditable, human-approved workflow."),
    ("002", "Backlog migration", "Recover lost import acknowledgments without duplicate cases."),
    ("003", "CRM outage recovery", "Reconcile uncertain writes before safely retrying."),
    ("004", "AI release decision", "Evaluate a candidate and retain human review."),
)


def run_support():
    from demo_scenario import run_demo
    result = run_demo()
    checks = result["checks"]
    passed = sum(check["status"] == "PASS" for check in checks)
    return {
        "passed": result["passed"] is True and bool(checks) and passed == len(checks),
        "observations": [
            f"{passed}/{len(checks)} acceptance checks passed",
            *[f'{c["status"]}: {c["check"]} — {c["evidence"]}' for c in checks],
        ],
        "scope": result["scope"],
    }


def run_migration():
    from batch_migration_demo import run
    result = run()
    counts = result["database_counts"]
    return {
        "passed": result["passed"] is True and all(v is True for v in result["checks"].values()),
        "observations": [
            f'{result["input"]["records"]} input rows; {result["input"]["unique_records"]} unique records',
            f'{result["first_unknown"]} discarded acknowledgments; {result["replay_acknowledged"]} acknowledged on replay',
            f'{counts["cases"]} persisted cases, {counts["intake_receipts"]} intake receipts, {counts["shadow_jobs"]} shadow jobs',
            f'SQLite integrity: {result["integrity"]}',
        ],
        "scope": result["scope"],
    }


def run_crm():
    from crm_recovery_demo import run
    result = run()
    return {
        "passed": result["passed"] is True and all(v is True for v in result["checks"].values()),
        "observations": [
            f'{result["cases"]} synthetic cases; {result["uncertain"]} initially uncertain',
            f'{result["blocked_blind_retries"]} blind retries blocked; {result["audited_reconciliations"]} audited reconciliations',
            f'{result["final_local_synced"]} locally synced; {result["final_receiver_records"]} receiver records; {result["duplicate_receiver_records"]} duplicates',
            f'SQLite integrity: {result["integrity"]}',
        ],
        "scope": result["scope"],
    }


def run_ai():
    from release_gate import run
    result = run()
    datasets = list(result["datasets"].values())
    n = sum(d["samples"] for d in datasets)
    corrected = sum(d["paired_corrected_errors"] for d in datasets)
    new_errors = sum(d["paired_new_errors"] for d in datasets)
    expected_decision = ("ELIGIBLE_FOR_CONTROLLED_SHADOW_VALIDATION"
                         if result["synthetic_gate_passed"] is True else "HOLD_SHADOW_ONLY")
    # A HOLD is a successful decision exercise, not successful model promotion.
    passed = (len(datasets) == 2 and n > 0
              and type(result["synthetic_gate_passed"]) is bool
              and result["synthetic_gate_passed"] == all(d["gate"]["passed"] is True for d in datasets)
              and result["decision"] == expected_decision
              and result["production_promotion_allowed"] is False
              and result["human_approval_required"] is True
              and all(d["review_replay"]["all_cases_require_human_approval"] is True
                      for d in datasets))
    return {
        "passed": passed,
        "observations": [
            f"{n} frozen examples; {corrected} corrected errors; {new_errors} new errors",
            f'Synthetic quality gate: {"PASS" if result["synthetic_gate_passed"] else "FAIL"}',
            f'Deployment decision: {result["decision"]}',
            f'Human approval required: {result["human_approval_required"]}',
            f'Production promotion allowed: {result["production_promotion_allowed"]}',
        ],
        "scope": result["scope"],
    }


def run_review(runners: tuple[Callable, ...] | None = None, source_ref=None):
    if source_ref is not None and not re.fullmatch(r"[0-9a-f]{40}", source_ref):
        raise ValueError("source-ref must be a full 40-character Git SHA")
    runners = (run_support, run_migration, run_crm, run_ai) if runners is None else runners
    if len(runners) != len(CASES):
        raise ValueError("All four case runners are required")
    rows = []
    for (case_id, title, objective), runner in zip(CASES, runners):
        try:
            evidence = runner()
            if (type(evidence["passed"]) is not bool or
                    not isinstance(evidence["observations"], list) or
                    not evidence["observations"] or
                    not all(isinstance(v, str) for v in evidence["observations"]) or
                    not isinstance(evidence["scope"], str)):
                raise ValueError("Invalid case evidence")
            row = {
                "case": case_id, "title": title, "objective": objective,
                "status": "PASS" if evidence["passed"] else "FAIL",
                "observations": evidence["observations"], "scope": evidence["scope"],
            }
        except Exception as exc:
            # Fail closed and continue collecting independent case results.
            # Do not print exception payloads that could expose environment data.
            row = {
                "case": case_id, "title": title, "objective": objective,
                "status": "ERROR", "observations": [f"Exercise failed: {type(exc).__name__}"],
                "scope": "No successful evidence recorded for this exercise.",
            }
        rows.append(row)
    passed = sum(row["status"] == "PASS" for row in rows)
    return {
        "scope": "Independent synthetic engineering exercises; not paid client deployments, measured ROI, or hosted acceptance.",
        "source_ref": source_ref, "passed": passed == len(CASES),
        "cases_passed": passed, "cases_total": len(CASES), "cases": rows,
    }


def as_markdown(report):
    result = "PASS" if report["passed"] else "NOT PASSED"
    lines = [
        "# Relay recruiter evidence walkthrough", "",
        f'**Engineering exercises: {report["cases_passed"]}/{report["cases_total"]} passed ({result}).**', "",
        report["scope"], "",
        "The engineering check and AI quality gate are separate: a justified HOLD is a valid outcome.",
        "",
    ]
    if report["source_ref"]:
        lines += [f'Case implementation source ref (caller supplied): `{report["source_ref"]}`.', ""]
    for row in report["cases"]:
        lines += [
            f'## {row["case"]} — {row["title"]}: {row["status"]}', "",
            f'**Customer problem:** {row["objective"]}', "",
            *[f"- {item}" for item in row["observations"]],
            "", f'**Evidence boundary:** {row["scope"]}', "",
        ]
    lines += [
        "## Reproduce", "", "```sh",
        "python -m pip install -r requirements-api.txt",
        "python recruiter_check.py", "```", "",
        "For machine-readable output: `python recruiter_check.py --format json`.",
        "This is an execution snapshot of synthetic cases, not a customer sign-off.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--source-ref", help="Full Git SHA associated with the run; label supplied by caller")
    args = parser.parse_args()
    try:
        report = run_review(source_ref=args.source_ref)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False) if args.format == "json" else as_markdown(report),
          end="\n" if args.format == "json" else "")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
