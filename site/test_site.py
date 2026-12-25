"""Checks for DriveIQ's GitHub Pages site: python3 -m unittest discover -s site -p "test_*.py"

Standard library only (node, when it's installed, also checks that site/engine.js is DriveIQ's own
code and that the demo behaves). Builds the site twice and fails when the site and the repository
disagree, when a page promises something the docs don't, when the copy slips into the plural, when a
link or anchor goes nowhere, when a page loads anything from another origin, when a picture's
resting frame isn't its last, when anything that looks like a real car's records turns up, or when
the two builds differ.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import build as B  # noqa: E402
import source as S  # noqa: E402

NODE = shutil.which("node")


class Page(HTMLParser):
    """Collects what the tests look at: ids, links, scripts, metas, headings and visible text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.scripts: list[dict] = []
        self.meta: dict[str, str] = {}
        self.h1 = 0
        self.svgs: list[dict] = []
        self.text: list[str] = []
        self._skip = 0
        self._script: dict | None = None
        self._template = 0
        self.lang = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self._template += 1
        if self._template:
            return
        if tag == "html":
            self.lang = a.get("lang", "")
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if k in a and tag not in ("use",):
                self.links.append((tag, a[k]))
        if tag == "meta":
            key = a.get("name") or a.get("property") or a.get("http-equiv")
            if key and key not in self.meta:
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.meta["canonical"] = a["href"]
        if tag == "h1":
            self.h1 += 1
        if tag == "svg":
            self.svgs.append(a)
        if tag == "script":
            self._script = {**a, "body": ""}
        if tag in ("script", "style", "svg"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "template":
            self._template -= 1
            return
        if self._template:
            return
        if tag == "script" and self._script is not None:
            self.scripts.append(self._script)
            self._script = None
        if tag in ("script", "style", "svg"):
            self._skip -= 1

    def handle_data(self, data):
        if self._script is not None:
            self._script["body"] += data
        elif not self._skip and not self._template:
            self.text.append(data)

    @property
    def visible(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.text))


def parse(path: Path) -> Page:
    p = Page()
    p.feed(path.read_text())
    return p


def graph(page: Page) -> list[dict]:
    blobs = [json.loads(s["body"]) for s in page.scripts if s.get("type") == "application/ld+json"]
    assert len(blobs) == 1, "one JSON-LD block per page"
    return blobs[0]["@graph"]


PAGES = ["index.html", "setup/index.html", "planner/index.html", "404.html"]
SCRIPTS = ["site.js", "engine.js", "drive.js", "lock.js", "setup.js", "planner.js"]


def node(code: str) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(code)
    return subprocess.run([NODE, f.name], capture_output=True, text=True, check=True).stdout


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "a"
        B.build(cls.out)
        cls.pages = {name: parse(cls.out / name) for name in PAGES}
        cls.src = {name: (cls.out / name).read_text() for name in PAGES}
        cls.index, cls.html = cls.pages["index.html"], cls.src["index.html"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # --- the files ---------------------------------------------------------------------------

    def test_files(self):
        for name in PAGES + SCRIPTS + ["llms.txt", "llms-full.txt", "driveiq.json", "feed.xml", "sitemap.xml", "robots.txt", "site.webmanifest",
                                       "favicon.svg", ".nojekyll", "og.png", "ry-ops.png", "shots/home.png", "shots/aiana.png"]:
            self.assertTrue((self.out / name).exists(), name)
        self.assertEqual(len(list((self.out / "fonts").glob("*.woff2"))), 3)

    def test_build_is_reproducible(self):
        other = Path(self.tmp.name) / "b"
        B.build(other)
        for p in self.out.rglob("*"):
            if p.is_file():
                self.assertEqual(p.read_bytes(), (other / p.relative_to(self.out)).read_bytes(), p.name)

    def test_meta(self):
        titles, descs = set(), set()
        for name, page in self.pages.items():
            self.assertEqual(page.lang, "en")
            self.assertEqual(page.h1, 1, f"{name} has one h1")
            for key in ("description", "og:title", "og:image", "twitter:card", "Content-Security-Policy", "viewport"):
                self.assertIn(key, page.meta, f"{name}: {key}")
            self.assertLessEqual(len(page.meta["description"]), 160, name)
            titles.add(page.meta["og:title"])
            descs.add(page.meta["description"])
        self.assertEqual((len(titles), len(descs)), (len(PAGES), len(PAGES)), "every page has its own title and description")
        for name, url in (("index.html", B.SITE), ("setup/index.html", B.SETUP), ("planner/index.html", B.PLANNER)):
            self.assertEqual(self.pages[name].meta["canonical"], url)
        self.assertIn("noindex", self.pages["404.html"].meta["robots"])

    def test_crawler_files(self):
        sm = ET.fromstring((self.out / "sitemap.xml").read_text())
        self.assertEqual([e.text for e in sm.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")], [B.SITE, B.SETUP, B.PLANNER])
        self.assertIn("Sitemap: " + B.SITE + "sitemap.xml", (self.out / "robots.txt").read_text())
        entries = ET.fromstring((self.out / "feed.xml").read_text()).findall("{http://www.w3.org/2005/Atom}entry")
        self.assertEqual(len(entries), len(S.changelog()))
        data = json.loads((self.out / "driveiq.json").read_text())
        self.assertEqual(data["version"], S.version())
        self.assertEqual(len(data["schedule"]), len(S.engine()["schedule"]))
        full = (self.out / "llms-full.txt").read_text()
        self.assertIn(S.setup_md().strip(), full)
        for u in (B.SETUP, B.PLANNER, B.BRAND_URL):
            self.assertIn(u, (self.out / "llms.txt").read_text())

    def test_social_card(self):
        self.assertEqual(struct.unpack(">II", (HERE / "og.png").read_bytes()[16:24]), (1200, 630))
        stamp = json.loads((HERE / "og.json").read_text())
        self.assertEqual(stamp, json.loads(json.dumps(B.og_stamp())), "og.png is stale: run python3 site/build.py --og")

    def test_share_and_stars(self):
        for name in PAGES:
            self.assertGreaterEqual(self.src[name].count(f'data-stars="{B.SLUG}"'), 2, name)
            for net in ("x.com/intent", "linkedin.com/sharing", "bsky.app/intent", "news.ycombinator.com", "reddit.com/submit"):
                self.assertIn(net, self.src[name], name)
            self.assertIn('class="copylink"', self.src[name])

    def test_structured_data(self):
        want = {"index.html": {"WebSite", "Organization", "WebPage", "SoftwareApplication", "SoftwareSourceCode", "FAQPage", "HowTo"},
                "setup/index.html": {"WebPage", "HowTo", "SoftwareApplication"}, "planner/index.html": {"WebPage", "WebApplication"}, "404.html": {"WebPage"}}
        for name, types in want.items():
            g = graph(self.pages[name])
            self.assertLessEqual(types, {n["@type"] for n in g}, name)
            ids = {n["@id"] for n in g if "@id" in n}
            for ref in re.findall(r'\{"@id": "([^"]+)"\}', json.dumps(g)):
                self.assertIn(ref, ids, f"{name}: {ref} is defined on the page")
        app = next(n for n in graph(self.index) if n["@type"] == "SoftwareApplication")
        self.assertEqual(app["softwareVersion"], S.version())

    def test_structured_data_is_visible(self):
        """Every FAQ answer and HowTo step in the JSON-LD is also on the page, for people."""
        flat = lambda s: re.sub(r"\W+", "", s)
        for name in ("index.html", "setup/index.html"):
            text = flat(self.pages[name].visible)
            for n in graph(self.pages[name]):
                for q in n.get("mainEntity", []) if n["@type"] == "FAQPage" else []:
                    self.assertIn(flat(q["name"]), text)
                    self.assertIn(flat(q["acceptedAnswer"]["text"]), text)
                if n["@type"] == "HowTo":
                    steps = [x for s in n["step"] for x in s.get("itemListElement", [s])]
                    self.assertGreater(len(steps), 3)
                    for s in steps:
                        self.assertIn(flat(s["text"]), text, s["text"][:80])

    # --- the site matches the repository -----------------------------------------------------

    def test_faq_answers_are_the_docs(self):
        corpus = S.corpus()
        for q, a in B.FAQ:
            self.assertIn(a, corpus, f"FAQ answer to {q!r} isn't word for word in the docs")
            self.assertRegex(a, r"^[A-Z].*\.\)?$", "an FAQ answer is whole sentences")

    def test_every_readme_section_is_a_question(self):
        self.assertEqual(set(S.sections()), set(B.QUESTIONS))
        for aid, q in list(B.QUESTIONS.values()) + list(B.EXTRA.items()):
            self.assertIn(f'<section class="band', self.html)
            self.assertIn(f'id="{aid}-h">{escape(q, quote=True)}</h2>', self.html)

    def test_unmapped_section_fails_the_build(self):
        for table_, key in ((B.QUESTIONS, "License"), (B.SETUP_ANCHORS, "Updating")):
            saved = table_.pop(key)
            try:
                with self.assertRaises(SystemExit):
                    B.build(Path(self.tmp.name) / "c")
            finally:
                table_[key] = saved

    def test_every_band_answers_first(self):
        for name in ("index.html", "setup/index.html", "planner/index.html"):
            for m in re.finditer(r'<section class="band[^"]*"(?: id="([\w-]+)")?.*?<h2[^>]*>.*?</h2>\s*(<p class="([^"]*)")', self.src[name], re.S):
                self.assertRegex(m.group(3), r"answer|nojs", f"{name} #{m.group(1)} opens with its answer")

    def test_setup_page_is_the_guide(self):
        """Every sentence of docs/SETUP.md is on the page."""
        flat = lambda s: re.sub(r"\W+", "", s)
        text = flat(self.pages["setup/index.html"].visible)
        fence = False
        for ln in S.setup_md().splitlines()[1:]:
            if ln.startswith("```"):
                fence = not fence
                continue
            ln = re.sub(r"^\s*(?:\d+\.|-|#+)\s+", "", ln)
            if not ln.strip() or "deploy.workers.cloudflare.com" in ln or ln.startswith("|--"):
                continue
            for cell in (ln.strip("|").split("|") if ln.startswith("|") else [ln]):
                cell = re.sub(r"^\d\. ", "", cell if fence else B.plain(cell)).replace(" (required)", "")
                if cell.strip() and cell.strip() not in ("Account", "Where"):
                    self.assertIn(flat(cell), text, cell)
        self.assertIn(escape(S.deploy_url()), self.src["setup/index.html"])

    def test_facts_come_from_the_code(self):
        text = self.index.visible
        self.assertIn(S.version(), text)
        F = S.facts()
        self.assertIn(f"{F['due_soon']:,} miles to go, or fewer.", text)
        self.assertIn(f"clears after {F['idle_hours']} hours", text)
        self.assertIn(f"about {F['chunk']:,} characters", text)
        for label_ in S.facts()["phases"].values():
            self.assertIn(label_ if label_ != "Done" else "Indexed", self.html)

    def test_aiana_can_only_do_what_the_page_says(self):
        """The page says a reminder is all Aiana can change. If she gains a tool, the page has to say so."""
        tools = re.findall(r"^\tname: '(\w+)',", S.text("src/worker/routes/search.ts"), re.M)
        self.assertEqual(tools, ["create_reminder", "update_reminder"])

    def test_forecast_rule_is_the_code(self):
        ts = S.text("web/src/lib/maintenanceSchedule.ts")
        self.assertIn("milesRemaining <= 0) || (dueDate != null && dueDate <= today)", ts)
        self.assertIn("milesRemaining <= dueSoonWindowMiles", ts)
        self.assertIn("(last ? last.mileage : 0) + item.interval_miles", ts, "a service never logged counts from mile 0")

    def test_demo_is_the_screenshots_car(self):
        """What the engine says about the demo car is what docs/screenshots/maintenance.png shows."""
        got = [(u["name"], B.label(u), B.detail(u)) for u in S.engine()["upcoming"][:6]]
        self.assertEqual(got, [
            ("Engine Air Filter", "Overdue", "No record on file"),
            ("Oil & Filter Change", "Due soon", "Due at 38,700 mi · last 5/9/2026"),
            ("Tire Rotation", "Due soon", "Due at 38,700 mi · last 5/9/2026"),
            ("Wiper Blades", "Overdue", "Due at 39,300 mi · last 10/12/2025"),
            ("Cabin Air Filter", "Overdue", "Due at 39,900 mi · last 11/1/2025"),
            ("Front Brake Pads", "1,550 mi left", "No record on file"),
        ])

    @unittest.skipUnless(NODE, "node isn't installed")
    def test_engine_is_the_apps_own_code(self):
        subprocess.run([NODE, str(HERE / "engine.mjs"), "--check"], check=True, capture_output=True)
        # Line for line: every line that runs is a line of the app's source, with the types blanked out.
        js = (HERE / "engine.js").read_text()
        for rel in ("web/src/lib/maintenanceSchedule.ts", "src/worker/core/access.ts"):
            part = js.split(f"// --- {rel} ---")[1].split("// --- ")[0]
            words = set(re.findall(r"\w+", S.text(rel)))
            code = part.split("=> {", 1)[1].split("return { ")[0]
            self.assertLessEqual(set(re.findall(r"\w+", code)), words, rel)

    @unittest.skipUnless(NODE, "node isn't installed")
    def test_driving_changes_the_forecast(self):
        """The story the page tells: 250 miles on, the oil is overdue; log it, and it's 7,500 miles off."""
        out = json.loads(node((HERE / "engine.js").read_text() + """
const D = globalThis.DriveIQ, s = D.SCHEDULE.map(x => ({ ...x, ...(D.DEMO.schedule[x.type] || {}) }));
const oil = (m, r) => { const u = D.computeUpcoming(s, r, m, 1000, "2026-11-20").find(x => x.type === "oil_change"); return [u.status, u.milesRemaining]; };
console.log(JSON.stringify([oil(38699, D.DEMO.records), oil(38700, D.DEMO.records),
  oil(38700, [{ maintenance_type: "oil_change", date_performed: "2026-11-20", mileage: 38700 }, ...D.DEMO.records])]));"""))
        self.assertEqual(out, [["due_soon", 1], ["overdue", 0], ["ok", 7500]])

    def test_lock_answers(self):
        lk = S.engine()["lock"]
        self.assertEqual({k: v.get("status", 200) for k, v in lk.items()}, {"unset": 503, "none": 401, "fake": 403, "good": 200})

    def test_tutorial_steps(self):
        for name, (dur, steps) in art.STEPS.items():
            ts = [t for t, _ in steps]
            self.assertEqual(ts, sorted(ts), name)
            self.assertTrue(ts[0] == 0 and ts[-1] < 1, name)
            self.assertIn(f'data-steps="{name}" data-dur="{dur:g}" id="fig-{name}"', self.html)
            for _, text in steps:
                self.assertIn(escape(text, quote=True), self.html)

    def test_projection_is_shared(self):
        """drive.js redraws the first frame art.py drew, from numbers the page hands it."""
        geo = json.loads(unescape(re.search(r'data-geo="([^"]+)"', self.html).group(1)))
        self.assertEqual(geo, json.loads(json.dumps(B.GEO)))
        self.assertIn("JSON.parse(dash.dataset.geo)", (self.out / "drive.js").read_text())

    # --- nothing private ---------------------------------------------------------------------

    def test_nothing_private(self):
        """Ryan's own DriveIQ is private. The site shows the demo car, and names no other."""
        for p in self.out.rglob("*"):
            if p.parent.name == "fonts" or p.suffix not in (".html", ".txt", ".json", ".xml", ".js", ".webmanifest"):
                continue
            t = p.read_text()
            self.assertFalse(re.findall(r"\b[A-HJ-NPR-Z0-9]{17}\b", re.sub(r"sha256-\S+|[A-Za-z0-9+/=]{40,}", "", t)), f"{p.name} holds something shaped like a VIN")
            for m in re.findall(r"https://[\w.-]*ry-ops\.dev[^\s\"'<)]*", t):
                self.assertEqual(m.rstrip("/.,"), "https://ry-ops.dev", f"{p.name} links {m}")
            for m in re.findall(r"github\.com/([\w-]+/[\w.-]+)", t):
                self.assertIn(m.lower(), ("ry-ops/driveiq", "ry-ops/driveiq.git"), p.name)
        makers = r"\b(Toyota|Honda|Ford|Chevrolet|Chevy|GMC|Jeep|Dodge|Subaru|Mazda|Nissan|Hyundai|Kia|Volkswagen|BMW|Audi|Mercedes|Volvo|Tesla|Lexus|Acura)\b"
        for name, page in self.pages.items():
            self.assertFalse(re.findall(makers, page.visible), f"{name} names a car maker")

    # --- who it's from and how it reads ------------------------------------------------------

    def test_says_who_made_it(self):
        for name, page in self.pages.items():
            text = page.visible
            self.assertIn("Hi, I'm Ryan, and ry-ops is the name I make things under", text, name)
            self.assertIn("isn't made, endorsed or affiliated", text, name)
            self.assertIn("are made up", text, name)
            about = text.split("Hi, I'm Ryan", 1)[1].split("latest version", 1)[0]
            for bad in ("repository", "README", "push", "Worker", "drift", "deploy"):
                self.assertNotIn(bad, about)

    def test_copy_says_i(self):
        for name, page in self.pages.items():
            hits = re.findall(r"\b(we|We|our|Our|us|We're|we're|we've)\b", page.visible)
            self.assertFalse(hits, f"{name}: ry-ops copy is first person singular, not plural: {hits}")
        self.assertIn("app I built", self.index.visible)

    def test_no_secrets_or_placeholders(self):
        for p in self.out.rglob("*"):
            if p.suffix in (".html", ".txt", ".json", ".xml", ".js"):
                t = p.read_text()
                for bad in ("TODO", "FIXME", "lorem", "Lorem", "XXX", "undefined</", ">undefined", "None</", ">None<", "ghp_", "github_pat_", "sk-ant-api"):
                    self.assertNotIn(bad, t, f"{p.name} contains {bad}")

    def test_no_raw_markdown(self):
        for name, page in self.pages.items():
            for bad in ("**", "](", "<img", "<br", "```"):
                self.assertNotIn(bad, page.visible, f"{name} shows raw Markdown {bad!r}")

    def test_readme_links_the_site(self):
        self.assertIn(B.SITE, S.readme())

    def test_readme_links_resolve(self):
        """Every file the README shows or links is in the repository, and every page and anchor of
        this site that it links exists."""
        md, n = S.readme(), 0
        for url in re.findall(r'(?:src|href|srcset)="([^"]+)"', md) + re.findall(r"\]\(([^)\s]+)\)", md):
            if url.startswith(B.SITE):
                path, _, frag = url[len(B.SITE):].partition("#")
                name = path + "index.html" if path in ("", "planner/", "setup/") else path
                self.assertTrue((self.out / name).is_file(), url)
                if frag:
                    self.assertIn(f'id="{frag}"', (self.out / name).read_text(), url)
            elif not url.startswith("http"):
                self.assertTrue((S.ROOT / url).exists(), url)
            n += 1
        self.assertGreater(n, 30)

    def test_readme_setup_steps_are_the_guides(self):
        """The README's four steps point at the setup guide's numbered headings, in order."""
        stops = [v for k, v in B.SETUP_ANCHORS.items() if k[0].isdigit()]
        self.assertEqual(re.findall(r"(?m)^\d\. \[[^\]]+\]\(\S+/setup/#([\w-]+)\)", S.section("Set it up")), stops)

    # --- links, ids and code -----------------------------------------------------------------

    def test_links_resolve(self):
        for name, page in self.pages.items():
            here = (self.out / name).parent
            for tag, href in page.links:
                if href.startswith(("mailto:", "data:")) or (href.startswith("http") and not href.startswith(B.SITE)):
                    continue
                url = urlsplit(href)
                if href.startswith(B.SITE):
                    target = self.out / url.path[len("/DriveIQ/"):]
                elif url.path:
                    target = (here / url.path).resolve()
                else:
                    target = self.out / name
                if target.is_dir():
                    target = target / "index.html"
                self.assertTrue(target.exists(), f"{name}: {href} goes nowhere")
                if url.fragment and target.suffix == ".html":
                    self.assertIn(url.fragment, parse(target).ids, f"{name}: #{url.fragment} missing")

    def test_repo_links_exist(self):
        for name in PAGES:
            for m in re.finditer(r'href="https://github\.com/ry-ops/DriveIQ/(?:blob|tree)/main/([^"#?]+)', self.src[name]):
                self.assertTrue((B.ROOT / unescape(m.group(1))).exists(), m.group(1))

    def test_trip_visits_every_band(self):
        self.assertEqual([a for a, _ in B.TRIP], ["top"] + re.findall(r'<section class="band[^"]*" id="([\w-]+)"', self.html))

    def test_ids_are_unique(self):
        for name, page in self.pages.items():
            dup = {i for i in page.ids if page.ids.count(i) > 1}
            self.assertFalse(dup, f"{name} repeats ids {dup}")

    def test_no_third_party_code(self):
        for name, page in self.pages.items():
            for tag, href in page.links:
                if tag in ("script", "img", "iframe", "source", "video", "audio"):
                    self.assertFalse(href.startswith("http") and not href.startswith(B.SITE), f"{name} loads {href}")
            self.assertNotIn("<iframe", self.src[name])
            self.assertNotIn("<form", self.src[name])
        self.assertEqual(set(re.findall(r"https://[\w.-]+", (self.out / "site.js").read_text())), {"https://api.github.com"})
        for js in SCRIPTS[1:]:
            t = (self.out / js).read_text()
            for call in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "innerHTML", "eval(") + (() if js == "setup.js" else ("localStorage",)):
                self.assertNotIn(call, t, f"{js} doesn't use {call}")

    def test_csp_allows_only_the_theme_script(self):
        digest = base64.b64encode(hashlib.sha256(B.THEME_JS.encode()).digest()).decode()
        for name, page in self.pages.items():
            csp = page.meta["Content-Security-Policy"]
            self.assertIn(f"'sha256-{digest}'", csp)
            for rule in ("connect-src https://api.github.com", "object-src 'none'", "frame-src 'none'", "form-action 'none'", "base-uri 'self'"):
                self.assertIn(rule, csp)
            inline = [s for s in page.scripts if "src" not in s and s.get("type") != "application/ld+json"]
            self.assertEqual([s["body"] for s in inline], [B.THEME_JS], f"{name} has one inline script")

    def test_page_weight(self):
        for name, cap in (("index.html", 300_000), ("setup/index.html", 150_000), ("planner/index.html", 130_000), ("site.js", 14_000), ("engine.js", 14_000),
                          ("drive.js", 18_000), ("lock.js", 3_000), ("setup.js", 5_000), ("planner.js", 7_000), ("og.png", 300_000)):
            self.assertLess((self.out / name).stat().st_size, cap, name)

    def test_phone_margins(self):
        css = B.CSS.replace(" ", "")
        for rule in (".wrap{padding-inline:max(20px,env(safe-area-inset-left),env(safe-area-inset-right))}",
                     ".foot{padding-bottom:max(28px,env(safe-area-inset-bottom))}"):
            self.assertIn(rule, css)

    # --- art and motion ----------------------------------------------------------------------

    def test_svgs_are_labelled(self):
        for name, page in self.pages.items():
            for a in page.svgs:
                if a.get("aria-hidden") != "true":
                    self.assertEqual(a.get("role"), "img", f"{name}: {a.get('class')}")
                    self.assertTrue(a.get("aria-label") or a.get("aria-labelledby"), f"{name}: {a.get('class')}")

    def test_svgs_parse(self):
        for name in PAGES:
            # A hidden wrapper's inner drawings are part of it, so only outermost SVGs are parsed.
            for m in re.finditer(r"<svg\b(?:(?!</?svg\b).)*</svg>", re.sub(r'<span class="sh".*?</span>', "", self.src[name], flags=re.S), re.S):
                ET.fromstring(m.group(0))

    def test_every_drawn_class_is_styled(self):
        """An SVG element with no rule paints black on the page, so every class the art uses has one."""
        used = set()
        for fn in art.__dict__.values():
            if callable(fn) and getattr(fn, "__name__", "").endswith("_scene"):
                for nar in (False, True):
                    used |= {c for m in re.findall(r'class="([^"]+)"', fn(narrow=nar)) for c in m.split()}
        used |= {c for m in re.findall(r'class="([^"]+)"', art.windshield()) for c in m.split()}
        for c in sorted(used - {"art", "wide", "narrow", "num", "small", "s15"}):
            self.assertRegex(B.CSS, rf"\.{re.escape(c)}(?![\w-])", f"nothing styles .{c}")

    def test_motion_plays_once(self):
        for name in PAGES:
            for a in re.findall(r"<(?:animate|animateTransform|animateMotion|set)\b[^>]*>", self.src[name]):
                self.assertIn('begin="indefinite"', a)
                self.assertNotIn("repeatCount", a)
        self.assertGreater(self.html.count('begin="indefinite"'), 200)
        self.assertNotIn("infinite", B.CSS, "CSS motion plays once")

    def test_resting_frame_is_the_last(self):
        """Without JavaScript a picture shows its base attributes, so each element animated by
        opacity rests where its animation ends (art.settle)."""
        n = 0
        for m in re.finditer(r'<(?!animate)\w+((?:\s[^<>]*?)?)(?<!/)><animate begin="indefinite" attributeName="opacity" values="([^"]*)"', self.html):
            op = re.search(r'\sopacity="([^"]*)"', m.group(1))
            self.assertIsNotNone(op, m.group(0)[:80])
            self.assertEqual(op.group(1), m.group(2).split(";")[-1], m.group(0)[:120])
            n += 1
        self.assertGreater(n, 100)

    def test_scenes(self):
        self.assertEqual(len(re.findall(r'<svg class="art wide"', self.html)), 7)
        self.assertEqual(len(re.findall(r'<svg class="art narrow"', self.html)), 7, "each picture is drawn again for phones")

    def test_scenes_fit_their_frames(self):
        """Nothing in a drawing sits below or beside its frame, where it would be cut off."""
        for name in ("forecast", "ask", "upload", "lock", "built", "recall", "route"):
            for narrow in (False, True):
                svg = getattr(art, name + "_scene")(narrow=narrow)
                w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
                for tag in re.findall(r"<(?:rect|text)\b[^>]*>", svg):
                    at = {k: float(v) for k, v in re.findall(r'\b(x|y|width|height)="(-?[\d.]+)"', tag)}
                    where = f"{name} {'narrow' if narrow else 'wide'}: {tag[:90]}"
                    self.assertLessEqual(at.get("y", 0) + at.get("height", 0), h, where)
                    if tag.startswith("<rect"):
                        self.assertLessEqual(at.get("x", 0) + at.get("width", 0), w, where)

    def test_svg_transforms_measure_from_the_drawing(self):
        self.assertIn(".art g,.art path,.art rect,.art circle{transform-box:view-box}", B.CSS)
        self.assertGreater(B.CSS.rindex("transform-box:view-box"), B.CSS.rindex("transform-box:fill-box"))

    def test_works_without_javascript(self):
        """The parked dashboard, the forecast and the setup steps are all in the HTML."""
        text = self.index.visible
        for u in S.engine()["upcoming"]:
            self.assertIn(u["name"], text)
        self.assertIn(f"Odometer: {S.demo()['miles']:,} miles", text)
        for sel in (".pedals", ".trylock", ".logit", ".stepbar", ".trip", ".odo"):
            self.assertRegex(B.CSS, rf"html:not\(\.js\)[^{{]*{re.escape(sel)}", f"{sel} hides when it can't work")

    def test_palette_contrast(self):
        def lum(h):
            c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
            c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

        def ratio(a, b):
            la, lb = sorted((lum(a), lum(b)), reverse=True)
            return (la + 0.05) / (lb + 0.05)

        pal = dict(re.findall(r"(--[\w-]+):light-dark\((#[0-9a-f]{6},#[0-9a-f]{6})\)", B.CSS))
        pairs = [(f, b) for f in ("--ink", "--ink2", "--stone", "--accent-ink") for b in ("--bg", "--panel", "--desk", "--accent-wash")]
        pairs += [("--good", "--good-wash"), ("--soon", "--soon-wash"), ("--accent-ink", "--accent-wash"), ("--good", "--bg"), ("--soon", "--panel")]
        for fg, bg in pairs:
            for mode in (0, 1):
                f, b = pal[fg].split(",")[mode], pal[bg].split(",")[mode]
                self.assertGreaterEqual(ratio(f, b), 4.5, f"{fg} on {bg} ({'dark' if mode else 'light'})")
        fixed = dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{6})", B.CSS))
        for fg in ("--dashink", "--dashdim", "--amber", "--red"):
            for bg in ("--dash1", "--dash2"):
                self.assertGreaterEqual(ratio(fixed[fg], fixed[bg]), 4.5 if fg != "--red" else 3, f"{fg} on {bg}")


if __name__ == "__main__":
    unittest.main()
