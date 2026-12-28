#!/usr/bin/env python3
"""Check a Same Page JSON export against the schema and the evidence rules.

    python3 scripts/validate_evidence.py export.json [--checklist checklist.json]

Exit 0 when valid, 1 with one line per problem. The schema part covers the keywords
evidence-v1.schema.json uses. The rules part covers what a schema cannot express, such as every
finding ID existing. It cannot tell whether a quote is really on the page: that needs the page text
(see `quote_problems`, which the tests use with saved pages).
"""
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA = Path(__file__).resolve().parent.parent / "skills/same-page/schemas/evidence-v1.schema.json"
KEYWORDS = {"$schema", "title", "$defs", "type", "const", "enum", "required", "properties", "additionalProperties",
            "items", "$ref", "anyOf", "pattern", "minLength", "minimum", "maximum", "format"}
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "null": type(None)}
REASONS = {"verified": {"supported"}, "contradicted": {"explicit_conflict"},
           "ambiguous": {"conflicting_evidence", "insufficient_detail", "unclear_scope"},
           "missing_or_unverified": {"not_stated", "source_unavailable", "external_check_unavailable"}}
PAGE_LISTS = ("pages_fetched", "pages_skipped", "pages_failed")


def format_ok(value, kind):
    try:
        if kind == "date":
            date.fromisoformat(value)
        elif kind == "date-time":
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        elif kind == "uri":
            return bool(urlsplit(value).scheme) and not re.search(r"\s", value)
    except ValueError:
        return False
    return True


def schema_problems(value, schema, root=None, path="$"):
    root = root or schema
    unknown = set(schema) - KEYWORDS
    if unknown:
        raise NotImplementedError(f"schema keywords not supported here: {sorted(unknown)}")
    if "$ref" in schema:
        return schema_problems(value, root["$defs"][schema["$ref"].rsplit("/", 1)[1]], root, path)
    if "anyOf" in schema:
        options = [schema_problems(value, s, root, path) for s in schema["anyOf"]]
        return [] if any(not o for o in options) else min(options, key=len)
    kind = schema.get("type")
    if kind and (not isinstance(value, TYPES[kind]) or isinstance(value, bool)):
        return [f"{path}: expected {kind}, got {value!r}"]
    bad = []
    if "const" in schema and value != schema["const"]:
        bad.append(f"{path}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        bad.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            bad.append(f"{path}: must not be empty")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            bad.append(f"{path}: {value!r} does not match {schema['pattern']}")
        if "format" in schema and not format_ok(value, schema["format"]):
            bad.append(f"{path}: {value!r} is not a valid {schema['format']}")
    if isinstance(value, int) and not schema.get("minimum", value) <= value <= schema.get("maximum", value):
        bad.append(f"{path}: {value} is out of range")
    if isinstance(value, list) and "items" in schema:
        for n, item in enumerate(value):
            bad += schema_problems(item, schema["items"], root, f"{path}[{n}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        bad += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            bad += [f"{path}: unexpected field {k}" for k in value if k not in props]
        for k, v in value.items():
            if k in props:
                bad += schema_problems(v, props[k], root, f"{path}.{k}")
    return bad


def page_url(url):
    return url.split("#")[0]


def all_claims(doc):
    for group in ("findings", "requirement_results"):
        for n, item in enumerate(doc[group]):
            yield from ((f"{group}[{n}]", c) for c in item["claims"])
    for n, item in enumerate(doc["external_checks"]):
        yield from ((f"external_checks[{n}]", c) for c in [item["first_party_claim"], *item["external_claims"]])
    yield from ((f"pdf_extractions[{n}]", p["claim"]) for n, p in enumerate(doc["pdf_extractions"]))


def rule_problems(doc, checklist=None, targets=None):
    """Rules a schema cannot express. Call only on a document that passes the schema."""
    bad = []
    meta, findings, results = doc["run_metadata"], doc["findings"], doc["requirement_results"]
    listed = [page_url(p["url"]) for k in PAGE_LISTS for p in meta[k]]
    bad += [f"listed more than once: {u}" for u in sorted({u for u in listed if listed.count(u) > 1})]
    for k in PAGE_LISTS:
        for p in meta[k]:
            if not p["reason"] and (k != "pages_fetched" or p["coverage"] != "full"):
                bad.append(f"{k} needs a reason: {p['url']}")
            if (p["coverage"] == "none") != (k != "pages_fetched"):
                bad.append(f"{k} has coverage {p['coverage']}: {p['url']}")
    fetched = {page_url(u): p for p in meta["pages_fetched"] for u in (p["url"], p["final_url"]) if u}
    opened = set(fetched) | {page_url(p["url"]) for p in meta["pages_failed"]}
    if meta["pages_failed"] and meta["status"] == "completed":
        bad.append("a run with failed pages cannot be completed")

    for where, c in all_claims(doc):
        page = fetched.get(page_url(c["source_url"]))
        if not page:
            bad.append(f"{where}: quotes a page that was not fetched: {c['source_url']}")
        elif page["source_type"] != c["evidence_source"]:
            bad.append(f"{where}: evidence_source differs from the page's source_type: {c['source_url']}")
    for name, items, key in (("finding", findings, "finding_id"), ("check", doc["external_checks"], "check_id"),
                             ("link", doc["link_checks"], "link_id")):
        ids = [i[key] for i in items]
        if ids != [f"{name}-{n:03d}" for n in range(1, len(ids) + 1)]:
            bad.append(f"{key} values are not {name}-001, {name}-002, ...: {ids}")
    by_id = {f["finding_id"]: f for f in findings}
    for owner in results + doc["link_checks"]:
        bad += [f"unknown finding: {i}" for i in owner["finding_ids"] if i not in by_id]
    for item in findings + results:
        label = item.get("finding_id") or f"{item['requirement_id']} ({item['entity_or_facility']['name']})"
        bad += [f"{label}: checked_urls has a page that was never opened: {u}"
                for u in item["checked_urls"] if page_url(u) not in opened]
        checked = {page_url(u) for u in item["checked_urls"]}
        bad += [f"{label}: quotes a page missing from checked_urls: {c['source_url']}"
                for c in item["claims"] if page_url(c["source_url"]) not in checked]
    requirement_ids = {r["requirement_id"] for r in results}
    for f in findings:
        least = 0 if f["category"] == "omission" else 2
        if len(f["claims"]) < least:
            bad.append(f"{f['finding_id']}: {f['category']} needs at least {least} quotes")
        bad += [f"{f['finding_id']}: unknown requirement {i}" for i in f["requirement_ids"] if i not in requirement_ids]
    for r in results:
        label = f"{r['requirement_id']} ({r['entity_or_facility']['name']})"
        if r["reason_code"] not in REASONS[r["status"]]:
            bad.append(f"{label}: {r['status']} does not go with {r['reason_code']}")
        if r["status"] != "missing_or_unverified" and not r["claims"]:
            bad.append(f"{label}: {r['status']} needs a quote")
        if r["evidence_basis"] == "external_registry" and not any(
                c["evidence_source"] == "external_registry" for c in r["claims"]):
            bad.append(f"{label}: external_registry without a registry quote")
        omissions = [by_id[i] for i in r["finding_ids"] if i in by_id and by_id[i]["category"] == "omission"]
        wanted = int(r["status"] == "missing_or_unverified" and meta["status"] != "failed")
        if len(omissions) != wanted:
            bad.append(f"{label}: expected {wanted} omission finding(s), found {len(omissions)}")
        for o in omissions:
            if o["checked_urls"] != r["checked_urls"]:
                bad.append(f"{label}: checked_urls differs from {o['finding_id']}")
            if o["severity"] != ("medium" if r["priority"] == "mandatory" else "low"):
                bad.append(f"{o['finding_id']}: wrong severity for a {r['priority']} requirement")
    for e in doc["external_checks"]:
        used = e["status"] in ("match", "mismatch", "current", "superseded")
        if used != (e["evidence_basis"] == "external_registry") or (used and not e["external_claims"]):
            bad.append(f"{e['check_id']}: {e['status']} does not go with its evidence")
    for link in doc["link_checks"]:
        if link["status"] != "match" and not link["reason"]:
            bad.append(f"{link['link_id']}: {link['status']} needs a reason")
    for p in doc["pdf_extractions"]:
        if p["claim"]["page_number"] != p["page_number"] or p["claim"]["source_url"] != p["source_url"]:
            bad.append(f"pdf_extractions: quote and value cite different pages: {p['value']}")
    if checklist is not None:
        pairs = [(r["requirement_id"], t) for r in checklist["requirements"] for t in r.get("targets") or targets or [None]]
        have = [(r["requirement_id"], r["entity_or_facility"]["name"]) for r in results]
        if [p[0] for p in pairs] != [h[0] for h in have] or any(p[1] and p != h for p, h in zip(pairs, have)):
            bad.append(f"results do not match the checklist pairs, in order: {have}")
    elif not results and meta["checklist_id"]:
        bad.append("checklist_id without results")
    return bad


def quote_problems(doc, text_of):
    """text_of(url, page_number) returns the saved text of a page, or of one PDF page."""
    return [f"{where}: quote not found on {c['source_url']}: {c['quote']!r}" for where, c in all_claims(doc)
            if c["quote"] not in text_of(page_url(c["source_url"]), c["page_number"])]


def problems(doc, checklist=None, targets=None):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return schema_problems(doc, schema) or rule_problems(doc, checklist, targets)


def main():
    parser = argparse.ArgumentParser(description="Check a Same Page JSON export.")
    parser.add_argument("export")
    parser.add_argument("--checklist", help="the checklist as JSON, to check that every pair has a result")
    args = parser.parse_args()
    try:
        doc = json.loads(Path(args.export).read_text(encoding="utf-8"))
        checklist = json.loads(Path(args.checklist).read_text(encoding="utf-8")) if args.checklist else None
    except (OSError, ValueError) as exc:
        sys.exit(f"cannot read input: {exc}")
    bad = problems(doc, checklist)
    print("\n".join(bad) if bad else "Valid")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
