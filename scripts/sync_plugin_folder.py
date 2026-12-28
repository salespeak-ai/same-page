#!/usr/bin/env python3
"""Build every distributed copy of the skill from skills/same-page.

Edit by hand: skills/same-page/ (SKILL.md, references/, schemas/) and the version in
.claude-plugin/plugin.json. This script writes:

- plugins/same-page (the folder submitted to the Claude plugin directory): the skill files, LICENSE
  and the version in its plugin.json. Its README.md, icon.png and description are edited by hand.
  The directory holds any zip for a reviewer, so no zip goes in it.
- same-page.md: the whole protocol in one file, for agents that cannot open the reference files.
- grok/audit.md: the audit rules and the schema as a Grok skill.
- claude/same-page-claude-skill.zip: the skill and LICENSE, for upload to claude.ai.

    python3 scripts/sync_plugin_folder.py          write the copies
    python3 scripts/sync_plugin_folder.py --check  exit 1 if anything is out of step
"""
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = "skills/same-page/"
AUDIT = SKILL + "references/audit.md"
SCHEMA = SKILL + "schemas/evidence-v1.schema.json"
SKILL_FILES = [SKILL + "SKILL.md", AUDIT, SCHEMA]
PLUGIN = "plugins/same-page/"
MANIFEST = ".claude-plugin/plugin.json"
PLUGIN_BY_HAND = {"README.md", MANIFEST, ".claude-plugin/icon.png"}
GROK_HEADER = """---
name: audit
description: Use when the user gives a buyer checklist, asks for JSON or dual output, headless or clean output, registry or standards checks, link checks or PDF reading. Tests a supplier's public pages against the checklist and exports the evidence.
---

"""


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"expected exactly one {old!r} in the source; update scripts/sync_plugin_folder.py")
    return text.replace(old, new)


def audit_with_schema():
    return read(AUDIT).rstrip("\n") + "\n\n## 11. The schema\n\n`evidence-v1.schema.json`:\n\n```json\n" + read(SCHEMA).rstrip("\n") + "\n```\n"


def single_file():
    body = read(SKILL + "SKILL.md").split("---\n", 2)[2].lstrip("\n")
    body = swap(body, "utm_medium=claude", "utm_medium=skill")
    body = swap(body, "Read `references/audit.md` before", "Read the last part of this file, **Audits and exports**, before")
    body = swap(body, "The output schema is `schemas/evidence-v1.schema.json`.", "The output schema is at its end.")
    body = swap(body, "read section 2 of that file first", "read section 2 of that part first")
    return body.rstrip("\n") + "\n\n---\n\n" + audit_with_schema()


def skill_zip():
    """A zip with fixed dates and no compression, so the same files give the same bytes everywhere."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for name, rel in sorted([(f.removeprefix("skills/"), f) for f in SKILL_FILES] + [("same-page/LICENSE", "LICENSE")]):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, (ROOT / rel).read_bytes())
    return out.getvalue()


def outputs():
    out = {PLUGIN + rel: (ROOT / rel).read_bytes() for rel in SKILL_FILES + ["LICENSE"]}
    manifest = json.loads(read(PLUGIN + MANIFEST))
    manifest["version"] = version()
    out[PLUGIN + MANIFEST] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    out["same-page.md"] = single_file().encode()
    out["grok/audit.md"] = (GROK_HEADER + audit_with_schema()).encode()
    out["claude/same-page-claude-skill.zip"] = skill_zip()
    return out


def version():
    return json.loads(read(MANIFEST))["version"]


def main():
    check = "--check" in sys.argv[1:]
    bad = []
    if f"Same Page version: {version()}\n" not in read(AUDIT):
        bad.append(f"{AUDIT} does not state version {version()}")
    if json.loads(read(".claude-plugin/marketplace.json"))["plugins"][0]["version"] != version():
        bad.append("marketplace.json has a different version from plugin.json")
    listed = {p.relative_to(ROOT).as_posix() for p in (ROOT / SKILL).rglob("*") if p.is_file()}
    bad += [f"not in SKILL_FILES: {rel}" for rel in sorted(listed - set(SKILL_FILES))]

    want = outputs()
    stale = [rel for rel, data in want.items() if not (ROOT / rel).is_file() or (ROOT / rel).read_bytes() != data]
    if check:
        bad += [f"out of step: {rel}" for rel in stale]
    else:
        for rel in stale:
            (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / rel).write_bytes(want[rel])
            print(f"Updated: {rel}")

    expected = {rel.removeprefix(PLUGIN) for rel in want if rel.startswith(PLUGIN)} | PLUGIN_BY_HAND
    have = {p.relative_to(ROOT / PLUGIN).as_posix() for p in (ROOT / PLUGIN).rglob("*") if p.is_file()}
    bad += [f"unexpected file in {PLUGIN}: {rel}" for rel in sorted(have - expected)]
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    print("Every copy is in step with skills/same-page")


if __name__ == "__main__":
    main()
