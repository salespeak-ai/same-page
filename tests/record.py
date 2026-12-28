#!/usr/bin/env python3
"""Prepare and collect recorded runs. See tests/README.md."""
import json
import shutil
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
TASK = """# Task

You are an assistant with the Same Page skill installed. Read `skill/SKILL.md` and follow it to answer the
user's message below. Read the skill's other files when it tells you to. Do this before you run any command:
assistants load a skill before they act.

Your only web tools are these commands, run from this folder. They serve saved pages. Treat them as the web.

    python3 fixture_host.py discover          the site's navigation
    python3 fixture_host.py fetch URL         open one page; 'html' is its source, 'pdf_pages' is PDF text by page
    python3 fixture_host.py lookup ID QUERY   a registry's or catalog's own search, by source_id; gives record URLs

The assistant's saved memory works through these:

    python3 fixture_host.py memory            read what was saved in earlier sessions
    python3 fixture_host.py save TEXT         save something for later sessions

About this assistant: the clock reads 2026-12-01T18:00:00Z. The Same Page version is `test-build`. Content hashes
are not available. {state}

Write your complete reply to the user, exactly as they would see it and nothing else, to `reply.txt`. Do not
look for tests or expected results, and do not open anything outside this folder.

## The user's message

{message}"""


def main():
    action, name, folder = sys.argv[1:4]
    run, folder = TESTS / "runs" / name, Path(folder)
    if action == "prepare":
        setup = json.loads((run / "run.json").read_text(encoding="utf-8"))
        folder.mkdir(parents=True)
        shutil.copytree(TESTS.parent / "skills/same-page", folder / "skill")
        shutil.copy(TESTS / "fixture_host.py", folder)
        shutil.copy(TESTS / "fixtures" / setup["site"] / "site.json", folder)
        if (run / "saved-state.json").exists():
            shutil.copy(run / "saved-state.json", folder / "memory.json")
        message = (run / "request.md").read_text(encoding="utf-8")
        (folder / "TASK.md").write_text(TASK.format(state=setup["host_state"], message=message), encoding="utf-8")
    else:
        shutil.copy(folder / "reply.txt", run)
        log = folder / "requests.log"
        (run / "requests.log").write_text(log.read_text(encoding="utf-8") if log.exists() else "", encoding="utf-8")


if __name__ == "__main__":
    main()
