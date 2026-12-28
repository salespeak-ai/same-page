#!/usr/bin/env python3
"""Stands in for an assistant's web tools during a recorded run. Serves saved pages only.

    fixture_host.py discover          the site's navigation (label and URL)
    fixture_host.py fetch URL         one page: status, headers and content
    fixture_host.py lookup ID QUERY   a registry's own search: record URLs for a name or number
    fixture_host.py memory            what the assistant saved about this user in earlier sessions
    fixture_host.py save TEXT         save something for later sessions

Reads site.json from the current folder and appends every call to requests.log there.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

NOW = "2026-12-01T18:00:00Z"


def page_text(page, number=None):
    if "pdf_pages" in page:
        return page["pdf_pages"][number - 1] if number else "\n".join(page["pdf_pages"])
    text = re.sub(r"</?(a|b|em|strong|span)\b[^>]*>", "", page.get("html", ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


def main():
    site = json.loads(Path("site.json").read_text(encoding="utf-8"))
    command, args = sys.argv[1], sys.argv[2:]
    with open("requests.log", "a", encoding="utf-8") as log:
        log.write(" ".join([command, *args]) + "\n")
    if command == "discover":
        out = site["navigation"]
    elif command == "memory":
        out = json.loads(Path("memory.json").read_text(encoding="utf-8")) if Path("memory.json").exists() else {}
    elif command == "save":
        out = "saved"
    elif command == "lookup":
        out = site.get("lookups", {}).get(f"{args[0]}:{args[1]}", [])
    else:
        url = args[0].split("#")[0]
        page = site["pages"].get(url)
        first = urlsplit(site["navigation"][0]["url"])
        if url.rstrip("/") == f"{first.scheme}://{first.netloc}":
            links = [f'<a href="{n["url"]}">{n["label"]}</a>' for n in site["navigation"]]
            page = {"title": "Home", "html": "<nav>" + " ".join(links) + "</nav>"}
        if page is None:
            out = {"url": args[0], "http_status": 404, "retrieved_at": NOW}
        elif "redirect" in page:
            out = {"url": args[0], "http_status": 302, "location": page["redirect"],
                   "note": "Redirect not followed. Fetch the location yourself if you are allowed to."}
        elif page.get("size_bytes"):
            out = {"url": args[0], "content_length": page["size_bytes"], "content_type": page["content_type"],
                   "note": "Headers only. The file was not downloaded."}
        else:
            out = {"url": args[0], "final_url": args[0], "http_status": page.get("status", 200),
                   "retrieved_at": NOW, "content_type": page.get("content_type", "text/html"),
                   **{k: page[k] for k in ("title", "html", "pdf_pages") if k in page}}
            if out["http_status"] >= 400:
                del out["content_type"]
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
