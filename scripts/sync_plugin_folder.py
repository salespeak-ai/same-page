#!/usr/bin/env python3
"""Keep plugins/same-page (the folder submitted to the Claude plugin directory) in step with the root.

The directory reads one plugin folder. The repository root also holds a zip and files for other
assistants, and any zip in the submitted folder is held for a reviewer. So the submitted folder
carries only the skill, the license, a manifest, an icon and its own README.

Copied from the root: skills/same-page/SKILL.md, LICENSE, and the version in plugin.json.
Edited by hand in plugins/same-page: README.md, icon.png and the description in plugin.json.

    python3 scripts/sync_plugin_folder.py          copy from the root
    python3 scripts/sync_plugin_folder.py --check  exit 1 if anything is out of step
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "same-page"
COPIES = ["skills/same-page/SKILL.md", "LICENSE"]
MANIFEST = Path(".claude-plugin") / "plugin.json"
ICON = ".claude-plugin/icon.png"
EXPECTED = {*COPIES, "README.md", MANIFEST.as_posix(), ICON}


def main():
    check = "--check" in sys.argv[1:]
    stale = []

    for rel in COPIES:
        source, target = (ROOT / rel).read_bytes(), PLUGIN / rel
        if not target.exists() or target.read_bytes() != source:
            stale.append(rel)
            if not check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source)

    version = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))["version"]
    manifest = json.loads((PLUGIN / MANIFEST).read_text(encoding="utf-8"))
    if manifest["version"] != version:
        stale.append(f"{MANIFEST.as_posix()} version")
        if not check:
            manifest["version"] = version
            (PLUGIN / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    extra = sorted({p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file()} - EXPECTED)
    if extra:
        print("Unexpected files in plugins/same-page: " + ", ".join(extra))
    if stale:
        print(("Out of step: " if check else "Updated: ") + ", ".join(stale))
    if extra or (check and stale):
        sys.exit(1)
    print("plugins/same-page is in step with the root")


if __name__ == "__main__":
    main()
