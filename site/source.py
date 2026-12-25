"""Read DriveIQ's repository for the site.

Everything the site states comes through here: the README, docs/SETUP.md, CHANGELOG.md,
package.json, wrangler.jsonc and the app's own TypeScript. The numbers the pages show (the chunk
size, the match cut-off, the due-soon window, the idle hours) and the words on the app's buttons
are read out of the source text with patterns that must match exactly once.

What the app would *say* about a car isn't read, it's run: site/engine.mjs runs the app's own code
on the demo car and saves the answers in site/engine.json, which engine() loads.

If something this reads moves or is renamed, need() stops the build and names it, so the site
can't quietly ship a gap or a stale fact.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent


class SourceError(SystemExit):
    pass


def need(cond: object, what: str) -> None:
    if not cond:
        raise SourceError(f"site/source.py: couldn't read {what} from the repository")


@cache
def text(rel: str) -> str:
    p = ROOT / rel
    need(p.exists(), rel)
    return p.read_text()


def readme() -> str:
    return text("README.md")


def setup_md() -> str:
    return text("docs/SETUP.md")


def changelog_md() -> str:
    return text("CHANGELOG.md")


def corpus() -> str:
    """Every doc the site quotes, for the tests that check a quote is really there."""
    return "\n".join((readme(), setup_md(), changelog_md()))


def one(pattern: str, src: str, what: str, flags: int = 0) -> re.Match:
    found = list(re.finditer(pattern, src, flags))
    need(len(found) == 1, what)
    return found[0]


# --- Markdown structure ------------------------------------------------------------------------

def split_sections(md: str, level: int = 2) -> tuple[str, dict[str, str]]:
    # Headings inside code fences aren't headings.
    fence, out, cur, name, intro = False, {}, [], None, ""
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(rf"^{'#' * level} (.+)$", line)
        if m:
            if name is None:
                intro = "\n".join(cur)
            else:
                out[name] = "\n".join(cur).strip()
            name, cur = m.group(1).strip(), []
        else:
            cur.append(line)
    if name is None:
        return "\n".join(cur), {}
    out[name] = "\n".join(cur).strip()
    return intro, out


@cache
def sections() -> dict[str, str]:
    secs = split_sections(readme())[1]
    need(len(secs) >= 5, "the README's sections")
    return secs


@cache
def setup_sections() -> dict[str, str]:
    secs = split_sections(setup_md())[1]
    need(len(secs) >= 7, "docs/SETUP.md's sections")
    return secs


def section(name: str) -> str:
    need(name in sections(), f"README section '## {name}'")
    return sections()[name]


def setup_section(name: str) -> str:
    need(name in setup_sections(), f"docs/SETUP.md section '## {name}'")
    return setup_sections()[name]


def table(md: str, n: int = 0) -> tuple[list[str], list[list[str]]]:
    """The nth Markdown table in md: its header cells, and its rows of cells."""
    tables = re.findall(r"((?:^\|.*\|[ \t]*\n?)+)", md, re.M)
    need(len(tables) > n, f"table {n + 1}")
    rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]
            for r in tables[n].strip().splitlines()]
    return rows[0], rows[2:]


def bullets(md: str) -> list[str]:
    """Top-level "- " items, each joined onto one line."""
    out: list[str] = []
    for line in md.splitlines():
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif out and line.startswith("  ") and line.strip():
            out[-1] += " " + line.strip()
    return out


def features() -> list[tuple[str, str]]:
    out = []
    for b in bullets(section("What it does")):
        m = re.match(r"\*\*(.+?)\*\*: (.+)", b)
        need(m, f"a '**name**: text' feature in {b!r}")
        out.append((m.group(1), m.group(2)))
    need(len(out) >= 4, "the README's features")
    return out


def tagline() -> str:
    m = one(r"(?m)^Your vehicle's service history, reminders and manuals in one place.*$", readme(), "the README's opening line")
    return m.group(0)


def deploy_url() -> str:
    m = re.search(r"\]\((https://deploy\.workers\.cloudflare\.com/\?url=[^)\s]+)\)", readme())
    need(m, "the Deploy to Cloudflare link")
    return m.group(1)


# --- Version and dates ---------------------------------------------------------------------------

def version() -> str:
    return json.loads(text("package.json"))["version"]


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


@cache
def last_commit_date() -> str:
    return _git("log", "-1", "--format=%cs") or "2026-12-25"


@cache
def release_date(label: str) -> str:
    """The day a version's heading first appeared in CHANGELOG.md."""
    log = _git("log", "--reverse", "--format=%cs", "-S", f"## {label}\n", "--", "CHANGELOG.md").splitlines()
    need(log, f"the date of changelog heading {label}")
    return log[0]


def changelog() -> list[tuple[str, str]]:
    secs = split_sections(changelog_md())[1]
    out = [(k, v) for k, v in secs.items() if re.fullmatch(r"\d+\.\d+\.\d+", k)]
    need(out and out[0][0] == version(), "the changelog's newest version, matching package.json")
    return out


# --- Facts from the code ---------------------------------------------------------------------------

def _int(pattern: str, rel: str, what: str) -> int:
    return int(one(pattern, text(rel), what).group(1).replace("_", ""))


@cache
def facts() -> dict:
    ingest, search = "web/src/lib/pdfIngest.ts", "src/worker/routes/search.ts"
    ask = one(r"vectorizeSearch\(c\.env, body\.query, (\d+), ([\d.]+)\)", text(search), "how many matches a question looks at")
    phases = dict(re.findall(r"'?([\w-]+)'?: '([^']+)',", one(
        r"const PHASE_LABEL[^{]*\{(.*?)\n\}", text("web/src/components/UploadDocumentModal.tsx"), "the upload window's steps", re.S).group(1)))
    need(list(phases) == ["parsing", "indexing-text", "rendering-images", "done"], "the upload window's four steps")
    return {
        "chunk": _int(r"const CHUNK_SIZE = (\d+);", ingest, "the chunk size"),
        "overlap": _int(r"const CHUNK_OVERLAP = (\d+);", ingest, "the chunk overlap"),
        "batch": _int(r"const BATCH = (\d+);", ingest, "the upload batch size"),
        "page_px": _int(r"const fullScale = (\d+) / baseViewport\.width;", ingest, "the page image's width"),
        "matches": int(ask.group(1)), "cutoff": float(ask.group(2)),
        "due_soon": _int(r"dueSoonWindowMiles = (\d+)", "web/src/lib/maintenanceSchedule.ts", "the due-soon window"),
        "idle_hours": _int(r"IDLE_HOURS = (\d+);", "src/worker/core/conversation.ts", "the chat's idle hours"),
        "dimensions": int(one(r"--dimensions=(\d+)", setup_md(), "the index's dimensions").group(1)),
        "phases": phases,
    }


UI = {
    # What a scene draws: the file its words live in.
    "Ask Aiana about your vehicle…": "web/src/pages/Aiana.tsx",
    "Upload document": "web/src/pages/Aiana.tsx",
    "Indexed — you can ask Aiana about it now.": "web/src/components/UploadDocumentModal.tsx",
    "Log service": "web/src/pages/Dashboard.tsx",
    "Overdue": "web/src/pages/Dashboard.tsx",
    "Due soon": "web/src/pages/Dashboard.tsx",
    "Tap to check with NHTSA": "web/src/pages/Dashboard.tsx",
    "Check NHTSA now": "web/src/pages/Dashboard.tsx",
    "Finish setting up DriveIQ": "web/src/components/SetupRequired.tsx",
    "No record on file": "web/src/pages/Maintenance.tsx",
    "Documents Aiana can search": "web/src/pages/Settings.tsx",
}


def ui_check() -> None:
    """Every label the pictures and the demo use is still one the app draws."""
    for label, rel in UI.items():
        need(label in text(rel), f"the label {label!r} in {rel}")


@cache
def engine() -> dict:
    p = HERE / "engine.json"
    need(p.exists(), "site/engine.json (run node site/engine.mjs)")
    data = json.loads(p.read_text())
    now = hashlib.sha256("\0".join(text(f) for f in data["made_from"]).encode()).hexdigest()
    need(now == data["fingerprint"], "site/engine.json for the current code: run node site/engine.mjs; it")
    return data


@cache
def demo() -> dict:
    return json.loads((HERE / "demo.json").read_text())


@cache
def car_paths() -> str:
    """The car from the repository's own docs/hero.svg."""
    m = one(r"<!-- car outline -->\s*<g[^>]*>\s*(.*?)\s*</g>", text("docs/hero.svg"), "the car in docs/hero.svg", re.S)
    d = re.search(r'<path d="([^"]+)"', m.group(1))
    wheels = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', m.group(1))
    need(d and len(wheels) == 2, "the car's body and two wheels in docs/hero.svg")
    return d.group(1), [tuple(map(float, w)) for w in wheels]


def strip_html(md: str) -> str:
    md = re.sub(r"(?m)^\s*\[?!\[[^\]]*\]\([^)]*\)\]?(?:\([^)]*\))?\s*$", "", md)
    md = re.sub(r"<p align[^>]*>.*?</p>", "", md, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", md)
