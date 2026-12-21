"""Bounded, replay-safe service-desk backlog migration for Relay's local pilot."""
import argparse
import csv
import io
import http.client
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000
SOURCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}")
TICKET = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
CASE_ID = re.compile(r"[A-Za-z0-9_-]{1,120}")


@dataclass(frozen=True)
class Entry:
    record: int
    key: str
    message: str


@dataclass
class Plan:
    entries: list[Entry]
    duplicates: list[tuple[int, int]]
    errors: list[dict]
    records: int = 0

    def preview(self):
        return {"valid": not self.errors, "records": self.records,
                "unique_records": len(self.entries),
                "exact_duplicates": len(self.duplicates), "errors": self.errors}


def preflight(raw: bytes, source: str) -> Plan:
    """Validate the whole export without opening a database or network."""
    plan = Plan([], [], [])
    def error(record, reason):
        plan.errors.append({"record": record, "reason": reason})
    if not SOURCE.fullmatch(source):
        error(0, "invalid_source_namespace")
        return plan
    if len(raw) > MAX_BYTES:
        error(0, "file_too_large")
        return plan
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        error(0, "invalid_utf8")
        return plan
    if "\x00" in decoded:
        error(0, "invalid_control_character")
        return plan
    seen = {}
    try:
        reader = csv.reader(io.StringIO(decoded, newline=""), strict=True)
        if next(reader, None) != ["ticket_id", "message"]:
            error(0, "expected_exact_header_ticket_id_message")
            return plan
        for n, row in enumerate(reader, 1):
            plan.records = n
            if n > MAX_ROWS:
                error(n, "row_limit_exceeded")
                break
            if len(row) != 2:
                error(n, "expected_two_columns")
                continue
            ticket_id, message = row
            if not TICKET.fullmatch(ticket_id):
                error(n, "invalid_opaque_ticket_id")
                continue
            if not message.strip() or len(message) > 10000:
                error(n, "invalid_message_length")
                continue
            key = f"csv:{source}:{ticket_id}"
            if key in seen:
                first = seen[key]
                if message == first.message:
                    plan.duplicates.append((n, first.record))
                else:
                    error(n, "conflicting_duplicate_in_file")
                continue
            entry = Entry(n, key, message)
            seen[key] = entry
            plan.entries.append(entry)
    except csv.Error:
        error(plan.records + 1, "malformed_csv")
    if plan.records == 0 and not plan.errors:
        error(0, "empty_export")
    return plan


class SubmitFailure(Exception):
    def __init__(self, state, code, stop=False):
        self.state, self.code, self.stop = state, code, stop
        super().__init__(code)


def execute(plan: Plan, submit):
    """Submit each unique record once. Acknowledged means receipt, not new insert."""
    report = {"mode": "apply", **plan.preview(), "results": []}
    if not report["valid"]:
        return report
    outcomes = {}
    stop = False
    for entry in plan.entries:
        row = {"record": entry.record}
        if stop:
            row.update(status="not_attempted", reason="authorization_failed")
        else:
            try:
                case_id = submit(entry)
                if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id):
                    raise SubmitFailure("unknown", "invalid_receipt")
                row.update(status="acknowledged", case_id=case_id)
            except SubmitFailure as exc:
                row.update(status=exc.state, reason=exc.code)
                stop = exc.stop
        outcomes[entry.record] = row
    for n, first in plan.duplicates:
        row = {"record": n, "status": "duplicate_in_file", "original_record": first}
        if "case_id" in outcomes[first]:
            row["case_id"] = outcomes[first]["case_id"]
        outcomes[n] = row
    report["results"] = sorted(outcomes.values(), key=lambda row: row["record"])
    report["acknowledged"] = sum(x["status"] == "acknowledged" for x in outcomes.values())
    report["complete"] = report["acknowledged"] == len(plan.entries)
    return report


def local_submit(db):
    """Use the same transactional lifecycle as the API; only for local UI."""
    import lifecycle as lc

    def submit(entry):
        try:
            return lc.intake(db, uuid.uuid4().hex, entry.message,
                             idempotency_key=entry.key)["id"]
        except lc.IdempotencyConflict:
            raise SubmitFailure("conflict", "different_payload_for_key") from None
        except ValueError:
            raise SubmitFailure("rejected", "invalid_case") from None
        except sqlite3.Error:
            raise SubmitFailure("unknown", "database_error") from None
    return submit


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def loopback_endpoint(url):
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        raise ValueError("Expected a literal loopback HTTP API URL") from None
    if (u.scheme != "http" or u.hostname not in ("127.0.0.1", "::1") or
            u.username or u.password or u.path not in ("", "/") or
            u.query or u.fragment or port is None):
        raise ValueError("Expected a literal loopback HTTP API URL")
    return url.rstrip("/") + "/v2/cases"


def http_submit(api_url, token):
    endpoint = loopback_endpoint(api_url)
    if not token or any(ord(c) < 33 or ord(c) > 126 for c in token):
        raise ValueError("Set a valid intake token in FDE_INTAKE_TOKEN or FDE_API_TOKEN")
    # Never follow redirects or environment proxies; the CLI is loopback-only.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def submit(entry):
        payload = json.dumps({"message": entry.message}).encode("utf-8")
        request = urllib.request.Request(endpoint, data=payload, headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + token,
            "Idempotency-Key": entry.key}, method="POST")
        try:
            with opener.open(request, timeout=5) as res:
                if res.status != 201:
                    raise SubmitFailure("unknown", "unexpected_http_status")
                body = res.read(65537)
                if len(body) > 65536:
                    raise SubmitFailure("unknown", "oversized_receipt")
                result = json.loads(body)
                if not isinstance(result, dict) or result.get("message") != entry.message:
                    raise SubmitFailure("unknown", "invalid_receipt")
                return result.get("id")
        except urllib.error.HTTPError as exc:
            status = exc.code
            exc.close()
            if status == 409:
                raise SubmitFailure("conflict", "different_payload_for_key") from None
            if status in (401, 403):
                raise SubmitFailure("rejected", "authorization_failed", stop=True) from None
            if status in (400, 422):
                raise SubmitFailure("rejected", "invalid_case") from None
            raise SubmitFailure("unknown", f"http_{status}") from None
        except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError):
            raise SubmitFailure("unknown", "transport_or_receipt_error") from None
    return submit


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path")
    parser.add_argument("--source", required=True, help="stable, opaque source namespace")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--apply", action="store_true", help="actually submit; default is dry run")
    args = parser.parse_args(argv)
    try:
        with open(args.csv_path, "rb") as f:
            plan = preflight(f.read(MAX_BYTES + 1), args.source)
    except OSError:
        print(json.dumps({"valid": False, "error": "cannot_read_export"}))
        return 2
    if not args.apply or plan.errors:
        print(json.dumps({"mode": "dry_run" if not args.apply else "apply", **plan.preview()}, indent=2))
        return 0 if not plan.errors else 2
    try:
        submit = http_submit(args.api_url, os.environ.get("FDE_INTAKE_TOKEN") or os.environ.get("FDE_API_TOKEN"))
    except ValueError as exc:
        print(json.dumps({"valid": False, "error": str(exc)}))
        return 2
    report = execute(plan, submit)
    print(json.dumps(report, indent=2))
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
