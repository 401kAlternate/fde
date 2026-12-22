# Live coding lab — customer SLA change

**Audience:** hiring managers and FDE candidates. This is a synthetic customer change request inside Relay, not a real client escalation or an independent candidate assessment. The baseline rehearsal is complete and executable. The final extension is deliberately reserved for a live working session.

[Recruiter brief](recruiter-brief.md) · [Hiring review](hiring-review.md) · [Live support sandbox](https://fde-ctox.onrender.com/)

## Customer situation

A support lead asks: "Our new pilot agreement requires resolution within eight hours instead of 24. What happens to today's queue? Can we warn an operator before a deadline without sending a new external notification?"

The sponsor wants the change to be observable and reversible, not a blind release. Separate two decisions:

- Compare both thresholds on a fixed synthetic queue; use the tighter threshold for open-case escalation.
- Do not silently rewrite historical contractual attainment or previous escalation records. Recalculating resolved metrics against eight hours is a what-if, not an actual historical SLA.

## 10-minute baseline walkthrough

From the repository root with Python 3.12:

```sh
python interview_lab.py
python -m unittest discover -s tests -p test_interview_lab.py -v
```

No dependency installation, API key, external connection or application database is needed. The script uses the existing lifecycle, SQLite storage, SLA and escalation modules, six synthetic cases and a frozen clock. It cleans up its temporary database. An unsuccessful rehearsal exits 1.

### Recorded local result

| Metric | 24-hour policy | 8-hour what-if |
|---|---:|---:|
| Open cases | 4 | 4 |
| Overdue open cases | 1 | 2 |
| Resolved cases meeting threshold | 2 | 1 |
| Resolved cases missing threshold | 0 | 1 |
| Resolved-case what-if attainment | 100% | 50% |

The first 24-hour scan produced one escalation. The eight-hour scan added one, and the repeat scan added zero. First-detection thresholds remained 24 and 8 hours respectively. All six checks passed; cases, lifecycle audit events and queued notification records were unchanged. Seven new tests passed locally on December 22, 2026. GitHub [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) independently passed the complete 123-test suite, the four recruiter exercises and this six-check rehearsal on PR #20 before merge.

### Explain the engineering

1. Why is an eight-hour-old open case not overdue? The existing rule is strictly greater than the deadline, not greater-than-or-equal.
2. Why is the old escalation retained? It records the threshold at first detection rather than pretending a policy change rewrites history.
3. Why not apply eight hours retroactively to completed customer work? The original agreement and effective date matter. The calculated 50% is a comparison only.
4. What would an actual rollout require? Sponsor approval, effective-dated per-customer policy, event provenance, independent baseline, notification controls and rollback. The current global-threshold rehearsal is not that production design.

## 15-minute optional live coding extension

**New acceptance requirement:** an operator needs a read-only list of case IDs approaching a deadline. Add a pure function to `sla.py` in a disposable branch or local clone. Do not edit the public demo or deployed database.

Required signature:

```python
def warning_cases(cases, target_hours, warning_hours, now):
    ...
```

Contract:

- Inputs are existing case dictionaries with `id`, `created`, `status`, and `resolved`; timestamps are timezone-aware ISO strings. `now` is an aware datetime.
- Return a lexicographically sorted Python list of IDs for unresolved cases whose elapsed time is in the inclusive interval from `target_hours - warning_hours` to `target_hours`.
- Include pending and routed cases; exclude resolved cases and already-overdue cases. Exactly at either interval boundary qualifies.
- Raise `ValueError` if either threshold is nonpositive or the warning exceeds the SLA target.
- No mutation of input values, writes, network calls, changes to existing SLA measurement, or new dependencies.

Run the disclosed acceptance checker:

```sh
python interview_lab.py --check-warning
```

Exit 0 = all seven checks passed; 1 = at least one failed; 2 = the candidate extension is not yet implemented. Exit 2 on the unmodified repository is intentional and is not an application or CI failure. No reference implementation is prefilled. The tests are public examples, not a comprehensive or tamper-proof evaluation; the interviewer should inspect the diff, ask about edge cases, and optionally add new tests.

| Test | Observable behavior |
|---|---|
| Two-hour warning | Open 6h, 7h and 8h IDs only |
| One-hour warning, reversed input | Open 7h and 8h, sorted |
| Empty input | Empty list |
| No qualifying cases | Empty list |
| Zero SLA | ValueError |
| Zero warning | ValueError |
| Warning longer than SLA | ValueError |

The fixture also contains a resolved case inside the warning window, to catch incorrect inclusion. Existing code and the default CI suite remain complete without this optional exercise.

## 5-minute customer handover

Ask the candidate to state their proposed deployment plan, including one metric for acceptance (for example, correctly flagged warnings on reviewer-labeled cases), a rollback (disable warning display), monitoring and a policy-change record. Discuss why warning display alone does not prove improved SLA.

| Score dimension | 0 | 1 | 2 |
|---|---|---|---|
| Requirements | No clear contract | Partial contract | Correct boundaries and exceptions |
| Code | No working change | Partial checks | Correct implementation with understandable diff |
| Reliability | Mutates or writes data | Some guardrails | Read-only, repeatable, correct validation |
| Customer delivery | Claims untested ROI | Partial plan | Effective date, acceptance, rollback, honest scope |
| Communication | Cannot explain decisions | Explains some | Clear reasoning and candid AI-assistance disclosure |

This is a proposed rubric, not a score earned by Sushant Gandhi. A hiring manager must assess personal implementation and understanding directly. No hiring result, production deployment, or real customer benefit is claimed.
