#!/usr/bin/env python3
"""
Rebuild daily.html and questions.html from thoughts.md and questions.md.
Only regenerates a page when its source Markdown is newer than the last build.

Usage (from inside either site directory):
  python3 build.py          # incremental
  python3 build.py --force  # rebuild everything
"""

import hashlib
import re
import sys
from pathlib import Path

SITE = Path(__file__).parent.name
CACHE = Path(".build-cache")

STYLES = {
    "not-your-church-faith": {
        "bg": "#fffcf6",
        "text": "#1e293b",
        "muted": "#64748b",
        "accent": "#d96b00",
        "line": "#e7dfd0",
        "title": "Not Your Church",
        "daily_intro": "Short notes on Mondays, Wednesdays, and Fridays. One honest observation and one question.",
        "questions_intro": "Questions answered at length. Newest first.",
        "footer_note": "Independent. Founder-led. Not therapy.",
        "meta_daily": "Short, honest notes on faith, doubt, and what remains when help was promised but never arrived.",
        "meta_questions": "Questions and longer answers about faith, doubt, and broken promises of help.",
    },
    "what-remains-sacred": {
        "bg": "#f7f4ef",
        "text": "#1c1917",
        "muted": "#57534e",
        "accent": "#7c5e3c",
        "line": "#e7e2db",
        "title": "What Remains Sacred",
        "daily_intro": "Short notes on Tuesdays, Thursdays, and Saturdays. One honest observation and one question. No religious framing required.",
        "questions_intro": "Questions answered at length. Newest first. No religious framing required.",
        "footer_note": "Independent. Founder-led.",
        "meta_daily": "Short notes on meaning, suffering, and ordinary life without requiring belief.",
        "meta_questions": "Questions and longer answers about meaning, suffering, and ordinary life without requiring belief.",
    },
}

NAV = '''  <nav>
    <a href="index.html">Home</a>
    <a href="daily.html"{daily_active}>Daily</a>
    <a href="questions.html"{questions_active}>Questions</a>
    <a href="journal.html">Journal</a>
    <a href="videos.html">Videos</a>
    <a href="about.html">About</a>
  </nav>'''

NAV_CSS = '''  nav {{
    padding: 2rem 0 0;
    font-family: system-ui, -apple-system, sans-serif;
    font-size: 0.85rem;
    color: var(--muted);
  }}
  nav a {{ color: var(--muted); text-decoration: none; margin-right: 1.1rem; }}
  nav a:hover, nav a.active {{ color: var(--accent); }}'''

def file_hash(path: Path) -> str:
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]

def load_cache() -> dict:
    if not CACHE.exists():
        return {}
    cache = {}
    for line in CACHE.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            cache[k.strip()] = v.strip()
    return cache

def save_cache(cache: dict):
    lines = [f"{k}={v}" for k, v in sorted(cache.items())]
    CACHE.write_text("\n".join(lines) + "\n", encoding="utf-8")

def parse_blocks(text: str):
    blocks = []
    parts = re.split(r"(?m)^---\s*$", text.strip())
    for part in parts:
        part = part.strip()
        if not part:
            continue
        lines = part.splitlines()
        meta = {}
        body_start = 0
        for i, line in enumerate(lines):
            if ":" in line and line.split(":", 1)[0].strip() in ("date", "title", "question"):
                key, val = line.split(":", 1)
                meta[key.strip()] = val.strip()
                body_start = i + 1
            else:
                break
        body = "\n".join(lines[body_start:]).strip()
        q_match = re.search(r"\nQuestion:\s*(.+)$", body, re.DOTALL)
        question = meta.get("question", "")
        if q_match and not question:
            question = q_match.group(1).strip()
            body = body[: q_match.start()].strip()
        if meta.get("title") or body:
            blocks.append({"meta": meta, "body": body, "question": question})
    return blocks

def render_daily(blocks, s):
    notes = []
    for b in blocks:
        paras = "".join(f"<p>{p.strip()}</p>\n" for p in b["body"].split("\n\n") if p.strip())
        q = f'<p class="question">{b["question"]}</p>' if b["question"] else ""
        notes.append(f'''  <article class="note">
    <div class="note-date">{b["meta"].get("date","")}</div>
    <h2>{b["meta"].get("title","")}</h2>
    {paras}{q}
  </article>''')
    notes_html = "\n\n".join(notes)
    nav = NAV.format(daily_active=' class="active"', questions_active="")
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Daily — {s["title"]}</title>
<meta name="description" content="{s["meta_daily"]}">
<style>
  :root {{
    --bg: {s["bg"]};
    --text: {s["text"]};
    --muted: {s["muted"]};
    --accent: {s["accent"]};
    --line: {s["line"]};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: Georgia, "Iowan Old Style", "Palatino Linotype", serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.7;
    font-size: 1.125rem;
  }}
  .wrap {{ max-width: 680px; margin: 0 auto; padding: 0 1.5rem; }}
{NAV_CSS}
  header {{ padding: 2.5rem 0 2rem; border-bottom: 1px solid var(--line); }}
  h1 {{ font-size: clamp(1.9rem, 5vw, 2.4rem); font-weight: 500; margin: 1rem 0 0.5rem; letter-spacing: -0.02em; }}
  .intro {{ color: var(--muted); font-size: 1rem; margin-top: 0.5rem; }}
  .note {{ padding: 2.25rem 0; border-bottom: 1px solid var(--line); }}
  .note-date {{ font-family: system-ui, sans-serif; font-size: 0.8rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--accent); margin-bottom: 0.4rem; }}
  .note h2 {{ font-size: 1.35rem; font-weight: 500; margin-bottom: 0.75rem; letter-spacing: -0.01em; }}
  .note p {{ margin-bottom: 0.9rem; }}
  .note .question {{ margin-top: 1rem; font-style: italic; color: var(--muted); }}
  footer {{ padding: 2.5rem 0 3rem; font-family: system-ui, sans-serif; font-size: 0.9rem; color: var(--muted); }}
  footer a {{ color: var(--accent); text-decoration: none; }}
  .ask {{ margin-top: 1.25rem; }}
</style>
</head>
<body>
<div class="wrap">
{nav}
  <header>
    <h1>Daily</h1>
    <p class="intro">{s["daily_intro"]}</p>
  </header>

{notes_html}

  <footer>
    <p>{s["footer_note"]}</p>
    <p class="ask"><a href="questions.html">Questions & answers</a> · <a href="mailto:11constantindan@gmail.com">Ask a question</a></p>
    <p style="margin-top: 1rem;"><a href="index.html">← Back to {s["title"]}</a></p>
  </footer>
</div>
</body>
</html>'''

def render_questions(blocks, s):
    qas = []
    for b in blocks:
        paras = "".join(f"<p>{p.strip()}</p>\n" for p in b["body"].split("\n\n") if p.strip())
        q_line = f'<p class="question">{b["question"]}</p>' if b["question"] else ""
        qas.append(f'''  <article class="qa">
    <div class="qa-date">{b["meta"].get("date","")}</div>
    <h2>{b["meta"].get("title","")}</h2>
    {q_line}
    {paras}
  </article>''')
    qas_html = "\n\n".join(qas)
    nav = NAV.format(daily_active="", questions_active=' class="active"')
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Questions — {s["title"]}</title>
<meta name="description" content="{s["meta_questions"]}">
<style>
  :root {{
    --bg: {s["bg"]};
    --text: {s["text"]};
    --muted: {s["muted"]};
    --accent: {s["accent"]};
    --line: {s["line"]};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: Georgia, "Iowan Old Style", "Palatino Linotype", serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.7;
    font-size: 1.125rem;
  }}
  .wrap {{ max-width: 680px; margin: 0 auto; padding: 0 1.5rem; }}
{NAV_CSS}
  header {{ padding: 2.5rem 0 2rem; border-bottom: 1px solid var(--line); }}
  h1 {{ font-size: clamp(1.9rem, 5vw, 2.4rem); font-weight: 500; margin: 1rem 0 0.5rem; letter-spacing: -0.02em; }}
  .intro {{ color: var(--muted); font-size: 1rem; margin-top: 0.5rem; }}
  .qa {{ padding: 2.25rem 0; border-bottom: 1px solid var(--line); }}
  .qa-date {{ font-family: system-ui, sans-serif; font-size: 0.8rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--accent); margin-bottom: 0.4rem; }}
  .qa h2 {{ font-size: 1.25rem; font-weight: 500; margin-bottom: 0.75rem; }}
  .qa .question {{ font-style: italic; color: var(--muted); margin-bottom: 1rem; }}
  .qa p {{ margin-bottom: 0.9rem; }}
  footer {{ padding: 2.5rem 0 3rem; font-family: system-ui, sans-serif; font-size: 0.9rem; color: var(--muted); }}
  footer a {{ color: var(--accent); text-decoration: none; }}
</style>
</head>
<body>
<div class="wrap">
{nav}
  <header>
    <h1>Questions</h1>
    <p class="intro">{s["questions_intro"]}</p>
  </header>

{qas_html}

  <footer>
    <p><a href="mailto:11constantindan@gmail.com">Ask a question</a> · <a href="daily.html">Daily notes</a></p>
    <p style="margin-top: 1rem;"><a href="index.html">← Back to {s["title"]}</a></p>
  </footer>
</div>
</body>
</html>'''

def needs_rebuild(src: Path, key: str, cache: dict, force: bool) -> bool:
    if force or not src.exists():
        return True
    current = file_hash(src)
    return cache.get(key) != current

def main():
    force = "--force" in sys.argv
    s = STYLES.get(SITE)
    if not s:
        raise SystemExit(f"Unknown site directory: {SITE}")

    cache = load_cache()
    changed = False

    thoughts_path = Path("thoughts.md")
    if needs_rebuild(thoughts_path, "thoughts", cache, force):
        text = thoughts_path.read_text(encoding="utf-8") if thoughts_path.exists() else ""
        blocks = parse_blocks(text)
        Path("daily.html").write_text(render_daily(blocks, s), encoding="utf-8")
        cache["thoughts"] = file_hash(thoughts_path)
        print(f"Rebuilt daily.html ({len(blocks)} notes)")
        changed = True
    else:
        print("daily.html up to date")

    questions_path = Path("questions.md")
    if needs_rebuild(questions_path, "questions", cache, force):
        text = questions_path.read_text(encoding="utf-8") if questions_path.exists() else ""
        blocks = parse_blocks(text)
        Path("questions.html").write_text(render_questions(blocks, s), encoding="utf-8")
        cache["questions"] = file_hash(questions_path)
        print(f"Rebuilt questions.html ({len(blocks)} Q&As)")
        changed = True
    else:
        print("questions.html up to date")

    if changed:
        save_cache(cache)
    else:
        print("Nothing to do.")

if __name__ == "__main__":
    main()
