#!/usr/bin/env python3
"""Render a run's notes directory as one self-contained HTML page, for local reading only.

Usage: render_report.py NOTES_DIR [--worktree PATH] [-o OUTPUT]

Puts SUMMARY.md first, then every other report as a section you can open. The page links
to files on this machine and may quote absolute paths, so it is for the person who ran the
pass: never commit, publish or attach it. Share SUMMARY.md instead.
Default output: NOTES_DIR/report.html. Standard library only (Python 3.8+).
"""

import argparse
import datetime
import html
import os
import re
import sys

# Shown in this order after SUMMARY.md; any other *.md in the directory follows.
ORDER = [
    "REVIEW-summary.md", "HANDOFF.md", "VERIFICATION.md", "REVIEW.md", "UNITS.md",
    "TESTS.md", "REVIEW-tests.md", "VALIDATION.md", "ANALYSIS.md", "MIGRATION_NOTES.md",
]


def inline(text):
    text = html.escape(text, quote=False)
    spans = []

    def keep(match):
        spans.append("<code>" + match.group(1) + "</code>")
        return f"\0{len(spans) - 1}\0"

    text = re.sub(r"`([^`]+)`", keep, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                  lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', text)
    return re.sub(r"\0(\d+)\0", lambda m: spans[int(m.group(1))], text)


def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], [r for r in cells[2:]]
    out = ["<table><thead><tr>"]
    out += [f"<th>{inline(c)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def markdown(text):
    """Small Markdown subset: headings, fences, tables, lists, quotes, paragraphs."""
    lines = text.splitlines()
    out, para, i = [], [], 0

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush()
            i += 1
            block = []
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(block)) + "</code></pre>")
        elif re.match(r"#{1,6} ", line):
            flush()
            level = min(len(line) - len(line.lstrip("#")) + 1, 6)
            out.append(f"<h{level}>{inline(line.lstrip('#').strip())}</h{level}>")
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"\|?\s*:?-", lines[i + 1]):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append(table(rows))
            continue
        elif re.match(r"\s*([-*]|\d+\.) ", line):
            flush()
            tag = "ol" if re.match(r"\s*\d+\.", line) else "ul"
            items = []
            while i < len(lines) and lines[i].strip():
                item = lines[i]
                if re.match(r"\s*([-*]|\d+\.) ", item):
                    items.append(re.sub(r"^\s*([-*]|\d+\.) ", "", item))
                elif items:
                    items[-1] += " " + item.strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items)
                       + f"</{tag}>")
            continue
        elif line.startswith(">"):
            flush()
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i].lstrip("> "))
                i += 1
            out.append("<blockquote>" + inline(" ".join(quote)) + "</blockquote>")
            continue
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
        i += 1
    flush()
    return "\n".join(out)


CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--muted:#5f6368;--line:#d0d4d9;--code:#f3f4f6;--warn:#8a4b00;
--warnbg:#fff4e0;--link:#0b57d0}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--fg:#e8eaed;--muted:#a0a4a8;
--line:#3c4043;--code:#23262a;--warn:#ffcc80;--warnbg:#3a2a10;--link:#8ab4f8}}
body{background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif;margin:0}
main{max-width:58rem;margin:0 auto;padding:1.5rem}
h1{font-size:1.6rem;margin:.2rem 0}h2{font-size:1.25rem;margin-top:1.6rem}
h3,h4{font-size:1.05rem}a{color:var(--link)}.muted{color:var(--muted)}
.banner{background:var(--warnbg);color:var(--warn);border:1px solid var(--warn);
border-radius:6px;padding:.6rem .9rem;margin:1rem 0}
code{background:var(--code);padding:.05rem .3rem;border-radius:4px;font-size:.92em}
pre{background:var(--code);padding:.8rem;border-radius:6px;overflow-x:auto}
pre code{padding:0;background:none}
table{border-collapse:collapse;margin:.8rem 0;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:.35rem .6rem;text-align:left;vertical-align:top}
details{border:1px solid var(--line);border-radius:6px;margin:.7rem 0;padding:.2rem .9rem}
summary{cursor:pointer;font-weight:600;padding:.4rem 0}
blockquote{border-left:3px solid var(--line);margin:.6rem 0;padding-left:.8rem;
color:var(--muted)}
"""


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("notes")
    parser.add_argument("--worktree", help="worktree path, linked from the page")
    parser.add_argument("-o", "--output")
    args = parser.parse_args(argv[1:])

    notes = os.path.abspath(args.notes)
    if not os.path.isdir(notes):
        print(f"{notes}: not a directory", file=sys.stderr)
        return 2
    present = sorted(f for f in os.listdir(notes) if f.endswith(".md"))
    names = [f for f in ["SUMMARY.md"] + ORDER if f in present]
    names += [f for f in present if f not in names]
    if not names:
        print(f"{notes}: no Markdown reports", file=sys.stderr)
        return 1

    title = os.path.basename(notes)
    parts = [f"<h1>{html.escape(title)}</h1>",
             f'<p class="muted">Rendered {datetime.datetime.now():%Y-%m-%d %H:%M} from '
             f'<a href="file://{html.escape(notes)}/">{html.escape(notes)}</a>']
    if args.worktree:
        wt = os.path.abspath(args.worktree)
        parts[-1] += f' · worktree <a href="file://{html.escape(wt)}/">{html.escape(wt)}</a>'
    parts[-1] += "</p>"
    parts.append('<div class="banner">Local only. This page links to files on this machine. '
                 "Do not commit, publish or attach it; share <code>SUMMARY.md</code> "
                 "instead.</div>")
    if "SUMMARY.md" not in names:
        parts.append('<div class="banner">No <code>SUMMARY.md</code> yet: the manager writes '
                     "it at the end of the run.</div>")

    for name in names:
        with open(os.path.join(notes, name), encoding="utf-8", errors="replace") as handle:
            body = markdown(handle.read())
        link = f'<a href="file://{html.escape(os.path.join(notes, name))}">{name}</a>'
        if name == "SUMMARY.md":
            parts.append(f"<section>{body}<p class=\"muted\">Source: {link}</p></section>")
        else:
            parts.append(f"<details><summary>{html.escape(name)}</summary>{body}"
                         f"<p class=\"muted\">Source: {link}</p></details>")

    others = sorted(f for f in os.listdir(notes)
                    if not f.endswith(".md") and f != "report.html" and not f.startswith("."))
    if others:
        parts.append("<h2>Other files</h2><ul>" + "".join(
            f'<li><a href="file://{html.escape(os.path.join(notes, f))}">{html.escape(f)}</a>'
            "</li>" for f in others) + "</ul>")

    page = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{html.escape(title)} (local report)</title><style>{CSS}</style></head>"
            f"<body><main>{''.join(parts)}</main></body></html>\n")
    output = args.output or os.path.join(notes, "report.html")
    with open(output, "w", encoding="utf-8") as handle:
        handle.write(page)
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
