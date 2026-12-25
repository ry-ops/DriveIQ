"""Build DriveIQ's GitHub Pages site: python3 site/build.py [OUTDIR] (default: _site).

Standard library only, so building needs nothing but Python. It writes the landing page
(index.html), the setup guide (setup/) and the planner (planner/), plus a 404 and the files machines
read. The facts come from the repository through site/source.py: the README, docs/SETUP.md,
CHANGELOG.md and the app's own code. The pictures come from site/art.py.

The dashboard, the lock and the planner run DriveIQ's own code, not a copy of it: site/engine.mjs
strips the types from the app's TypeScript and saves it as site/engine.js, and what that code says
about the demo car as site/engine.json, which this script prints into the page so it reads the same
without JavaScript. If the app's source changes, run node site/engine.mjs (the Pages workflow does
it on every build).

ry-ops copy is first person singular. The docs say "you"; the FAQ and the setup guide quote them word
for word, and site/test_site.py checks every quote is in the repo.

python3 site/build.py --og redraws site/og.png from site/art.py with librsvg and stamps
site/og.json; site/test_site.py fails when the stamp is stale. site/PLAYBOOK.md is the benchmark
every ry-ops project site matches.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
import struct
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import source as S  # noqa: E402

NAME = "DriveIQ"
SLUG = "ry-ops/DriveIQ"
SITE = "https://ry-ops.github.io/DriveIQ/"
SETUP = SITE + "setup/"
PLANNER = SITE + "planner/"
REPO = "https://github.com/ry-ops/DriveIQ"
BLOB = REPO + "/blob/main/"
TREE = REPO + "/tree/main/"
BRAND = "ry-ops"
BRAND_URL = "https://ry-ops.dev"
TITLE = "DriveIQ: a private car maintenance tracker that reads your owner's manual"
DESC = ("Track your car's service history, see what's due next and ask your owner's manual questions. "
        "Open source, on your own Cloudflare account.")
SETUP_TITLE = "Set up DriveIQ on your own Cloudflare account, in four stops"
SETUP_DESC = "The whole setup guide as a checklist you can come back to: the API key, the deploy, the login and first use, with a troubleshooting finder."
PLAN_TITLE = "When is my next car service due? A free maintenance planner"
PLAN_DESC = "Type your odometer and what's been done, and see which services are overdue, due soon or on schedule. It runs in your browser and saves nothing."
STAR = art.STAR
F = S.facts()
E = S.engine()
DEMO = S.demo()
CAR = f"{DEMO['vehicle']['year']} {DEMO['vehicle']['make']} {DEMO['vehicle']['model']}"

# Each README section maps to the question it answers and its anchor on the page. A README section
# that isn't listed here fails the build, so a new section can't silently go missing.
QUESTIONS = {
    "What it does": ("what", "What is DriveIQ?"),
    "Set it up": ("setup", "How do I set it up?"),
    "How it's built": ("built", "Where does my data live?"),
    "Under the hood": ("aiana", "What happens when I ask Aiana a question?"),
    "Upgrading from v1": ("upgrade", "I used version 1. What changes?"),
    "Development": ("develop", "Can I change it?"),
    "License": ("free", "Is DriveIQ free?"),
}

# docs/SETUP.md's sections, the same way. The numbered ones are the stops on setup/.
SETUP_ANCHORS = {
    "Before you start": "before",
    "1. Get an Anthropic API key": "key",
    "2. Deploy to Cloudflare": "deploy",
    "3. Turn on the login (required)": "login",
    "4. First use": "first-use",
    "Troubleshooting": "trouble",
    "Manual install (command line)": "manual-install",
    "Updating": "updating",
}

# Anchors for bands that aren't README sections.
EXTRA = {
    "look": "What does it look like?",
    "forecast": "How does it know what my car needs next?",
    "manual": "How do I add my owner's manual?",
    "lock": "Who can see my records?",
    "recalls": "Does it check for recalls?",
    "changes": "What's new in DriveIQ?",
    "faq": "DriveIQ FAQ",
}

# FAQ answers are passages from the README, docs/SETUP.md and CHANGELOG.md, word for word
# (site/test_site.py checks each).
FAQ = [
    ("Can it track more than one car?",
     "DriveIQ is **single-owner by design**: one vehicle, one shared Aiana conversation, one login. Everything it stores lives in your own Cloudflare account."),
    ("Do my documents leave my account?",
     "Your documents are read in your browser and never leave your Cloudflare account, except for the excerpts sent to Claude with each question."),
    ("How long does setup take?",
     "Plan on about 20 minutes, most of it waiting for the first deploy and for your owner's manual to upload."),
    ("What do the Cloudflare and Anthropic accounts cost?",
     "Both bill by usage beyond what their plans include."),
    ("Why does DriveIQ stay locked after I deploy it?",
     "DriveIQ holds your service history and spends your Anthropic key, so it refuses to work until it's behind **Cloudflare Access**."),
    ("Do I have to give it my VIN?",
     "The VIN is optional."),
    ("How long does a big manual take to upload?",
     "A 500-page manual takes a few minutes; the text is searchable as soon as the first part finishes."),
    ("Which AI model does Aiana use, and can I change it?",
     "DriveIQ uses **Claude Haiku 5.5** by default, which is quick and works well for answering from your own documents. To use another model, "
     "change `CLAUDE_MODEL` in `wrangler.jsonc` (or under the Worker's **Settings** → **Variables and Secrets**)."),
    ("Does Aiana remember what I asked?",
     "One conversation shared across your devices, cleared after four idle hours."),
    ("Why do I have to sign in again?",
     "Normal when your Access session expires (24 hours by default). Change it in the Access application's settings."),
    ("How do I update my copy?",
     "Pull the latest changes from `ry-ops/DriveIQ` into your own repository and push. Workers Builds redeploys automatically and applies any new database tables."),
    ("Can I bring my data over from version 1?",
     "There's no automatic migration: deploy v2, add your vehicle, re-upload your documents, and re-enter your service history."),
]


# --- Markdown (only what the quoted passages, lists and tables need) ------------------------------

ITALIC = r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])"


def _link(url: str) -> str:
    if url.startswith(("http://", "https://", "#")):
        return url
    path = url.split("#")[0]
    return (TREE if (ROOT / path).is_dir() else BLOB) + url


def inline(md: str) -> str:
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", stash, md)
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(ITALIC, r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: f'<a href="{html.escape(_link(html.unescape(m.group(2))))}">{m.group(1)}</a>', s)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], s)


def plain(md: str) -> str:
    s = re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", md)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = s.replace("**", "").replace("`", "")
    s = re.sub(ITALIC, r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def code_block(code: str) -> str:
    return f'<pre data-copy><code>{html.escape(code.strip(chr(10)))}</code></pre>'


def table(caption: str, heads: list[str], rows: list[list[str]], *, tid: str = "") -> str:
    th = "".join(f'<th scope="col">{inline(h)}</th>' for h in heads)
    body = "".join(
        "<tr>" + f'<th scope="row">{inline(r[0])}</th>' + "".join(f"<td>{inline(c)}</td>" for c in r[1:]) + "</tr>"
        for r in rows)
    return (f'<table class="tbl stack"{f" id={chr(34)}{tid}{chr(34)}" if tid else ""}><caption class="sr">{html.escape(caption)}</caption>'
            f"<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>")


DEPLOY_MD = re.compile(r"\[!\[Deploy to Cloudflare\]\([^)]*\)\]\((https://deploy[^)]*)\)")


def blocks(md: str, *, todo: str = "", counter: list[int] | None = None, caption: str = "") -> str:
    """Paragraphs, tables, code and (nested) lists. With todo, a top-level numbered list becomes a
    checklist whose boxes are named todo-1, todo-2… across the whole section."""
    lines, out, i = md.splitlines(), [], 0
    counter = counter if counter is not None else [0]
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("```"):
            j = i + 1
            while not lines[j].startswith("```"):
                j += 1
            out.append(code_block("\n".join(lines[i + 1:j])))
            i = j + 1
        elif ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            heads, rows = S.table("\n".join(lines[i:j]))
            out.append(table(caption or plain(" / ".join(heads)), heads, rows))
            i = j
        elif m := re.match(r"(\d+\.|-) +", ln):
            ordered, items = m.group(1) != "-", []
            while i < len(lines):
                m2 = re.match(r"(\d+\.|-) +", lines[i])
                if m2:
                    items.append([lines[i][m2.end():]])
                elif not lines[i].strip() or lines[i].startswith("  "):
                    items[-1].append(lines[i])
                else:
                    break
                i += 1
            lis = []
            for it in items:
                pad = min((len(x) - len(x.lstrip()) for x in it[1:] if x.strip()), default=0)
                body = blocks("\n".join([it[0]] + [x[pad:] for x in it[1:]]), counter=counter)
                if len(re.findall(r"<(?:p|ul|ol|pre|table)\b", body)) == 1 and body.startswith("<p>") and not (ordered and todo):
                    body = body[3:-4]
                if ordered and todo:
                    counter[0] += 1
                    n = f"{todo}-{counter[0]}"
                    words = plain(it[0])
                    lis.append(f'<li><input type="checkbox" id="{n}" aria-label="Done: {html.escape(words[:90], quote=True)}"><div>{body}</div></li>')
                else:
                    lis.append(f"<li>{body}</li>")
            tag = "ol" if ordered else "ul"
            out.append(f'<{tag}{" class=" + chr(34) + "todo" + chr(34) if ordered and todo else ""}>{"".join(lis)}</{tag}>')
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not re.match(r"(\d+\.|-) +|```|\|", lines[j]):
                j += 1
            text = " ".join(x.strip() for x in lines[i:j])
            if m := DEPLOY_MD.search(text):
                out.append(f'<p><a class="btn on" href="{html.escape(m.group(1))}">Deploy to Cloudflare</a></p>')
            else:
                out.append(f"<p>{inline(text)}</p>")
            i = j
    return "".join(out)


def steps_of(md: str) -> list[str]:
    """The top-level numbered steps of a section, as plain text, sub-bullets included."""
    out: list[str] = []
    for ln in md.splitlines():
        if m := re.match(r"\d+\. +(.*)", ln):
            out.append(m.group(1))
        elif out and ln.startswith("  ") and ln.strip():
            out[-1] += " " + re.sub(r"^- ", "", ln.strip())
        elif ln.strip():
            if out and not ln.startswith(" "):
                out.append("\x00")
    return [plain(s) for s in out if s != "\x00"]


# --- Shared page parts --------------------------------------------------------------------------

CSS = (HERE / "style.css").read_text() + (HERE / "driveiq.css").read_text()
FONT = "fonts/schibsted-grotesk-latin-wght-normal.woff2"
ORG_ID = SITE + "#ry-ops"
APP_ID = SITE + "#app"
ORG = {
    "@type": "Organization", "@id": ORG_ID, "name": BRAND, "url": BRAND_URL,
    "logo": {"@type": "ImageObject", "url": SITE + "ry-ops.png", "width": 512, "height": 512},
    "sameAs": ["https://github.com/ry-ops"],
}  # fmt: skip
WEBSITE = {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": NAME, "inLanguage": "en", "publisher": {"@id": ORG_ID}}
THEME_JS = (
    'try{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t;'
    'if(localStorage.getItem("motion")==="off")document.documentElement.classList.add("still")}catch(e){}'
    'document.documentElement.classList.add("js")'
)


def csp() -> str:
    digest = base64.b64encode(hashlib.sha256(THEME_JS.encode()).digest()).decode()
    return (
        f"default-src 'self'; script-src 'self' 'sha256-{digest}'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self'; connect-src https://api.github.com; object-src 'none'; "
        "frame-src 'none'; base-uri 'self'; form-action 'none'"
    )


def ld_script(graph: list[dict]) -> str:
    blob = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return '<script type="application/ld+json">' + blob.replace("</", "<\\/") + "</script>"


OG_ALT = (f"DriveIQ by ry-ops: the view down a road from behind a dashboard that reads {DEMO['miles']:,} miles, with warning lamps lit and a "
          "sign ahead for the next oil change.")


def head(*, title: str, desc: str, url: str, depth: int, graph: list[dict], robots: str = "", scripts: tuple[str, ...] = (), body: str = "") -> str:
    up = "../" * depth
    css = CSS.replace("url(fonts/", f"url({up}fonts/")
    robots = robots or "index, follow, max-image-preview:large, max-snippet:-1"
    more = "".join(f'\n<script src="{up}{s}" defer></script>' for s in scripts)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp()}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{robots}">
<meta name="author" content="{BRAND}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f2f0e9">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#181715">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME} by {BRAND}">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}og.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(OG_ALT)}">
<meta property="og:logo" content="{SITE}ry-ops.png">
<meta property="article:author" content="{BRAND_URL}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{SITE}og.png">
<meta name="twitter:image:alt" content="{html.escape(OG_ALT)}">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}ry-ops.png">
<link rel="manifest" href="{up}site.webmanifest">
<link rel="author" href="{BRAND_URL}">
<link rel="alternate" type="application/atom+xml" title="DriveIQ releases" href="{up}feed.xml">
<link rel="alternate" type="text/plain" title="llms.txt" href="{up}llms.txt">
<link rel="alternate" type="application/json" title="DriveIQ, as JSON" href="{up}driveiq.json">
<link rel="preload" href="{up}{FONT}" as="font" type="font/woff2" crossorigin>
<script>{THEME_JS}</script>
{ld_script(graph)}
<style>{css}</style>
<script src="{up}site.js" defer></script>{more}
</head>
<body{f' class="{body}"' if body else ""}>"""


NAV = [("#aiana", "Aiana", True), ("#lock", "Privacy", True), ("planner/", "Planner", False), ("setup/", "Setup", False), ("#faq", "FAQ", False)]


def header(up: str = "", here: str = "") -> str:
    out = []
    for href, label, opt in NAV:
        cur = ' aria-current="page"' if href == here else ""
        out.append(f'<li{" class=opt" if opt else ""}><a href="{up}{href}"{cur}>{label}</a></li>')
    odo = "" if up or here else (f'<a class="odo" href="#dash" data-s="overdue" title="The demo car\'s odometer"><i aria-hidden="true"></i><span>{DEMO["miles"]:,} mi</span></a>')
    return f"""
<a class="skip" href="#main">Skip to content</a>
{art.DEFS}
<header class="top">
<div class="wrap">
<a class="by" href="{BRAND_URL}" title="ry-ops.dev">{art.ryops("mark", "ry-ops")}</a>
<span class="sep" aria-hidden="true">/</span>
<a class="brand" href="{up or './'}" aria-label="{NAME}">{art.logo()}<span>{NAME}</span></a>
<nav aria-label="Main"><ul>
{chr(10).join(out)}
</ul></nav>
{odo}<a class="star" href="{REPO}" title="Star {NAME} on GitHub">{STAR}<span class="w">Star</span><span class="n" data-stars="{SLUG}"></span></a>
<button class="toggle" type="button" aria-label="Dark theme" aria-pressed="false">{art.SUN}{art.MOON}</button>
</div>
</header>"""


def share(url: str, text: str) -> str:
    u, t = quote(url, safe=""), quote(text, safe="")
    links = [
        ("X", f"https://x.com/intent/tweet?text={t}&url={u}"),
        ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"),
        ("Bluesky", f"https://bsky.app/intent/compose?text={t}%20{u}"),
        ("Hacker News", f"https://news.ycombinator.com/submitlink?u={u}&t={t}"),
        ("Reddit", f"https://www.reddit.com/submit?url={u}&title={t}"),
    ]
    a = "".join(
        f'<a href="{html.escape(h)}" target="_blank" rel="noopener noreferrer">{n}<span class="sr"> (opens in a new tab)</span></a>'
        for n, h in links)
    return (
        f'<aside class="share" aria-label="Share this page"><span class="lbl">Share</span>{a}'
        f'<button class="copylink" type="button" data-url="{url}">Copy link</button>'
        f'<button class="native" type="button" data-url="{url}">Share…</button>'
        f'<a class="star" href="{REPO}">{STAR}Star on GitHub<span class="n" data-stars="{SLUG}"></span></a></aside>'
    )


def footer(up: str = "", url: str = SITE, title: str = TITLE) -> str:
    project = [
        ("Source on GitHub", REPO),
        ("Set it up", up + "setup/"),
        ("Service planner", up + "planner/"),
        ("README", BLOB + "README.md"),
        ("Report a bug", REPO + "/issues"),
        ("Report a security problem", REPO + "/security/advisories/new"),
    ]
    machine = [(n, up + n) for n in ("llms.txt", "llms-full.txt", "driveiq.json")] + [("Releases feed", up + "feed.xml"), ("sitemap.xml", up + "sitemap.xml")]
    more = [("ry-ops.dev", BRAND_URL), ("ry-ops on GitHub", "https://github.com/ry-ops")]

    def col(t: str, links: list[tuple[str, str]]) -> str:
        return f'<div><h2>{t}</h2><ul>{"".join(f"<li><a href={chr(34)}{h}{chr(34)}>{n}</a></li>" for n, h in links)}</ul></div>'

    return f"""<footer class="foot">
<div class="wrap">
{share(url, title)}
<div class="cols">
<div class="me">
<a class="by big" href="{BRAND_URL}">{art.ryops("mark")}<span>ry-ops</span></a>
<p>Hi, I'm Ryan, and ry-ops is the name I make things under. I build small tools for the things I use every day and share them openly, so anyone can see how they work. DriveIQ keeps track of what a car has had done and what it needs next, and answers questions out of its own owner's manual. You'll find more of my work at <a href="{BRAND_URL}">ry-ops.dev</a>.</p>
<p>This page rebuilds itself every time I make a change to DriveIQ, so it always matches the latest version.</p>
</div>
{col("DriveIQ", project)}
{col("ry-ops", more)}
{col("For machines", machine)}
</div>
<p class="legal">DriveIQ by <a href="{BRAND_URL}">ry-ops</a>, <a href="{BLOB}LICENSE">MIT licensed</a>. The {html.escape(CAR)}, its records, its manual and its shop are made up. Cloudflare, Claude and Anthropic are trademarks of their owners; NHTSA is the US National Highway Traffic Safety Administration. DriveIQ isn't made, endorsed or affiliated with any of them, or with any car maker, and this site uses none of their logos. Follow your owner's manual: the intervals here are general starting points. Fonts: Schibsted Grotesk, Source Serif 4 and JetBrains Mono (SIL Open Font License).</p>
</div>
</footer>
</body>
</html>
"""


# --- The dashboard -----------------------------------------------------------------------------------

WORD = {"overdue": "Overdue", "due_soon": "Due soon"}


def us_date(iso: str) -> str:
    y, m, d = map(int, iso.split("-"))
    return f"{m}/{d}/{y}"


def label(u: dict) -> str:
    if u["status"] in WORD:
        return WORD[u["status"]]
    return f"{u['milesRemaining']:,} mi left" if u["milesRemaining"] is not None else "On schedule"


def detail(u: dict) -> str:
    return f"Due at {u['dueMileage']:,} mi · last {us_date(u['lastPerformedDate'])}" if u["lastPerformedDate"] else "No record on file"


GEO = {"h": art.HORIZON, "depth": art.DEPTH, "cx": art.CX, "perZ": art.MILES_PER_Z, "signX": art.SIGN_X, "signW": art.SIGN_W,
       "dash": art.DASH, "gap": art.GAP, "lane": art.LANE, "soon": F["due_soon"]}
LAST_MILE = 62000


def dashboard() -> str:
    up, miles = E["upcoming"], DEMO["miles"]
    due = [u for u in up if u["status"] != "ok"]
    first = min((u for u in up if u["milesRemaining"] and u["milesRemaining"] > 0 and u["status"] != "overdue"), key=lambda u: u["milesRemaining"])
    drums = "".join(
        f'<span class="drum"><span style="transform:translateY({-int(c) * 100 / 11:.3f}%)">{"".join(f"<b>{n % 10}</b>" for n in range(11))}</span></span>'
        for c in f"{miles:06d}")
    by_type = {u["type"]: u for u in up}
    lamps = "".join(
        f'<li><button type="button" data-type="{s["type"]}" data-name="{html.escape(s["name"])}" data-s="{by_type[s["type"]]["status"]}" aria-pressed="false" '
        f'title="{html.escape(s["name"])}" aria-label="{html.escape(s["name"])}: {WORD.get(by_type[s["type"]]["status"], "On schedule")}">{art.lamp(s["type"])}</button></li>'
        for s in E["demo_schedule"])
    v = DEMO["vehicle"]
    from datetime import date
    today = date.fromisoformat(DEMO["today"])
    cards = "".join(
        f'<li data-s="{u["status"]}">{art.lamp(u["type"])}<h3>{html.escape(u["name"])}</h3><span class="chipst">{label(u)}</span><p>{detail(u)}</p></li>'
        for u in up[:6])
    return f"""<div class="dash" id="dash" role="group" aria-label="A dashboard you can drive" data-geo="{html.escape(json.dumps(GEO))}">
{art.windshield()}
<div class="panelx">
<div class="cluster">
{art.dial("next", "to the next service", f"{first['milesRemaining']:,}", first["milesRemaining"] / 5000, ["0", "", "2.5k", "", "5k"], "mi")}
<div class="mid"><p class="who">{html.escape(CAR)} · {html.escape(v["trim"])}</p>
<div class="drums" aria-hidden="true">{drums}</div><p class="sr">Odometer: {miles:,} miles</p>
<p class="when">{today.strftime("%B")} {today.day}, {today.year}</p></div>
{art.dial("need", "need attention", str(len(due)), len(due) / len(up), ["0", "", "", "", str(len(up))])}
</div>
<ul class="lamps" aria-label="One lamp for each service">{lamps}</ul>
<p class="readout">Red is overdue, amber is due soon. Press a lamp to see which service it is.</p>
<div class="pedals">
<button class="pedal" type="button">{art.PLAY}Hold to drive</button>
<label class="slide">Or slide the odometer<input id="miles" type="range" min="{miles}" max="{LAST_MILE}" step="10" value="{miles}"></label>
<div class="jumps"><button type="button" data-by="1000">+1,000 mi</button><button type="button" data-reset>Start over</button></div>
</div>
<p class="live" aria-live="polite"></p>
</div></div>
<div class="motionrow"><p>A made-up car, on DriveIQ's own forecast code. In this demo, 1,000 miles takes a month.</p><button class="motion" type="button" aria-pressed="false">Pause motion</button></div>
<div class="nexthead"><h2>What's next</h2><p id="need">{len(due)} need attention</p></div>
<ol class="nextup">{cards}</ol>"""


def facts() -> list[tuple[str, int, str, str]]:
    """(value, decimals, unit, label) for the hero's row."""
    mins = S.one(r"Plan on about (\d+) minutes", S.setup_md(), "how long setup takes").group(1)
    return [
        (str(len(E["schedule"])), 0, "", "services on the starting schedule"),
        (mins, 0, " min", "to set it up, most of it waiting"),
        ("1", 0, "", "login, and it's yours"),
        ("0", 0, "", "servers of mine your data goes through"),
    ]


# --- Landing bands -----------------------------------------------------------------------------

def band(aid: str, q: str, n: int, run: str, body: str, *, alt: bool = False) -> str:
    return (
        f'<section class="band{" alt" if alt else ""}" id="{aid}" aria-labelledby="{aid}-h">'
        f'<div class="wrap"><span class="run"><b>{n:03d}</b> / {html.escape(run)}</span>'
        f'<h2 id="{aid}-h">{html.escape(q)}</h2>{body}</div></section>'
    )


def scene(fn, desc: str, *, steps: str = "") -> str:
    data = f' data-steps="{steps}" data-dur="{art.STEPS[steps][0]:g}" id="fig-{steps}"' if steps else ""
    return (f'<figure class="routeart scene" data-scene{data}>{fn()}{fn(narrow=True)}'
            f'<figcaption class="sr">{html.escape(desc)}</figcaption></figure>')


def tutorial(name: str, fn, desc: str) -> str:
    """A scene beside its steps. Each step seeks the picture to the end of that step (site.js)."""
    steps = art.STEPS[name][1]
    lis = "".join(
        f'<li><button type="button" data-t="{t:g}" data-end="{steps[i + 1][0] if i + 1 < len(steps) else 1:g}">{html.escape(text)}</button></li>'
        for i, (t, text) in enumerate(steps))
    return (
        '<div class="tut">' + scene(fn, desc, steps=name)
        + f'<div><ol class="tsteps" data-for="fig-{name}" aria-label="Steps">{lis}</ol>'
        + f'<p class="stepbar"><button type="button" class="playall" data-for="fig-{name}">{art.PLAY} Play all</button>'
        + '<span class="live" aria-live="polite"></span></p></div></div>'
    )


def hero() -> str:
    stats = "".join(
        f'<li><b><span data-count="{v}" data-dp="{dp}">{v}</span>{u}</b><span>{html.escape(lab)}</span></li>'
        for v, dp, u, lab in facts())
    return f"""<section class="hero" id="top" aria-labelledby="top-h">
<div class="wrap">
<span class="run"><b>000</b> / DriveIQ {S.version()} · your car's records, on your own Cloudflare account</span>
<h1 id="top-h">Know what your car needs next<em>.</em></h1>
<p class="lede">{inline(S.tagline())}</p>
<ul class="cta">
<li><a class="btn on" href="#dash">{art.PLAY}Drive the demo</a></li>
<li><a class="btn" href="setup/">Set it up</a></li>
<li><a class="btn" href="{REPO}">{STAR}Star on GitHub<span class="n" data-stars="{SLUG}"></span></a></li>
<li><a class="btn ghost" href="planner/">Try it on your own car</a></li>
</ul>
{dashboard()}
<ul class="facts">{stats}</ul>
<p class="lab">{art.ryops("mark")}<span>Made by <a href="{BRAND_URL}">ry-ops</a>. Free and open source.</span></p>
</div>
</section>"""


CARD_ICONS = {"What's Next": "next", "Service history": "history", "Aiana": "aiana", "Your schedule, your specs": "schedule", "Recalls": "recalls"}


def cap(md: str) -> str:
    return md[:1].upper() + md[1:]


def what_band() -> str:
    aid, q = QUESTIONS["What it does"]
    feats = S.features()
    S.need(all(t in CARD_ICONS for t, _ in feats), f"an icon for each feature: {[t for t, _ in feats]}")
    lis = "".join(f'<li style="--i:{k}"><span class="n">{k + 1:02d}</span>{art.icon(CARD_ICONS[t])}<h3>{html.escape(t)}</h3><p>{inline(cap(x))}</p></li>'
                  for k, (t, x) in enumerate(feats))
    answer = ("DriveIQ is a private web app I built for keeping a car's records: what was done, when, at what mileage and by whom. It works out what's due "
              "next, and its assistant, Aiana, answers questions from the owner's manual you upload.")
    return band(aid, q, 1, "What it is", f'<p class="answer lede">{html.escape(answer)}</p><ul class="cards scene" data-scene="quiet">{lis}</ul>', alt=True)


SHOTS = [
    ("home.png", "Home: the car, its odometer, and what's next, from reminders you set and services coming due.",
     "DriveIQ's home screen for the demo car: odometer 38,450, six services logged, and a What's Next list with an appointment, a reminder and forecast services"),
    ("aiana.png", "Aiana: an answer from the demo owner's manual, with the pages it looked at underneath.",
     "Aiana answering how much oil the engine takes, citing Owner's Manual p.3, with thumbnails of the manual's pages"),
]


def png_size(rel: str) -> tuple[int, int]:
    return struct.unpack(">II", (ROOT / rel).read_bytes()[16:24])


def look_band() -> str:
    figs = ""
    for f, cap_, alt in SHOTS:
        w, h = png_size("docs/screenshots/" + f)
        figs += (f'<figure><a href="shots/{f}"><img src="shots/{f}" width="{w}" height="{h}" loading="lazy" decoding="async" alt="{html.escape(alt)}"></a>'
                 f"<figcaption>{html.escape(cap_)}</figcaption></figure>")
    return band("look", EXTRA["look"], 2, "Screenshots",
                '<p class="answer">It runs in your browser, on your phone and your computer, with four screens: Home, Maintenance, Aiana and Settings. These show the '
                f'same made-up car as the dashboard above.</p><div class="shots">{figs}</div>')


def forecast_band() -> str:
    up = E["upcoming"]
    soon = F["due_soon"]

    def used(u: dict) -> float:
        return 100 if u["status"] == "overdue" else 100 * min(1, max(0, 1 - u["milesRemaining"] / u["intervalMiles"]))

    lis = "".join(f'<li data-s="{u["status"]}"><b>{html.escape(u["name"])}</b><span class="trk"><i style="--w:{used(u):.1f}%"></i></span><span class="chipst">{label(u)}</span></li>' for u in up)
    body = (
        '<p class="answer">It takes the last time each service was done, adds the interval on your schedule, and compares that with your odometer and '
        "today's date. Whichever comes first, miles or months, decides.</p>"
        + tutorial("forecast", art.forecast_scene, art.FORECAST_DESC)
        + '<ul class="rule3">'
        f'<li><span class="chipst">On schedule</span><p>More than {soon:,} miles to go, and the date hasn\'t come. The card counts down the miles.</p></li>'
        f'<li><span class="chipst due_soon">Due soon</span><p>{soon:,} miles to go, or fewer.</p></li>'
        '<li><span class="chipst overdue">Overdue</span><p>Past the mileage or past the date. A service you\'ve never logged is counted from mile 0.</p></li></ul>'
        + f'<div class="ahead"><h3>Every service on the demo car, at <span data-carmiles>{DEMO["miles"]:,}</span> miles</h3>'
        '<p>Each bar fills as its interval is used up. It\'s the same car as the dashboard, so <a href="#dash">drive it</a> and come back.</p>'
        f'<ul class="posts" data-order="{",".join(u["type"] for u in up)}">{lis}</ul></div>'
        + f'<p class="aside">Both run the app\'s own code, <a href="{BLOB}web/src/lib/maintenanceSchedule.ts"><code>maintenanceSchedule.ts</code></a>, in your browser.</p>'
        + '<ul class="cta"><li><a class="btn on" href="planner/">Try it on your own car</a></li></ul>'
    )
    return band("forecast", EXTRA["forecast"], 3, "The forecast", body, alt=True)


def aiana_band() -> str:
    aid, q = QUESTIONS["Under the hood"]
    qs = ["When was my last oil change?", "How much oil does the engine take?", "Remind me to replace the wiper blades before winter."]
    body = (
        '<p class="answer">Aiana finds the pages of your manual that match, adds your car\'s own records, and has Claude write the answer from those. '
        "It tells you which page it used and shows it to you.</p>"
        + tutorial("ask", art.ask_scene, art.ASK_DESC)
        + '<div class="cols2"><div><h3>Things to ask</h3><ul class="plainlist">' + "".join(f"<li>“{html.escape(x)}”</li>" for x in qs)
        + "</ul></div><div><h3>What it won't do</h3><ul class=\"plainlist\">"
        "<li>Guess. If your documents don't answer the question, it's told to say so plainly.</li>"
        "<li>Mark things done. It can add or change a reminder when you ask, and that's all it can change.</li>"
        f"<li>Remember forever. The conversation clears after {F['idle_hours']} hours without a message.</li></ul></div></div>"
        + f'<p class="aside">Exact numbers you\'ve confirmed yourself, like oil capacity or a part number, win over anything it finds in a document.</p>'
    )
    return band(aid, q, 4, "Aiana, the assistant", body)


def manual_band() -> str:
    body = (
        '<p class="answer">Upload the PDF once, in Settings. Your browser reads it and sends up the words and a picture of each page, so Aiana can search '
        "it and show you the page. The PDF itself never leaves your browser.</p>"
        + tutorial("upload", art.upload_scene, art.UPLOAD_DESC)
        + '<p class="note">Use a PDF with real text in it, like the one from the car maker\'s site. A scan or a photo saved as a PDF has no words for Aiana to '
        "find. Keep the tab open until it says Indexed.</p>"
    )
    return band("manual", EXTRA["manual"], 5, "Your documents", body, alt=True)


LOCK_SAY = {
    "access_not_configured": "Locked for everyone, you included, until setup is finished.",
    "not_signed_in": "Nobody signed in, so nothing is shown.",
    "invalid_token": "The token didn't come from your Access. Refused.",
    "ok": "It's you. Come in.",
}


def lock_band() -> str:
    lk = E["lock"]
    S.need(set(LOCK_SAY) == {v.get("code", "ok") for v in lk.values()}, "an explanation for each of the login check's answers")

    def radios(name: str, legend: str, opts: list[tuple[str, str]], on: str) -> str:
        return (f"<fieldset><legend>{legend}</legend><div class=\"opts\">" + "".join(
            f'<label><input type="radio" name="{name}" value="{v}"{" checked" if v == on else ""}><span>{html.escape(t)}</span></label>' for v, t in opts) + "</div></fieldset>")

    none = lk["none"]
    body = (
        '<p class="answer">Only you. DriveIQ sits behind Cloudflare Access, which asks for your sign-in, and then checks that sign-in again itself on every '
        "request. Until both are set up, it shows nothing to anyone.</p>"
        + tutorial("lock", art.lock_scene, art.LOCK_DESC)
        + f'<div class="trylock" data-say="{html.escape(json.dumps(LOCK_SAY))}"><div><h3 style="margin:0 0 16px">Try to get in</h3>'
        + radios("setup", "Is the login set up?", [("done", "Yes, both Access values are in"), ("not", "No, it was only just deployed")], "done")
        + radios("token", "What does the request carry?", [("none", "Nothing"), ("fake", "A token someone made up"), ("good", "A token from your own Access")], "none")
        + '</div><div class="reply" aria-live="polite">'
        f'<p class="code"><i aria-hidden="true"></i><span>{none["status"]}</span></p><p class="say">{html.escape(LOCK_SAY["not_signed_in"])}</p>'
        f'<pre>{html.escape(json.dumps({"detail": none["detail"], "code": none["code"]}, indent=2))}</pre></div></div>'
        + f'<p class="aside">The answers come from DriveIQ\'s own login check, <a href="{BLOB}src/worker/core/access.ts"><code>access.ts</code></a>, running in your browser. '
        "Checking a real signature needs your Access keys, so here a token is good or bad by which button you press.</p>"
    )
    return band("lock", EXTRA["lock"], 6, "Privacy", body)


def built_band() -> str:
    aid, q = QUESTIONS["How it's built"]
    heads, rows = S.table(S.section("How it's built"))
    body = (
        '<p class="answer">In your own Cloudflare account. I don\'t run a server for it, so nothing comes to me. Two things reach outside: Claude, when you ask '
        "Aiana something, and NHTSA, when you check for recalls.</p>"
        + scene(art.built_scene, art.BUILT_DESC)
        + '<ul class="stays"><li><h3>Stays in your browser</h3><p>The PDF you pick. Only its words and page pictures go up.</p></li>'
        "<li><h3>Stays in your Cloudflare account</h3><p>Your car, service history, reminders, schedule, documents and chat.</p></li>"
        "<li><h3>Goes outside it</h3><p>With each question, the question, the matching excerpts and your car's records go to Claude. A recall check sends NHTSA the make, "
        "model and year.</p></li></ul>"
        + table("What DriveIQ uses for each piece", heads, rows)
    )
    return band(aid, q, 7, "How it's built", body, alt=True)


def recalls_band() -> str:
    body = (
        '<p class="answer">Yes. One tap asks NHTSA, the US road safety agency, for every recall on your make, model and year, and keeps the list.</p>'
        + scene(art.recall_scene, art.RECALL_DESC)
        + '<p class="note">NHTSA lists every recall for the model year, not whether yours was already fixed. So each one starts as Open and you mark it Remedied. '
        'For the final word on your own car, check its VIN at <a href="https://www.nhtsa.gov/recalls">nhtsa.gov/recalls</a>.</p>'
    )
    return band("recalls", EXTRA["recalls"], 8, "Recalls", body)


def setup_band() -> str:
    aid, q = QUESTIONS["Set it up"]
    lis = "".join(f'<li><a href="setup/#{SETUP_ANCHORS[k]}">{html.escape(n)}</a></li>' for k, n in zip([k for k in SETUP_ANCHORS if k[0].isdigit()], art.route_stops()))
    body = (
        '<p class="answer">Four stops and about 20 minutes, most of it waiting. You need a Cloudflare account, an Anthropic API key and a GitHub account. A button '
        "does the deploying.</p>"
        + scene(art.route_scene, art.ROUTE_DESC)
        + f'<ol class="plainlist">{lis}</ol>'
        '<ul class="cta"><li><a class="btn on" href="setup/">Open the setup guide</a></li></ul>'
        '<p class="aside">The guide keeps your ticks, so you can stop and come back. Read it before you press the deploy button: DriveIQ stays locked until the login is on.</p>'
    )
    return band(aid, q, 9, "Set it up", body, alt=True)


def free_band() -> str:
    aid, q = QUESTIONS["License"]
    heads, rows = S.table(S.setup_section("Before you start"))
    body = (
        f'<p class="answer">DriveIQ is. It\'s open source under the <a href="{BLOB}LICENSE">MIT license</a>, and I don\'t charge for anything. It runs on your own Cloudflare and '
        "Anthropic accounts, and they may charge you for what you use.</p>"
        + table("The accounts you need", heads, rows)
        + "".join(f"<p>{inline(p)}</p>" for p in re.findall(r"(?m)^Both bill by usage.*$", S.setup_section("Before you start")))
    )
    return band(aid, q, 10, "Cost", body)


def upgrade_band() -> str:
    aid, q = QUESTIONS["Upgrading from v1"]
    secs = {k: v for k, v in S.changelog()}
    removed = S.split_sections(secs["2.0.0"], 3)[1]["Removed"]
    body = (
        '<p class="answer">Everything. Version 2 is a new app on a new platform, so there\'s nothing to upgrade in place: you deploy it fresh and add your car again.</p>'
        + f"<p>{inline(' '.join(S.section('Upgrading from v1').split()))}</p>"
        + f'<h3 class="sub small">What version 2 left behind</h3><ul class="plainlist">{"".join(f"<li>{inline(b)}</li>" for b in S.bullets(removed))}</ul>'
    )
    return band(aid, q, 11, "From version 1", body, alt=True)


def develop_band() -> str:
    aid, q = QUESTIONS["Development"]
    code = re.search(r"```sh\n(.*?)```", S.section("Development"), re.S).group(1)
    body = (
        '<p class="answer">Yes. The deploy button makes a copy in your own GitHub account, and every push to it redeploys your DriveIQ. It\'s one codebase: a React app '
        "and a Cloudflare Worker, both in TypeScript.</p>"
        + code_block(code)
        + f'<p class="aside">Running it on your own machine: <a href="setup/#manual-install">Manual install</a>. Found a problem? <a href="{REPO}/issues">Open an issue</a>.</p>'
    )
    return band(aid, q, 12, "For developers", body)


def changes_band() -> str:
    items = []
    for ver, md in S.changelog():
        when = S.release_date(ver)
        intro, subs = S.split_sections(md, 3)
        inner = (f"<p>{inline(' '.join(intro.split()))}</p>" if intro.strip() else "") + "".join(
            f'<h4>{html.escape(k)}</h4><ul>{"".join(f"<li>{inline(b)}</li>" for b in S.bullets(v))}</ul>' for k, v in subs.items())
        items.append(f'<li id="v{ver.replace(".", "-")}"><time datetime="{when}">{when}</time><h3>{ver}</h3><div class="rb">{inner}</div></li>')
    body = (f'<p class="answer">Version {S.version()} is the newest. Follow along with the <a href="feed.xml">releases feed</a>.</p>'
            f'<ol class="releases">{"".join(items)}</ol>')
    return band("changes", EXTRA["changes"], 13, "Changelog", body, alt=True)


def faq_band() -> str:
    items = "".join(f'<div class="qa" id="faq-{k + 1}"><h3 class="q">{inline(q)}</h3><div class="a">{inline(a)}</div></div>' for k, (q, a) in enumerate(FAQ))
    return band("faq", EXTRA["faq"], 14, "FAQ",
                f'<p class="answer">Short answers, straight from DriveIQ\'s own guides.</p><div class="faq">{items}</div>')


TRIP = [("top", "Start"), ("what", "What it is"), ("look", "Screenshots"), ("forecast", "The forecast"), ("aiana", "Aiana"), ("manual", "Your manual"),
        ("lock", "Privacy"), ("built", "Your data"), ("recalls", "Recalls"), ("setup", "Setup"), ("free", "Cost"), ("upgrade", "From v1"),
        ("develop", "Developers"), ("changes", "What's new"), ("faq", "FAQ")]


def trip() -> str:
    lis = "".join(f'<li><a href="#{a}"><span>{html.escape(t)}</span></a></li>' for a, t in TRIP)
    return (f'<div class="trip"><div class="bar"></div>{art.logo().replace("logo", "tcar", 1)}<nav aria-label="Down the page"><ol>{lis}</ol></nav></div>')


# --- JSON-LD -----------------------------------------------------------------------------------

def crumbs(*more: tuple[str, str]) -> dict:
    items = [("ry-ops", BRAND_URL), (NAME, SITE), *more]
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def webpage(url: str, title: str, desc: str, crumb: dict, **extra) -> dict:
    return {
        "@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc, "isPartOf": {"@id": SITE + "#website"},
        "about": {"@id": APP_ID}, "inLanguage": "en",
        "primaryImageOfPage": {"@type": "ImageObject", "url": SITE + "og.png", "width": 1200, "height": 630}, "breadcrumb": crumb,
        "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".hero .lede", ".answer", ".faq .a"]},
        "dateModified": S.last_commit_date(), "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}, **extra,
    }


APP = {
    "@type": "SoftwareApplication", "@id": APP_ID, "name": NAME, "description": DESC, "applicationCategory": "LifestyleApplication",
    "applicationSubCategory": "Car maintenance tracker", "operatingSystem": "Any, in a web browser", "softwareVersion": S.version(),
    "softwareRequirements": "A Cloudflare account and an Anthropic API key", "downloadUrl": REPO, "installUrl": SETUP,
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "isAccessibleForFree": True, "license": BLOB + "LICENSE",
    "featureList": [t for t, _ in S.features()], "image": SITE + "og.png", "screenshot": [SITE + "shots/" + f for f, _, _ in SHOTS],
    "url": SITE, "sameAs": [REPO], "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
}


def tut_howto(name: str, title: str, anchor: str) -> dict:
    return {"@type": "HowTo", "@id": f"{SITE}#howto-{name}", "name": title,
            "step": [{"@type": "HowToStep", "position": i + 1, "text": t, "url": f"{SITE}#{anchor}"} for i, (_, t) in enumerate(art.STEPS[name][1])]}


def graph() -> list[dict]:
    return [
        WEBSITE, ORG,
        webpage(SITE, TITLE, DESC, crumbs(), mentions=[
            {"@type": "Organization", "name": "Cloudflare", "url": "https://www.cloudflare.com/"},
            {"@type": "Organization", "name": "Anthropic", "url": "https://www.anthropic.com/"},
            {"@type": "GovernmentOrganization", "name": "National Highway Traffic Safety Administration", "url": "https://www.nhtsa.gov/"},
            {"@type": "Thing", "name": "Car maintenance"}, {"@type": "Thing", "name": "Owner's manual"}]),
        APP,
        {"@type": "SoftwareSourceCode", "@id": SITE + "#source", "name": NAME, "codeRepository": REPO, "programmingLanguage": ["TypeScript"],
         "runtimePlatform": "Cloudflare Workers", "license": BLOB + "LICENSE", "targetProduct": {"@id": APP_ID}, "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}},
        {"@type": "FAQPage", "@id": SITE + "#faq", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}, "url": f"{SITE}#faq-{k + 1}"} for k, (q, a) in enumerate(FAQ)]},
        tut_howto("upload", "Add an owner's manual to DriveIQ", "manual"),
    ]


# --- Pages -------------------------------------------------------------------------------------

def landing() -> str:
    return (
        head(title=TITLE, desc=DESC, url=SITE, depth=0, graph=graph(), scripts=("engine.js", "drive.js", "lock.js"))
        + header() + trip() + '<main id="main">'
        + hero() + what_band() + look_band() + forecast_band() + aiana_band() + manual_band() + lock_band() + built_band() + recalls_band()
        + setup_band() + free_band() + upgrade_band() + develop_band() + changes_band() + faq_band()
        + "</main>" + footer()
    )


def shield(n: str) -> str:
    return (f'<span class="sh" aria-hidden="true"><svg viewBox="-26 -26 52 54" aria-hidden="true" focusable="false"><path class="shieldon" d="M-19 -20C-12 -15 -6 -16 0 -21C6 -16 12 -15 19 -20C24 -8 24 12 0 24C-24 12 -24 -8 -19 -20z"/>'
            f'<text class="shieldn" x="0" y="7" text-anchor="middle">{n}</text></svg></span>')


HELPER = """<div class="helper"><h4>Work out ACCESS_TEAM_DOMAIN</h4><p>Paste the <strong>JWKS</strong> address from the Worker's <strong>Access</strong> tab. This runs DriveIQ's own code in your browser, and nothing you paste is sent or saved.</p>
<label for="jwks">JWKS address</label><input id="jwks" type="text" inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://your-team.cloudflareaccess.com/cdn-cgi/access/certs">
<p class="out" aria-live="polite"><span></span><code hidden></code><button class="mini" type="button" hidden>Copy</button></p></div>"""


def setup_page() -> str:
    secs = S.setup_sections()
    unknown = [k for k in secs if k not in SETUP_ANCHORS]
    S.need(not unknown, f"docs/SETUP.md has sections the setup page doesn't show: {unknown} (add them to SETUP_ANCHORS in site/build.py)")
    stops, how = [], []
    for k in [k for k in secs if k[0].isdigit()]:
        n, name = k.split(". ", 1)
        aid, count = SETUP_ANCHORS[k], [0]
        intro, subs = S.split_sections(secs[k], 3)
        inner = blocks(intro, todo=aid, counter=count)
        steps = steps_of(intro)
        for sk, sv in subs.items():
            part = blocks(sv, todo=aid, counter=count)
            if sk.startswith("3b"):
                S.need("</table>" in part, "the Access values table in step 3b")
                part = part.replace("</table>", "</table>" + HELPER, 1)
            inner += f"<h3>{inline(sk)}</h3>{part}"
            steps += steps_of(sv)
            if not steps_of(sv):
                steps += [plain(p) for p in re.findall(r"(?m)^Add both on your Worker.*$", sv)]
        stops.append(f'<li class="stop" id="{aid}">{shield(n)}<div><h2>{inline(name)}</h2><p class="prog" aria-live="polite"></p>{inner}</div></li>')
        how.append({"@type": "HowToSection", "name": plain(name), "position": int(n),
                    "itemListElement": [{"@type": "HowToStep", "position": i + 1, "text": t, "url": f"{SETUP}#{aid}"} for i, t in enumerate(steps)]})
    heads, rows = S.table(secs["Troubleshooting"])
    intro = [ln for ln in S.split_sections(S.setup_md())[0].splitlines() if ln.strip() and not ln.startswith("#")]
    man_intro, man_subs = S.split_sections(secs["Manual install (command line)"], 3)
    g = [WEBSITE, ORG, webpage(SETUP, SETUP_TITLE, SETUP_DESC, crumbs(("Setup", SETUP))), APP,
         {"@type": "HowTo", "@id": SETUP + "#howto", "name": "Set up DriveIQ on your own Cloudflare account", "description": plain(intro[0]),
          "totalTime": f"PT{facts()[1][0]}M", "supply": [{"@type": "HowToSupply", "name": x} for x in ("A Cloudflare account", "An Anthropic API key", "A GitHub or GitLab account")],
          "step": how}]
    body = f"""<main id="main"><section class="hero" aria-labelledby="top-h"><div class="wrap"><span class="run"><b>000</b> / Setup · DriveIQ {S.version()}</span>
<h1 id="top-h">Set it up in four stops<em>.</em></h1>
<p class="lede">{inline(intro[0])}</p>
{scene(art.route_scene, art.ROUTE_DESC)}
<p class="aside">{inline(intro[1])}</p></div></section>
<section class="band alt" id="before" aria-labelledby="before-h"><div class="wrap"><span class="run"><b>001</b> / Before you start</span><h2 id="before-h">What do I need first?</h2>
{blocks(secs["Before you start"], caption="The accounts you need")}</div></section>
<section class="band" id="stops" aria-labelledby="stops-h"><div class="wrap"><span class="run"><b>002</b> / The route</span><h2 id="stops-h">What are the steps?</h2>
<p class="answer">Work down the road and tick each step as you go. Your ticks stay in this browser, so you can close the page and come back. <button class="mini" type="button" data-untick>Untick everything</button></p>
<ol class="stops">{"".join(stops)}</ol></div></section>
<section class="band alt" id="trouble-shooting" aria-labelledby="trouble-h"><div class="wrap"><span class="run"><b>003</b> / Troubleshooting</span><h2 id="trouble-h">What if something goes wrong?</h2>
<p class="answer">Type a word from what you see on the screen, and the table narrows to what it means and what to do.</p>
<div class="find"><label for="symptom">What do you see?</label><input id="symptom" type="search" autocomplete="off" placeholder="invalid, expired, blank…"><p class="n" aria-live="polite"></p></div>
{table("What you see, and what to do", heads, rows, tid="trouble")}</div></section>
<section class="band" id="manual-install" aria-labelledby="mi-h"><div class="wrap"><span class="run"><b>004</b> / Manual install (command line)</span><h2 id="mi-h">Can I install it by hand?</h2>
{blocks(man_intro)}{"".join(f"<h3 class={chr(34)}sub small{chr(34)}>{inline(k)}</h3>{blocks(v)}" for k, v in man_subs.items())}</div></section>
<section class="band alt" id="updating" aria-labelledby="up-h"><div class="wrap"><span class="run"><b>005</b> / Updating</span><h2 id="up-h">How do I update it?</h2>
{blocks(secs["Updating"])}<p class="aside">This page is <a href="{BLOB}docs/SETUP.md">docs/SETUP.md</a>, word for word, with the ticks and the helpers added.</p></div></section></main>"""
    body = body.replace('id="before-h">What do I need first?</h2>\n<p>', 'id="before-h">What do I need first?</h2>\n<p class="answer">', 1)
    body = body.replace("Can I install it by hand?</h2>\n<p>", 'Can I install it by hand?</h2>\n<p class="answer">', 1).replace("How do I update it?</h2>\n<p>", 'How do I update it?</h2>\n<p class="answer">', 1)
    return (head(title=SETUP_TITLE, desc=SETUP_DESC, url=SETUP, depth=1, graph=g, scripts=("engine.js", "setup.js"), body="page-setup")
            + header("../", "setup/") + body + footer("../", SETUP, SETUP_TITLE))


def planner_page() -> str:
    rows = "".join(
        f'<li data-type="{s["type"]}" data-name="{html.escape(s["name"])}">{art.lamp(s["type"])}<b>{html.escape(s["name"])}</b>'
        f'<label class="m">Last done at (mi)<input name="last" inputmode="numeric" autocomplete="off"></label>'
        f'<label class="d">Last done on<input name="when" type="date"></label>'
        f'<details><summary>Every {s["interval_miles"]:,} miles or {s["interval_months"]} months. Change it</summary><div>'
        f'<label>Every (miles)<input name="every" inputmode="numeric" autocomplete="off" value="{s["interval_miles"]}"></label>'
        f'<label>Or every (months)<input name="months" inputmode="numeric" autocomplete="off" value="{s["interval_months"]}"></label></div></details></li>'
        for s in E["schedule"])
    tbl = [[s["name"], f'{s["interval_miles"]:,}', str(s["interval_months"])] for s in E["schedule"]]
    lead = "Type your odometer and the last time each service was done, and see what's overdue, what's due soon and what can wait. It all happens in this tab: nothing is sent, and nothing is saved."
    g = [WEBSITE, ORG, webpage(PLANNER, PLAN_TITLE, PLAN_DESC, crumbs(("Planner", PLANNER))), APP,
         {"@type": "WebApplication", "@id": PLANNER + "#app", "name": "DriveIQ service planner", "url": PLANNER, "description": PLAN_DESC, "applicationCategory": "UtilitiesApplication",
          "operatingSystem": "Any, in a web browser", "browserRequirements": "JavaScript", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
          "isPartOf": {"@id": SITE + "#website"}, "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}}]
    body = f"""<main id="main"><section class="hero slim" aria-labelledby="top-h"><div class="wrap"><span class="run"><b>000</b> / The planner</span>
<h1 id="top-h">When is your next service due<em>?</em></h1><p class="lede">{html.escape(lead)}</p></div></section>
<section class="band planband" aria-labelledby="plan-h"><div class="wrap"><span class="run"><b>001</b> / Your car</span><h2 id="plan-h">What does my car need?</h2>
<p class="nojs">The planner needs JavaScript. Without it, the starting intervals are in the table below: add each one to the mileage the service was last done at.</p>
<div class="plan" data-soon="{F['due_soon']}"><div class="pleft">
<div class="ptop"><label class="miles">Odometer, in miles<input id="p-miles" inputmode="numeric" autocomplete="off" placeholder="{DEMO['miles']:,}"></label>
<label>What do you call it? (optional)<input id="p-name" autocomplete="off" maxlength="40" placeholder="The wagon"></label></div>
<p>Fill in what you know and leave the rest. DriveIQ counts a service with no record from mile 0.</p>
<ul class="svc">{rows}</ul></div>
<div class="card" aria-live="polite"><div class="ch"><b>Your car</b><span></span></div><p class="sum" style="margin:12px 0 4px"></p><ul></ul>
<div class="pbtns"><button class="btn on" type="button" data-print>Print it for the glovebox</button><button class="mini" type="button" data-demo>Fill in the demo car</button><button class="mini" type="button" data-clear>Clear</button></div>
<p class="by">From ry-ops.github.io/DriveIQ/planner. General intervals: your owner's manual comes first.</p></div></div></div></section>
<section class="band alt" id="intervals" aria-labelledby="int-h"><div class="wrap"><span class="run"><b>002</b> / The intervals</span><h2 id="int-h">How often does each service need doing?</h2>
<p class="answer">These are the general intervals every new DriveIQ starts with. Every car differs, so go by your owner's manual wherever it disagrees.</p>
{table("General service intervals", ["Service", "Every (miles)", "Or every (months)"], tbl)}</div></section>
<section class="band" id="keep" aria-labelledby="keep-h"><div class="wrap"><span class="run"><b>003</b> / Keeping it</span><h2 id="keep-h">Can it remember all this for me?</h2>
<p class="answer">This page can't, but DriveIQ can. It keeps your service history, works this list out every time you update your mileage, and answers questions from your owner's manual.</p>
<ul class="cta"><li><a class="btn on" href="../setup/">Set up DriveIQ</a></li><li><a class="btn" href="../#dash">Drive the demo</a></li></ul>
<p class="aside">The planner runs the same code as DriveIQ's What's Next list: <a href="{BLOB}web/src/lib/maintenanceSchedule.ts"><code>maintenanceSchedule.ts</code></a>.</p></div></section></main>"""
    return (head(title=PLAN_TITLE, desc=PLAN_DESC, url=PLANNER, depth=1, graph=g, scripts=("engine.js", "planner.js"), body="page-planner")
            + header("../", "planner/") + body + footer("../", PLANNER, PLAN_TITLE))


def page_404() -> str:
    page = (
        head(title="Wrong turn · DriveIQ", desc="This page isn't on the DriveIQ site.", url=SITE + "404.html", depth=0,
             graph=[{"@type": "WebPage", "@id": SITE + "404.html", "url": SITE + "404.html", "name": "Page not found", "isPartOf": {"@id": SITE + "#website"},
                     "publisher": {"@id": ORG_ID}}, WEBSITE, ORG], robots="noindex")
        + header("./")
        + '<main id="main"><section class="hero slim"><div class="wrap"><span class="run"><b>404</b> / Wrong turn</span>'
          "<h1>Wrong turn<em>.</em></h1><p class=\"lede\">There's no page at this address. The road back is right here.</p>"
          f'<ul class="cta"><li><a class="btn on" href="{SITE}">Back to DriveIQ</a></li><li><a class="btn" href="{SETUP}">Setup</a></li><li><a class="btn" href="{PLANNER}">Planner</a></li></ul>'
          "</div></section></main>"
        + footer()
    )
    page = re.sub(r'(href|src)="(?!https?:|#|data:)(?:\./)?([^"]*)"', lambda m: f'{m.group(1)}="{SITE}{m.group(2)}"', page)
    return page.replace("url(fonts/", f"url({SITE}fonts/")


# --- Machine-readable files --------------------------------------------------------------------

def llms_txt() -> str:
    return "\n".join([
        f"# {NAME}", "", f"> {plain(S.tagline())}", "",
        f"Made by ry-ops ({BRAND_URL}). Version {S.version()}, MIT licensed. A self-hosted web app: one Cloudflare Worker (React and Hono, in TypeScript) with D1, R2, "
        "Vectorize and Workers AI, locked behind Cloudflare Access. Aiana, its assistant, answers from the owner's uploaded PDFs with Claude and cites the page. One owner and "
        "one vehicle per copy. Needs a Cloudflare account, an Anthropic API key and a GitHub or GitLab account. No server of mine is involved. Not affiliated with Cloudflare, "
        "Anthropic, NHTSA or any car maker.", "",
        "## Pages", "",
        f"- [{NAME}]({SITE}): what it is, a dashboard you can drive, how the forecast works, Aiana, uploading a manual, privacy, how it's built, recalls, changelog, FAQ",
        f"- [Setup guide]({SETUP}): the four steps, troubleshooting, manual install, updating",
        f"- [Service planner]({PLANNER}): works out which services are due from an odometer reading, with the general starting intervals",
        f"- [Everything in one file]({SITE}llms-full.txt)", f"- [DriveIQ as JSON]({SITE}driveiq.json)", f"- [Releases feed]({SITE}feed.xml)", "",
        "## Links", "", f"- [Source]({REPO})", f"- [README]({BLOB}README.md)", f"- [Setup guide, as Markdown]({BLOB}docs/SETUP.md)", f"- [Changelog]({BLOB}CHANGELOG.md)", f"- [ry-ops]({BRAND_URL})", "",
    ])


def llms_full() -> str:
    out = [llms_txt(), "", "## README", "", S.strip_html(S.readme()).strip(), "", "## docs/SETUP.md", "", S.setup_md().strip(), "",
           "## CHANGELOG.md", "", S.changelog_md().strip(), "", "## Starting maintenance schedule", ""]
    out += [f"- {s['name']}: every {s['interval_miles']:,} miles or {s['interval_months']} months" for s in E["schedule"]]
    out += ["", "## How it works, step by step", ""]
    for name, (_, steps) in art.STEPS.items():
        out.append(f"### {name}\n" + "\n".join(f"{i + 1}. {t}" for i, (_, t) in enumerate(steps)) + "\n")
    out += ["## FAQ", ""] + [f"Q: {plain(q)}\nA: {plain(a)}\n" for q, a in FAQ]
    return "\n".join(out)


def driveiq_json() -> str:
    _, stack = S.table(S.section("How it's built"))
    _, trouble = S.table(S.setup_section("Troubleshooting"))
    return json.dumps({
        "name": NAME, "url": SITE, "source": REPO, "version": S.version(), "license": "MIT", "by": {"name": BRAND, "url": BRAND_URL},
        "summary": plain(S.tagline()), "setup": SETUP, "planner": PLANNER, "deploy": S.deploy_url(),
        "features": [{"name": t, "what": plain(x)} for t, x in S.features()],
        "built_with": [{"piece": plain(a), "product": plain(b)} for a, b in stack],
        "schedule": [{"type": s["type"], "name": s["name"], "miles": s["interval_miles"], "months": s["interval_months"]} for s in E["schedule"]],
        "forecast": {"due_soon_miles": F["due_soon"], "overdue": "at or past the due mileage, or on or past the due date"},
        "search": {"chunk_characters": F["chunk"], "overlap_characters": F["overlap"], "matches": F["matches"], "minimum_score": F["cutoff"], "dimensions": F["dimensions"]},
        "conversation_idle_hours": F["idle_hours"],
        "troubleshooting": [{"see": plain(a), "do": plain(b)} for a, b in trouble],
        "changelog": [{"version": v, "date": S.release_date(v)} for v, _ in S.changelog()],
    }, indent=2, ensure_ascii=False) + "\n"


def feed() -> str:
    entries = []
    for ver, md in S.changelog():
        when = S.release_date(ver)
        eid = f"{SITE}#v{ver.replace('.', '-')}"
        content = blocks(re.sub(r"(?m)^### (.+)$", r"**\1**\n", md))
        entries.append(f"<entry><title>{NAME} {ver}</title><id>{eid}</id><link href=\"{eid}\"/><updated>{when}T00:00:00Z</updated>"
                       f'<content type="html">{html.escape(content)}</content></entry>')
    latest = S.release_date(S.changelog()[0][0])
    return ('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">'
            f'<title>DriveIQ releases</title><id>{SITE}feed.xml</id><link rel="self" href="{SITE}feed.xml"/><link href="{SITE}"/>'
            f"<updated>{latest}T00:00:00Z</updated><author><name>ry-ops</name><uri>{BRAND_URL}</uri></author>" + "".join(entries) + "</feed>\n")


def manifest() -> str:
    return json.dumps({
        "name": NAME, "short_name": NAME, "description": DESC, "start_url": "./", "scope": "./", "display": "browser",
        "background_color": "#f2f0e9", "theme_color": "#f2f0e9",
        "icons": [{"src": "ry-ops.png", "sizes": "512x512", "type": "image/png"}, {"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
        "shortcuts": [{"name": "Service planner", "url": "./planner/"}, {"name": "Setup guide", "url": "./setup/"}],
    }, indent=2) + "\n"


def sitemap() -> str:
    when = S.last_commit_date()
    urls = "".join(f"<url><loc>{u}</loc><lastmod>{when}</lastmod></url>" for u in (SITE, SETUP, PLANNER))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


def favicon() -> str:
    """The ry-ops mark, black on the light theme and light on the dark one."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8.5 0 180.469 180.469"><style>path{fill:#161514}@media (prefers-color-scheme:dark){path{fill:#f2f0e9}}</style>'
            f'<path d="{art.RYOPS_PATH}"/></svg>\n')


# --- Social card -------------------------------------------------------------------------------

def og_stamp() -> dict:
    """What the card shows. If any of it changes, the card is stale."""
    return {"version_free": True, "miles": DEMO["miles"], "lamps": [[u["type"], u["status"]] for u in sorted(E["upcoming"], key=lambda u: u["type"])],
            "signs": art.signs_ahead(E["upcoming"], DEMO["miles"]), "h1": "Know what your car needs next."}


def draw_og() -> None:
    import render_stills as R

    svg = art.social_card()
    R.render(R.flatten(svg, dark=False), HERE / "og.png", 1200, 630, scale=1)
    (HERE / "og.json").write_text(json.dumps(og_stamp()) + "\n")


# --- Build -------------------------------------------------------------------------------------

def build(out: Path) -> None:
    unknown = [k for k in S.sections() if k not in QUESTIONS]
    S.need(not unknown, f"README has sections the site doesn't show: {unknown} (add them to QUESTIONS in site/build.py)")
    S.ui_check()
    if out.exists():
        shutil.rmtree(out)
    for sub in ("setup", "planner", "shots"):
        (out / sub).mkdir(parents=True)
    files = {
        "index.html": landing(), "setup/index.html": setup_page(), "planner/index.html": planner_page(), "404.html": page_404(),
        "llms.txt": llms_txt(), "llms-full.txt": llms_full(), "driveiq.json": driveiq_json(), "feed.xml": feed(),
        "site.webmanifest": manifest(), "sitemap.xml": sitemap(), "robots.txt": f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n",
        "favicon.svg": favicon(), ".nojekyll": "",
    }
    for name, text in files.items():
        (out / name).write_text(text)
    for name in ("site.js", "engine.js", "drive.js", "lock.js", "setup.js", "planner.js", "og.png", "ry-ops.png"):
        shutil.copy(HERE / name, out / name)
    for f, _, _ in SHOTS:
        shutil.copy(ROOT / "docs/screenshots" / f, out / "shots" / f)
    shutil.copytree(HERE / "fonts", out / "fonts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--og"]:
        draw_og()
        print("drew", HERE / "og.png")
    else:
        dest = Path(sys.argv[1]) if sys.argv[1:] else ROOT / "_site"
        build(dest)
        print("built", dest)
