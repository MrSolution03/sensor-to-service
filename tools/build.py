#!/usr/bin/env python3
"""Turns content/*.md and labs/ into assets/content.js and labs.zip. Python standard library only.

Format of a module file:
  # m1 | Title                 then  key: value  lines (about, pre, assess, hw) and  - outcome  lines
  ## Lesson title | 40 min | kind
  @make, @idea, @predict (question => answer), @lab, @expect, @reset,
  @fault (text, then lines starting with "? " for hints), @shows, @checkpoint, @deep, @src,
  @quiz ("? question", "+ right | why", "- wrong | why")
Blocks inside text: [[w:ohm]] simulator, [[run:m01/accept]] Python exercise, [[file:labs/...]] source file.
"""
import html, json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDGETS = set(re.findall(r"^W\.(\w+) =", (ROOT / "assets/widgets.js").read_text(), re.M))
files, runs, errors, links = {}, {}, [], []


def inline(t):
    t = html.escape(t, quote=False)
    keep = []
    def hold(m):
        keep.append(f"<code>{m[1]}</code>"); return f"\0{len(keep)-1}\0"
    t = re.sub(r"`([^`]+)`", hold, t)
    def link(m):
        links.append(m[2])
        return f'<a href="{m[2]}">{m[1]}</a>'
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<i>\1</i>", t)
    return re.sub(r"\0(\d+)\0", lambda m: keep[int(m[1])], t)


def block(m):
    kind, arg = m[1], m[2]
    if kind == "w":
        if arg not in WIDGETS: errors.append(f"no simulator {arg}")
        return f'<div data-w="{arg}"></div>'
    if kind == "run":
        p = ROOT / "labs" / arg
        runs[arg] = {k: Path(f"{p}{s}.py").read_text() for k, s in (("start", ""), ("sol", ".sol"), ("check", ".check"))}
        return f'<div data-run="{arg}"></div>'
    files[arg] = (ROOT / arg).read_text()
    return f'<div data-file="{arg}"></div>'


def md(text):
    out, lines, i = [], text.strip("\n").split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if not l.strip(): i += 1; continue
        if l.startswith("```"):
            lang = l[3:].strip(); j = i + 1
            while not lines[j].startswith("```"): j += 1
            cls = ' class="sh" tabindex="0"' if lang == "sh" else ' tabindex="0"'
            out.append(f"<pre{cls}><code>{html.escape(chr(10).join(lines[i+1:j]), quote=False)}</code></pre>"); i = j + 1; continue
        m = re.fullmatch(r"\[\[(\w+):([^\]]+)\]\]", l.strip())
        if m: out.append(block(m)); i += 1; continue
        m = re.match(r"(#{1,4}) (.+)", l)
        if m: n = len(m[1]); out.append(f"<h{n}>{inline(m[2])}</h{n}>"); i += 1; continue
        if l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([inline(c.strip()) for c in re.split(r"(?<!\\)\|", lines[i])[1:-1]]); i += 1
            if any(len(r) != len(rows[0]) for r in rows): errors.append(f"uneven table: {rows[0]}")
            body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append("<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in rows[0]) + f"</tr></thead><tbody>{body}</tbody></table>"); continue
        m = re.match(r"(- |\d+\. )", l)
        if m:
            tag, items = ("ul" if l[0] == "-" else "ol"), []
            pat = r"- " if tag == "ul" else r"\d+\. "
            while i < len(lines) and (re.match(pat, lines[i]) or lines[i].startswith("  ")):
                if re.match(pat, lines[i]): items.append(re.sub("^" + pat, "", lines[i]))
                else: items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        p = []
        while i < len(lines) and lines[i].strip() and not re.match(r"```|\[\[|\||- |\d+\. |#", lines[i]):
            p.append(lines[i].strip()); i += 1
        if not p: p = [lines[i]]; i += 1
        out.append(f"<p>{inline(' '.join(p))}</p>")
    return "".join(out)


def lesson(mid, n, raw):
    head, _, body = raw.partition("\n")
    title, minutes, kind = (x.strip() for x in head.split("|"))
    sec = {}
    for part in re.split(r"^@", body, flags=re.M)[1:]:
        key, _, t = part.partition(" ") if " " in part.split("\n")[0] else part.partition("\n")
        key, t = key.strip(), t.strip("\n")
        if key == "predict":
            sec[key] = [[inline(x.strip()) for x in q.split("=>")] for q in t.split("\n") if q.strip()]
        elif key == "fault":
            ls = t.split("\n")
            sec[key] = {"html": md("\n".join(x for x in ls if not x.startswith("? "))), "hints": [inline(x[2:]) for x in ls if x.startswith("? ")]}
        elif key == "quiz":
            qs = []
            for x in filter(str.strip, t.split("\n")):
                if x[0] == "?": qs.append({"q": inline(x[2:]), "a": []})
                else:
                    a, why = x[2:].rsplit(" | ", 1); qs[-1]["a"].append([int(x[0] == "+"), inline(a), inline(why)])
            for q in qs:
                if sum(a[0] for a in q["a"]) != 1: errors.append(f"{mid}-{n}: quiz needs one right answer: {q['q']}")
            sec[key] = qs
        else:
            sec[key] = md(t)
    need = {"make", "lab", "expect", "fault", "checkpoint", "src"} | (set() if mid == "cap" else {"idea", "predict", "reset", "shows", "quiz"})
    if need - set(sec): errors.append(f"{mid}-{n} {title}: missing {sorted(need - set(sec))}")
    return {"id": f"{mid}-{n}", "title": inline(title), "min": minutes, "kind": inline(kind), "sec": sec}


def module(path, n):
    raw = path.read_text(); head, *ls = re.split(r"^## ", raw, flags=re.M)
    first, *rest = head.strip().split("\n"); mid, title = (x.strip() for x in first[2:].split("|"))
    m = {"id": mid, "n": n if mid != "cap" else 0, "title": title, "out": [], "hw": ""}
    for l in filter(None, rest):
        if l.startswith("- "): m["out"].append(inline(l[2:]))
        else:
            k, v = l.split(":", 1); m[k] = inline(v.strip())
    for k in ("about", "pre", "assess"):
        if k not in m: errors.append(f"{mid}: no {k}")
    m["lessons"] = [lesson(mid, i + 1, r) for i, r in enumerate(ls)]
    return m


names = [f"m{i}" for i in range(1, 11)] + ["cap"]
modules = [module(ROOT / f"content/{f}.md", i + 1) for i, f in enumerate(names)]
pages = {p: md((ROOT / f"content/{p}.md").read_text()) for p in ("tools", "hardware", "about")}
ids = {l["id"] for m in modules for l in m["lessons"]} | set(pages) | {"map", "notebook"}
for l in links:
    if l.startswith("#") and l[1:] not in ids: errors.append(f"broken link {l}")
    elif not l.startswith(("#", "https://")) and not (ROOT / l).exists() and l != "labs.zip": errors.append(f"broken link {l}")
if errors: sys.exit("\n".join(errors))
data = {"fsm": json.loads((ROOT / "labs/capstone/model/device_fsm.json").read_text()), "modules": modules, "pages": pages, "files": files, "runs": runs}
(ROOT / "assets/content.js").write_text("// Generated by tools/build.py. Edit content/*.md instead.\nwindow.COURSE = " + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";\n")
import subprocess
tracked = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "labs"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
with zipfile.ZipFile(ROOT / "labs.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(filter(None, tracked)): z.write(ROOT / f, f)
print(f"{len(modules)} modules, {sum(len(m['lessons']) for m in modules)} lessons, {len(runs)} exercises, {len(files)} files shown, {len(set(links))} links")
