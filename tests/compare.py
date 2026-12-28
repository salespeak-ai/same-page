"""Compare two exports on structured fields. Free text and checked_urls are left out (see README.md).
So is the home page, which the spec's page tables do not list."""
from urllib.parse import urlsplit


def entity(e):
    return (e["name"], e["scope"], e["legal_entity"])


def claim(c):
    return (c["quote"], c["source_url"], entity(c["entity_or_facility"]), c["evidence_source"], c["page_number"],
            c["temporal_context"])


def claims(items):
    return sorted(map(claim, items), key=repr)


def pages(items):
    return {p["url"]: {k: p[k] for k in ("final_url", "http_status", "content_type", "source_type", "coverage")}
            for p in items if urlsplit(p["url"]).path not in ("", "/")}


def normalize(doc):
    """One flat dict: a readable label for each fact, and its value."""
    meta = doc["run_metadata"]
    flat = {k: meta[k] for k in ("run_id", "timestamp", "target_domain", "tool_version", "mode", "status", "checklist_id")}
    for k in ("pages_fetched", "pages_skipped", "pages_failed"):
        flat.update({f"{k} {url}": value for url, value in pages(meta[k]).items()})
    findings = {f["finding_id"]: f for f in doc["findings"]}

    def finding_key(f):
        return (f["category"], f["entity_or_facility"]["name"], tuple(f["requirement_ids"]), claims(f["claims"]))

    for f in doc["findings"]:
        flat[f["finding_id"]] = (finding_key(f), f["severity"], f["confidence"], entity(f["entity_or_facility"]))
    for r in doc["requirement_results"]:
        flat[f"result {r['requirement_id']} / {r['entity_or_facility']['name']}"] = {
            **{k: r[k] for k in ("priority", "status", "reason_code", "evidence_basis")},
            "entity": entity(r["entity_or_facility"]), "claims": claims(r["claims"]),
            "findings": [finding_key(findings[i]) for i in r["finding_ids"]]}
    for e in doc["external_checks"]:
        flat[e["check_id"]] = {
            **{k: e[k] for k in ("kind", "source_id", "evidence_basis", "status", "record_identifier",
                                 "current_edition", "reference_as_of")},
            "entity": entity(e["entity_or_facility"]), "first_party": claim(e["first_party_claim"]),
            "external": claims(e["external_claims"])}
    for link in doc["link_checks"]:
        flat[link["link_id"]] = {
            **{k: link[k] for k in ("source_url", "anchor_text", "context_text", "href", "resolved_url", "final_url",
                                    "destination_title", "destination_entity", "status")},
            "findings": [finding_key(findings[i]) for i in link["finding_ids"]]}
    for n, p in enumerate(doc["pdf_extractions"], 1):
        flat[f"pdf value {n}"] = (p["source_url"], p["page_number"], p["field"], p["value"], claim(p["claim"]))
    return flat


def differences(actual, expected):
    a, e = normalize(actual), normalize(expected)
    return [f"{k}\n    expected {e.get(k)}\n    actual   {a.get(k)}" for k in dict.fromkeys([*e, *a]) if a.get(k) != e.get(k)]
