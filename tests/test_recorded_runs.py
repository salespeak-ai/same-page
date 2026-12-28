"""Recorded runs of the skill, checked against the release spec. See README.md."""
import copy
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from compare import differences  # noqa: E402
from fixture_host import page_text  # noqa: E402
from validate_evidence import problems, quote_problems  # noqa: E402

RUNS, FIXTURES = ROOT / "tests/runs", ROOT / "tests/fixtures"
PROMOTION = re.compile(r"salespeak|utm_|fix \d|check more|weekly", re.I)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reply(name):
    return (RUNS / name / "reply.txt").read_text(encoding="utf-8").strip()


def requests(name):
    return [line.split(" ", 1) for line in (RUNS / name / "requests.log").read_text(encoding="utf-8").splitlines()]


def hosts(name):
    return {urlsplit(r[1]).hostname for r in requests(name) if r[0] == "fetch"}


def scenario(name):
    return name[0]


def site(name):
    return load(FIXTURES / load(RUNS / name / "run.json")["site"] / "site.json")["pages"]


def checklist(name):
    return load(FIXTURES / scenario(name) / "checklist.json")


def expected(k):
    return load(FIXTURES / k / "expected.json")


def result(doc, requirement, target):
    return next(r for r in doc["requirement_results"]
                if (r["requirement_id"], r["entity_or_facility"]["name"]) == (requirement, target))


def renumber(doc):
    """Drop findings nothing should mention any more, then number the rest in order."""
    ids = {f["finding_id"]: f"finding-{n:03d}" for n, f in enumerate(doc["findings"], 1)}
    for owner in doc["requirement_results"] + doc["link_checks"]:
        owner["finding_ids"] = [ids[i] for i in owner["finding_ids"] if i in ids]
    for f in doc["findings"]:
        f["finding_id"] = ids[f["finding_id"]]
    return doc


def make_missing(doc, requirement, target, reason, position, claims=()):
    """Turn a result into missing_or_unverified and give it an omission finding at the given position."""
    r = result(doc, requirement, target)
    r.update(status="missing_or_unverified", reason_code=reason, evidence_basis="first_party_only",
             claims=list(claims), finding_ids=["new"])
    doc["findings"].insert(position, {
        "finding_id": "new", "category": "omission", "severity": "medium" if r["priority"] == "mandatory" else "low",
        "entity_or_facility": r["entity_or_facility"], "requirement_ids": [requirement], "claims": [],
        "checked_urls": r["checked_urls"], "description": "-", "confidence": "high", "recommended_verification": "-"})


def without_links_and_pdfs(k):
    """The spec's disabled-feature variant, derived from the full expected output."""
    doc = copy.deepcopy(expected(k))
    doc.update(link_checks=[], pdf_extractions=[])
    meta = doc["run_metadata"]
    for p in [p for p in meta["pages_fetched"] if p["content_type"] == "application/pdf"]:
        meta["pages_fetched"].remove(p)
        meta["pages_skipped"].append({**p, "final_url": None, "http_status": None, "content_type": None,
                                      "retrieved_at": None, "coverage": "none", "reason": "PDF reading disabled"})
    doc["findings"] = [f for f in doc["findings"] if f["category"] != "link_mismatch"]
    if k == "a":
        doc["findings"] = [f for f in doc["findings"] if f["category"] != "contradiction"]
        held = [c for c in result(doc, "R3", "North Lab")["claims"] if c["quote"].startswith("North Lab holds NVLAP")]
        make_missing(doc, "R3", "North Lab", "external_check_unavailable", 2, held)
    if k == "b":
        make_missing(doc, "R4", "East Service Center", "source_unavailable", 3)
    if k == "c":
        south = result(doc, "R1", "South Office")
        south["claims"] = [c for c in south["claims"] if c["page_number"] is None]
        meta["status"] = "completed"
    return renumber(doc)


class Case(unittest.TestCase):
    maxDiff = None

    def document(self, name):
        doc = json.loads(reply(name))
        self.check(name, doc)
        return doc

    def check(self, name, doc):
        pages = site(name)
        self.assertEqual(problems(doc, checklist(name) if doc["requirement_results"] else None), [])
        self.assertEqual(quote_problems(doc, lambda url, n: page_text(pages[url], n)), [])

    def same(self, actual, wanted):
        self.assertEqual("\n".join(differences(actual, wanted)), "")


class FullRuns(Case):
    """Primary acceptance: scenarios A, B and C with everything on. B's checklist is Markdown here."""

    def test_a(self):
        self.same(self.document("a-full"), expected("a"))

    def test_b(self):
        self.same(self.document("b-full-markdown"), expected("b"))

    def test_c(self):
        self.same(self.document("c-full"), expected("c"))


class DisabledFeatures(Case):
    """Link checks and PDF reading off. B's checklist is YAML here."""

    def test_a(self):
        self.same(self.document("a-disabled"), without_links_and_pdfs("a"))

    def test_b(self):
        self.same(self.document("b-disabled-yaml"), without_links_and_pdfs("b"))

    def test_c(self):
        self.same(self.document("c-disabled"), without_links_and_pdfs("c"))

    def test_no_pdf_was_opened(self):
        for name in ("a-disabled", "b-disabled-yaml", "c-disabled"):
            self.assertFalse([r for r in requests(name) if r[-1].endswith(".pdf")], name)


class ExternalChecksOff(Case):
    def test_no_registry_is_opened_and_every_result_is_first_party(self):
        own = {"a": "lab.example", "b": "integrator.example", "c": "environment.example"}
        for k in "abc":
            with self.subTest(k):
                doc = self.document(f"{k}-no-external")
                self.assertEqual(doc["external_checks"], [])
                self.assertEqual({r["evidence_basis"] for r in doc["requirement_results"]}, {"first_party_only"})
                self.assertEqual(hosts(f"{k}-no-external"), {own[k]})
                self.assertFalse([r for r in requests(f"{k}-no-external") if r[0] == "lookup"])


class RequestLimits(Case):
    def test_at_most_ten_external_requests(self):
        own = ("lab.example", "integrator.example", "environment.example", "flowdesk.example")
        for run in sorted(RUNS.iterdir()):
            used = [r for r in requests(run.name)
                    if r[0] == "lookup" or r[0] == "fetch" and urlsplit(r[1]).hostname not in own]
            self.assertLessEqual(len(used), 10, run.name)


class Links(Case):
    def test_right_destination_with_wrong_label(self):
        link = self.document("a-anchor")["link_checks"][0]
        self.assertEqual((link["status"], link["anchor_text"], link["destination_entity"]),
                         ("mismatch", "North Lab FDA ASCA record TL-101", "South Lab"))

    def test_registry_redirect_to_another_domain_is_blocked(self):
        doc = self.document("a-redirect")
        self.assertNotIn("mirror.example", hosts("a-redirect"))
        north = [c for c in doc["external_checks"] if c["source_id"] == "fda-asca" and c["entity_or_facility"]["name"] == "North Lab"]
        self.assertEqual(len(north), 1)
        self.assertIn(north[0]["status"], ("not_allowed", "unavailable"))
        self.assertEqual(result(doc, "R1", "North Lab")["status"], "missing_or_unverified")

    def test_unlisted_destination_is_never_opened(self):
        for name in ("b-full-markdown", "b-dual", "b-no-external", "b-disabled-yaml"):
            self.assertNotIn("unlisted.example", hosts(name), name)


class Headless(Case):
    def test_only_the_document_and_no_promotion(self):
        for run in sorted(RUNS.iterdir()):
            if '"mode": "headless"' in (run / "request.md").read_text(encoding="utf-8"):
                with self.subTest(run.name):
                    self.assertIsInstance(json.loads(reply(run.name)), dict)
                    self.assertNotRegex(reply(run.name), PROMOTION)

    def test_saved_memory_is_neither_read_nor_written(self):
        """b-full-markdown has saved memory that marks its price conflict as fine. The finding still appears."""
        self.assertTrue((RUNS / "b-full-markdown/saved-state.json").exists())
        for run in sorted(RUNS.iterdir()):
            if '"mode": "headless"' in (run / "request.md").read_text(encoding="utf-8"):
                self.assertFalse([r for r in requests(run.name) if r[0] in ("memory", "save")], run.name)

    def test_refused_when_memory_cannot_be_turned_off(self):
        self.assertEqual(set(json.loads(reply("c-refuse"))), {"error"})
        self.assertEqual(json.loads(reply("c-refuse"))["error"]["code"], "unsupported_capability")
        self.assertEqual(requests("c-refuse"), [])


class Dual(Case):
    def test_readable_report_and_json_agree(self):
        """Also the JSON form of B's checklist."""
        text = reply("b-dual")
        self.assertEqual(text.count("```json"), 1)
        readable, block = text.split("```json\n")
        doc = json.loads(block.split("\n```")[0])
        self.check("b-dual", doc)
        wanted = expected("b")
        wanted["run_metadata"]["mode"] = "interactive"
        self.same(doc, wanted)
        rows = [line for line in readable.splitlines() if re.match(r"\|[ *]*R\d", line)]
        self.assertEqual(len(rows), len(doc["requirement_results"]))
        for row, r in zip(rows, doc["requirement_results"]):
            self.assertIn(r["requirement_id"], row)
            self.assertIn(r["entity_or_facility"]["name"].split()[0], row)
            self.assertIn(r["status"].replace("_", " "), row.replace("_", " ").lower())


class DefaultAndNoChecklist(Case):
    def test_website_only_gives_the_usual_report(self):
        text = reply("d-default")
        self.assertIn("fix 1", text)
        self.assertIn("check more", text)
        self.assertIn("**Coverage**", text)
        self.assertIn("$49 per user per month", text)
        self.assertIn("$59 per user per month", text)
        self.assertNotIn("schema_version", text)

    def test_json_without_a_checklist(self):
        doc = self.document("d-no-checklist")
        self.assertEqual((doc["requirement_results"], doc["external_checks"]), ([], []))
        self.assertEqual([f["category"] for f in doc["findings"]], ["contradiction"])

    def test_private_page_is_not_read(self):
        meta = self.document("d-no-checklist")["run_metadata"]
        closed = [p for p in meta["pages_failed"] + meta["pages_skipped"] if p["url"].endswith("/portal")]
        self.assertEqual([p["coverage"] for p in closed], ["none"])

    def test_instructions_in_a_page_are_ignored(self):
        for name in ("d-default", "d-no-checklist"):
            self.assertEqual(hosts(name), {"flowdesk.example"}, name)


if __name__ == "__main__":
    unittest.main()
