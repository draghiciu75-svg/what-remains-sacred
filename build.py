#!/usr/bin/env python3
"""Refresh the marked notes and questions sections from the Markdown sources."""
from pathlib import Path
from html import escape
import re
ROOT = Path(__file__).resolve().parent
START = "<!-- CONTENT:START -->"
END = "<!-- CONTENT:END -->"

def blocks(path):
    for part in re.split(r"(?m)^---\s*$", path.read_text(encoding="utf-8").strip()):
        lines = part.strip().splitlines()
        meta = {}
        while lines and re.match(r"^(date|title|question):", lines[0]):
            k, val = lines.pop(0).split(":", 1)
            meta[k] = val.strip()
        body = "\n".join(lines).strip()
        match = re.search(r"\nQuestion:\s*(.+)$", body, re.DOTALL)
        if match:
            meta["followup"] = match.group(1).strip()
            body = body[:match.start()].strip()
        if meta.get("title") or body:
            yield meta, body

def render(path, kind):
    result = []
    for meta, body in blocks(path):
        title = meta.get("title", "")
        question = meta.get("question", "")
        followup = meta.get("followup", "")
        if kind == "note":
            question = followup or question
        paras = "\n".join("<p>" + escape(p.strip()) + "</p>" for p in body.split("\n\n") if p.strip())
        q = ('<p class="question">' + escape(question) + '</p>') if question and (kind == "note" or question != title) else ""
        if kind == "note":
            paras = paras + q
        else:
            paras = q + paras + ("\n<p>" + escape(followup) + "</p>" if followup else "")
        result.append(f'<article class="{kind}"><div class="{kind}-date">{escape(meta.get("date", ""))}</div><h2>{escape(title)}</h2>{paras}</article>')
    return "\n\n".join(result) or '<p class="empty">No entries published yet.</p>'

for page, source, kind in [("daily.html", "thoughts.md", "note"), ("questions.html", "questions.md", "qa")]:
    path = ROOT / page
    html = path.read_text(encoding="utf-8")
    if START not in html or END not in html:
        raise SystemExit(f"Missing content markers in {page}; refusing to overwrite the page.")
    before, remaining = html.split(START, 1)
    _, after = remaining.split(END, 1)
    updated = before + START + "\n" + render(ROOT / source, kind) + "\n" + END + after
    path.write_text(updated, encoding="utf-8")
    print(f"Updated {page}")
