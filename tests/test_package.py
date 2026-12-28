"""The schema, the validator and the distributed copies."""
import copy
import io
import json
import re
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from fixture_host import page_text  # noqa: E402
from validate_evidence import problems, quote_problems, schema_problems  # noqa: E402

FIXTURES = ROOT / "tests/fixtures"
SKILL = ROOT / "skills/same-page"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ExpectedOutputs(unittest.TestCase):
    """The expected outputs are the ones in the release spec."""

    def test_valid_and_quoted_from_the_saved_pages(self):
        for k in "abc":
            with self.subTest(k):
                doc, site = load(FIXTURES / k / "expected.json"), load(FIXTURES / k / "site.json")["pages"]
                self.assertEqual(problems(doc, load(FIXTURES / k / "checklist.json")), [])
                self.assertEqual(quote_problems(doc, lambda url, n: page_text(site[url], n)), [])


class Validator(unittest.TestCase):
    def reject(self, expected, change, k="a"):
        doc = copy.deepcopy(load(FIXTURES / k / "expected.json"))
        change(doc)
        found = problems(doc, load(FIXTURES / k / "checklist.json"))
        self.assertTrue(any(expected in p for p in found), f"wanted {expected!r} in {found}")

    def test_schema_violations(self):
        self.reject("missing summary", lambda d: d.pop("summary"))
        self.reject("unexpected field score", lambda d: d.update(score=3))
        self.reject("must be '1.0'", lambda d: d.update(schema_version="2.0"))
        self.reject("is not one of", lambda d: d["requirement_results"][0].update(status="passed"))
        self.reject("is not a valid date-time", lambda d: d["run_metadata"].update(timestamp="yesterday"))
        self.reject("expected string", lambda d: d["findings"][0].update(description=None))

    def test_page_coverage(self):
        def twice(d):
            d["run_metadata"]["pages_skipped"].append(dict(d["run_metadata"]["pages_skipped"][0]))
        self.reject("listed more than once", twice)
        self.reject("needs a reason", lambda d: d["run_metadata"]["pages_failed"][0].update(reason=None))
        self.reject("cannot be completed", lambda d: d["run_metadata"].update(status="completed"))
        self.reject("a page that was not fetched", lambda d: d["run_metadata"]["pages_fetched"].pop(0))

    def test_findings(self):
        self.reject("needs at least 2 quotes", lambda d: d["findings"][2]["claims"].pop())
        self.reject("unknown finding", lambda d: d["requirement_results"][1].update(finding_ids=["finding-099"]))
        self.reject("finding_id values are not", lambda d: d["findings"].reverse())
        self.reject("wrong severity", lambda d: d["findings"][1].update(severity="high"))

    def test_requirement_results(self):
        self.reject("does not go with", lambda d: d["requirement_results"][0].update(reason_code="not_stated"))
        self.reject("do not match the checklist pairs", lambda d: d["requirement_results"].pop(0))
        self.reject("checked_urls differs", lambda d: d["requirement_results"][3]["checked_urls"].pop())
        self.reject("expected 1 omission", lambda d: d["requirement_results"][3].update(finding_ids=[]))
        self.reject("without a registry quote", lambda d: d["requirement_results"][2].update(evidence_basis="external_registry"))

    def test_checks_links_and_pdfs(self):
        self.reject("does not go with its evidence", lambda d: d["external_checks"][2].update(evidence_basis="external_registry"))
        self.reject("needs a reason", lambda d: d["link_checks"][0].update(reason=None))
        self.reject("cite different pages", lambda d: d["pdf_extractions"][0].update(page_number=1))

    def test_altered_quote_is_found(self):
        doc, site = load(FIXTURES / "a/expected.json"), load(FIXTURES / "a/site.json")["pages"]
        doc["findings"][0]["claims"][0]["quote"] += " Really."
        self.assertEqual(len(quote_problems(doc, lambda url, n: page_text(site[url], n))), 1)

    def test_unknown_schema_keyword_is_an_error(self):
        with self.assertRaises(NotImplementedError):
            schema_problems("x", {"type": "string", "maxLength": 3})

    def test_command_line(self):
        def run(*args):
            return subprocess.run([sys.executable, ROOT / "scripts/validate_evidence.py", *args], capture_output=True, text=True)
        good = run(FIXTURES / "a/expected.json", "--checklist", FIXTURES / "a/checklist.json")
        self.assertEqual((good.returncode, good.stdout), (0, "Valid\n"))
        self.assertEqual(run(FIXTURES / "a/checklist.json").returncode, 1)


class Copies(unittest.TestCase):
    def test_every_copy_is_in_step(self):
        done = subprocess.run([sys.executable, ROOT / "scripts/sync_plugin_folder.py", "--check"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_archive_and_plugin_hold_the_same_skill(self):
        names = ["SKILL.md", "references/audit.md", "schemas/evidence-v1.schema.json"]
        with zipfile.ZipFile(io.BytesIO((ROOT / "claude/same-page-claude-skill.zip").read_bytes())) as z:
            self.assertEqual(sorted(z.namelist()), sorted(["same-page/LICENSE"] + [f"same-page/{n}" for n in names]))
            for n in names:
                want = (SKILL / n).read_bytes()
                self.assertEqual(z.read(f"same-page/{n}"), want)
                self.assertEqual((ROOT / "plugins/same-page/skills/same-page" / n).read_bytes(), want)
            self.assertEqual(z.read("same-page/LICENSE"), (ROOT / "LICENSE").read_bytes())
        self.assertEqual((ROOT / "plugins/same-page/LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertFalse(list((ROOT / "plugins").rglob("*.zip")))

    def test_single_files_stand_alone(self):
        for rel in ("same-page.md", "grok/audit.md"):
            with self.subTest(rel):
                body = text(rel)
                self.assertNotIn("references/audit.md", body)
                schema = body.split("`evidence-v1.schema.json`:\n\n```json\n")[1].split("\n```")[0]
                self.assertEqual(json.loads(schema), load(SKILL / "schemas/evidence-v1.schema.json"))
        self.assertIn("utm_medium=skill", text("same-page.md"))
        self.assertNotIn("utm_medium=claude", text("same-page.md"))


class Instructions(unittest.TestCase):
    def test_audit_rules_add_no_promotion(self):
        self.assertNotRegex(text("skills/same-page/references/audit.md"), r"https?://(www\.)?salespeak|utm_")

    def test_config_errors_are_valid_json_with_known_codes(self):
        blocks = re.findall(r"```json\n(\{\"error\".*?)\n```", text("skills/same-page/references/audit.md"))
        self.assertEqual({json.loads(b)["error"]["code"] for b in blocks}, {"invalid_config", "unsupported_capability"})

    def test_every_grok_skill_covers_headless_mode(self):
        for name in ("instructions.txt", "getting-started.md", "page-check.md", "bot-check.md", "weekly-recheck.md", "fix-this.md"):
            self.assertIn("eadless mode", text(f"grok/{name}"), name)
        rules = text("grok/instructions.txt")
        self.assertLess(rules.index("Headless mode comes before"), rules.index("Getting started"))
        self.assertLess(rules.index("unsupported_capability"), rules.index("Everything below is for normal use"))

    def test_official_registry_domains_are_documented(self):
        for rel in ("README.md", "skills/same-page/references/audit.md"):
            for domain in ("fda.gov", "nist.gov", "a2la.org", "astm.org", "iso.org", "iec.ch"):
                self.assertIn(domain, text(rel), rel)


if __name__ == "__main__":
    unittest.main()
