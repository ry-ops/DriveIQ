# ry-ops project site playbook

How this site is built, and the bar every ry-ops project site on GitHub Pages has to clear.

m0n0's site was the first benchmark. proxmox-mcp-server, fortigate-mcp-server, unifi-mcp-server,
k3s-mcp-server, Cairn, mr-robot, Spudger, Liner, the Twin Ports tracker, ux-glass and Rawk On each
raised the bar. This file carries Rawk On's whole checklist, adds what DriveIQ raised, and is the
benchmark for the next site. Copy it whole into the next repo and add to it there; don't fork a
shorter list.

DriveIQ is the first site that ships the product's own code instead of a copy of it, and the first
where one object, a made-up car, runs through the whole page. Where a line below is about something
DriveIQ doesn't have, the Divergences say why rather than dropping it.

## How this site works

- `site/engine.mjs` lifts three pieces out of DriveIQ's TypeScript with Node's own type stripping
  and nothing to install: the forecast (`web/src/lib/maintenanceSchedule.ts`), the login check and
  team-domain helper (`src/worker/core/access.ts`), and the starting schedule from the migrations.
  It writes them to `site/engine.js`, which the pages run, and works the demo car out in advance
  into `site/engine.json`, which the builder prints for readers without JavaScript. Run
  `node site/engine.mjs` after changing one of those files; `--check` says whether it's needed, and
  the workflow always runs it before building.
- `site/build.py` writes the whole site into one folder (`_site` by default) with the Python
  standard library and nothing else, on Python 3.11 or newer: the landing page, the setup guide
  (`setup/`), the planner (`planner/`), a 404, `llms.txt`, `llms-full.txt`, `driveiq.json`, the
  releases feed, the sitemap and the web manifest. `python3 site/build.py /tmp/site`.
- `site/source.py` reads the repository: the README, `docs/SETUP.md`, `CHANGELOG.md`, the version,
  and the code's own numbers and labels (the due-soon threshold, how many pages Aiana gets, how
  long a conversation lasts, the words on the buttons). If something it reads moves or is renamed,
  the build stops and names it instead of shipping a gap.
- `site/demo.json` is the made-up car, copied from the repo's own screenshots. Nothing on the site
  comes from anyone's real vehicle.
- `site/art.py` draws the page's SVG: the thirteen warning lamps, the windshield, the dials, and
  seven scenes with a wide and a separate phone drawing each. `art.STEPS` gives each tutorial its
  steps.
- `site/site.js` is the shared page script (theme, scenes, Pause and Replay, step-through, copy
  buttons, star count, share) plus the road trip navigation. `site/drive.js` is the dashboard,
  `site/lock.js` the "Try to get in" box, `site/planner.js` the planner and `site/setup.js` the
  checklist. Nothing needs any of them to read the page.
- `site/style.css` is the shared ry-ops.dev stylesheet, inlined into each page; `site/driveiq.css`
  is inlined after it and carries DriveIQ's accent and everything only this site has.
- `site/og.png` is the social card. `python3 site/build.py --og` redraws it and stamps
  `site/og.json`; the tests fail when the stamp no longer matches the repo.
- `site/test_site.py` builds the site twice and checks it against the repository:
  `python3 -m unittest discover -s site -p "test_*.py"`.
- `site/render_stills.py` renders each scene's final frame with librsvg: a first look, never the
  last (see "Check every scene in a real browser").
- `.github/workflows/pages.yml` lifts the code, runs the tests and builds on pull requests
  (download the `github-pages` artifact to look), and builds and deploys on pushes to `main`.
- Look locally: `python3 site/build.py /tmp/site && python3 -m http.server -d /tmp/site`.

## Design rules (ry-ops.dev style)

- Palette: ivory, paper, clay, ink, stone, hairline rules, and one accent per project. DriveIQ's
  accent is the red of the app itself (`#d5101f`, `#ff5a63` in dark) with a darker ink shade for
  text that passes WCAG AA in both themes. Green, amber and red mean what they mean in the app (on
  schedule, due soon, overdue) and always come with a word. The dashboard keeps its dark face in
  both themes. Dark mode follows the system; the header toggle overrides it and is remembered.
- Type: Schibsted Grotesk for text, Source Serif 4 for ledes and answers, JetBrains Mono for labels,
  code and the demo's log, self-hosted with `font-display: swap` and the main face preloaded.
- Structure from m0n0: numbered runs (`000 / ...`), 1px rules, one idea per band, alternating bands.
- Copy is first person singular. ry-ops is one person: "I", never "we", "our" or "us".
- Family, not clone: each site keeps the ry-ops frame and draws its own world (proxmox's racks,
  k3s's hexagon pods, Cairn's kraft notebooks, Spudger's TV, Liner's PaperColor, ux-glass's iPhone
  in a mirror window on a KDE desktop, Rawk On's radio and
  playlists, DriveIQ's dashboard and the road ahead of it).

## Benchmark checklist

Each new site meets every line, or says in its pull request why a line doesn't apply.

**Brand**
- [ ] The ry-ops mark, copied unchanged from ry-ops.dev (`public/logo-black.svg` in
      fabric-forge/blog), in the header linking to https://ry-ops.dev, in the footer with
      "ry-ops", and on the social card with "ry-ops.dev". Drawn in `currentColor`.
- [ ] The mark is the favicon and (`ry-ops.png`, 512 px) the apple-touch icon and JSON-LD logo.
- [ ] ry-ops is the `Organization` in JSON-LD (`url` https://ry-ops.dev, `logo`, `sameAs`
      GitHub), and the author and publisher of the work, the source code and each page.
- [ ] llms.txt and llms-full.txt name ry-ops and link https://ry-ops.dev.
- [ ] Credit for upstream work (a fork's original author, a bundled font) and a trademark line
      when the project works with someone else's product (Spudger: Samsung, Tizen).

**GitHub stars and sharing**
- [ ] Live star count from `api.github.com/repos/OWNER/REPO`, fetched in the browser with no
      token, cached in localStorage for an hour, in a slot whose width is reserved so nothing
      moves when the number arrives. If the API is unreachable the count is hidden and the
      button still works. Without JavaScript the button shows no empty slot.
- [ ] A "Star on GitHub" button in the header, in the hero and in the share row.
- [ ] Share links as plain intent URLs, nothing loaded until clicked: X, LinkedIn, Bluesky,
      Hacker News, Reddit, Copy link, and the native share sheet where the browser has one.
      No third-party scripts, widgets or trackers anywhere.

**Motion and art**
- [ ] Original SVG art inline in the page, drawn with the page's CSS variables so it follows
      light and dark mode, telling a true story from the README (no invented features or numbers).
- [ ] Where the README or docs show a flow, the scene shows what that flow shows: its words, its
      names, its numbers (Spudger: the real `tizen package` / `sdb install` command line, the real
      model number on the TV).
- [ ] Where the product has its own art (covers, icons, stickers), use the product's own files,
      inlined from the source, not a redrawing. (Spudger has none to inline; see the divergence.)
- [ ] The art's default styles are its final frame: with `prefers-reduced-motion`, the pause
      control, no JavaScript, printing, or a still render (the social card), every outcome shows.
- [ ] A separate phone layout of every wide scene, not a scaled-down desktop one.
- [ ] Every story band with a picture or flow gets its own animated scene.
- [ ] Motion has a purpose, plays when its scene comes into view, and a visible "Pause motion"
      control stops all of it and is remembered.

**Answer engines (AEO)**
- [ ] Section headings are the questions people ask; the first paragraph under each answers it.
      Every README section maps to a question, and an unmapped one fails the build.
- [ ] One JSON-LD `@graph` per page with `@id`s that join up: WebSite, Organization, WebPage
      with BreadcrumbList, SoftwareApplication, SoftwareSourceCode, FAQPage and HowTo, plus
      CollectionPage with an ItemList on reference pages.
- [ ] Every FAQ answer, HowTo step and in-page `url` in the JSON-LD is visible on the page.
- [ ] FAQ answers are doc passages, word for word, and a test checks each one against the repo.
      Write the questions people ask; take the answers from the docs, so the FAQ can't promise
      more.
- [ ] Copy is taken from the repository's own sentences wherever it states a fact.
- [ ] `llms.txt` (short, with links), `llms-full.txt` (everything in one file) and a JSON export
      of the reference data.
- [ ] The WebPage names what it is about (`mentions`), which parts a voice assistant should read
      (`speakable`) and when it changed (`dateModified`); every step-by-step section in the
      docs becomes a HowTo.

**Search (SEO)**
- [ ] Unique title and description per page, the description 160 characters or fewer, canonical
      URL, `robots` meta, `theme-color` for light and dark, Open Graph and Twitter tags with a
      1200x630 PNG card and its alt text.
- [ ] `sitemap.xml` with every page and its `lastmod`, `robots.txt` pointing at it, `.nojekyll`,
      a `404.html` marked `noindex` whose links work from any path, and a `site.webmanifest`.
- [ ] Deep links: every section and every reference item has a stable `id`.

**Security**
- [ ] A Content-Security-Policy meta on every page: scripts only from the site plus the hash of
      the one inline theme script, `connect-src` only `api.github.com`, no objects, no frames, no
      forms. A test checks the hash matches the script.

**Quality**
- [ ] Generated from the repository, with a test that fails when the site and the repository
      disagree (summary, FAQ, steps, counts, tools, social card stamp, links, anchors, links into
      the repository).
- [ ] Reference pages carry the facts a reader needs to act, from the docs, and a test fails if
      one is missing.
- [ ] The build is reproducible: dates come from git, and a test builds twice and compares.
- [ ] Tests for: no third-party `src`, no iframes, page weight, one inline script, first-person
      copy, meta description length, no leftover Markdown, no placeholders.
- [ ] Accessible: skip link, landmarks, one `h1`, every SVG labelled (`role="img"` with a title
      and desc) or `aria-hidden`, visible focus, tables that stack on phones, nothing conveyed by
      colour alone, text contrast of at least 4.5:1 in both themes, checked by a test.
- [ ] Fast: no framework, CSS inlined, one small deferred script, self-hosted fonts, no external
      requests before first paint.
- [ ] Desktop and phone screenshots in the pull request. Where the session has no browser, say
      so, render the art's still frames instead, and point at the `github-pages` artifact.
- [ ] The Pages workflow runs the tests, builds on pull requests even before Pages is turned on
      (`configure-pages` runs only when deploying), and pins every action to a commit.

**Added by Cairn**
- [ ] Each scene moves once. It plays when it comes into view, then holds its final frame;
      nothing loops (a test fails on `repeatCount="indefinite"` or `infinite` in the CSS), and
      every SMIL animation waits with `begin="indefinite"` until the script starts it.
- [ ] Each moving scene has a Replay button, hidden when motion is off.
- [ ] Where the product has variants a reader would want to try, one object shows them all with
      the product's own data, and a picker switches it. (Spudger has no such variants; see the
      divergence.)
- [ ] No duplicate `id`s on any page, checked by a test; art drawn twice gets prefixed ids.
- [ ] A releases page from the changelog, with dates from git and an Atom `feed.xml`. (Spudger has
      no changelog and no version; see the divergence.)
- [ ] A print stylesheet: the bands print as a document, motion off, no controls.
- [ ] The test suite uses the standard library only and runs on every pull request.

**Added by Spudger**
- [ ] **Scene stylesheet.** The scenes are styled from one block in `site/spudger.css` scoped under
      `.art`, not with per-element inline fills. Real-world objects a reader must recognise (the TV,
      the laptop, a server) are drawn in fixed dark hex so a TV reads as a TV in both themes; only
      the accent marks, links and highlights use the theme variable. The still render exposed the
      failure this prevents: an element with no rule paints black on the live page, and a label
      filled with the page colour vanishes. A scene element with no rule is a bug to catch before
      shipping.
- [ ] **First-person over we-voiced docs.** Spudger's own docs are written in the first person
      plural ("we"). Ryan's rule is first person singular. So the site *authors* its band prose in
      "I"; the only verbatim doc quotes on the page are we-free passages (the FAQ answers and the
      ethos pull-quote) and code blocks. `llms-full.txt` keeps the raw docs verbatim as the machine
      source of truth, so it does contain "we"; a test (`test_copy_says_i`) forbids we/our/us in the
      authored HTML copy and leaves the raw-docs mirror alone. When the next docs repo is voiced in
      "we", do the same: author in "I", quote only we-free lines, mirror the raw docs untouched.
- [ ] **Offline still render.** `site/render_stills.py` renders each scene to a PNG for review
      where no browser is available, flattening `light-dark()`/`var()` and named entities for
      librsvg. It is not part of the build or the tests.

**Added by Liner**
- [ ] **The hero says what the thing is on a phone, in one look.** H1 in plain words ("Liner notes
      for whatever's playing. On six-color e-paper."), then a scene that shows the product doing
      its one job, end to end: the change, the device, the result. On a phone the scene's timeline
      shrinks to three stops in the reader's terms ("track changes", "on your phone",
      "on the e-paper"), not the engineer's five.
- [ ] **One shared SMIL timeline per scene.** Every `<animate>` in a scene has the same `dur`, waits
      with `begin="indefinite"`, and places itself with `keyTimes` holds, so the whole story is one
      clock that site.js starts with `setCurrentTime(0)` and `beginElement()` when the scene
      scrolls into view. Each element's base attribute is its final frame, so no-JS, reduced
      motion, Pause, print and a still render all show the finished picture.
- [ ] **Check every scene in a real browser, at several moments.** Pause each scene's timeline at
      fractions of its length (`svg.pauseAnimations(); svg.setCurrentTime(t)`) in WebKit (GTK 4
      WebKitGTK under xvfb works in a session with no desktop) and look at the frames, on desktop,
      on a 390 px phone (an iframe that width inside a wider window) and in dark mode. librsvg
      stills missed every one of the bugs this found on Liner.
- [ ] **`transform-box` stays on the view box for SVG drawn with transform attributes.** The
      shared stylesheet sets `.art g,.art path,.art rect{transform-box:fill-box}` for other sites'
      CSS keyframes. A browser then measures a `transform="translate() scale()"` from the group's
      own box, so every scaled cover on Liner landed in the wrong place in WebKit, while librsvg
      (which ignores the property) drew it right. `liner.css` puts it back to `view-box` and a test
      checks the override comes last. Any site that scales groups with attributes needs the same.
- [ ] **The product's own data, from the firmware.** Version, poll interval, cache size, pre-fetch
      count, panel size, setup network and address, hostname and the words on each screen come from
      `src/` and `include/`, not from prose, and the tests fail when the page and the firmware
      disagree. The timing bars are drawn from the README's table on one shared scale, and a test
      checks every segment's width.
- [ ] **The product's own art, inlined.** The example covers are lifted from `docs/banner.svg`, not
      redrawn, and the footer says they are made-up examples from the README.
- [ ] **A screen picker that is a real radio group.** Buttons with `role="radio"`, roving
      `tabindex`, arrow keys, an `aria-live` note, and the device's refresh flash between screens.
      Without the script, the now-playing screen and every note show.
- [ ] **Labels never collide.** In a bar chart, a value goes above every segment and steps up a row
      when its neighbour is too close; a segment's name goes inside only where it fits whole.
      Arrows into a box never cross a label. Small type in a phone scene steps up, because a
      440-unit drawing shows at about 350 px.
- [ ] **Unofficial-org branding.** When the repo lives in an org that names someone else's brand,
      ry-ops stays the author and publisher everywhere; the org is a second `Organization`
      (`founder` ry-ops) and the work's `sourceOrganization`; the hero, footer, llms files and JSON
      export say "An unofficial M5Stack project, not affiliated with M5Stack."; and the trademark
      line names every brand the page shows.
- [ ] **No licence claimed when the repo has none.** Liner's repo has no `LICENSE` file, so the page,
      JSON-LD and llms files state no licence, and a test keeps it that way.
- [ ] **Tables keep a value and its unit together** (`2.5&nbsp;s`) and let long row headings wrap on
      a phone; code blocks leave room for their Copy button.
- [ ] **FAQ answers are whole sentences.** Word for word from the README still, but each one reads
      on its own: no answer starts mid-sentence or with a lower-case word.

- [ ] **The footer's about text names Ryan and reads for people who don't write code.** It opens
      "Hi, I'm Ryan", says ry-ops is the name I make things under, says in plain words what the
      project is and, for an outside org, who doesn't make it ("M5Stack makes the hardware, but it
      doesn't make Liner"), and points to ry-ops.dev. No jargon: not "push to main", "drift",
      "repository", "README", "firmware" or "in the open"; "rebuilds itself every time I make a
      change" says the same thing. A test checks the name, the unofficial line and the banned words.

**Added by the Twin Ports tracker**
- [ ] **Side margins on every width, and the iPhone's safe area.** At least 20px a side on a phone,
      28px on a tablet and 32px on a desktop, and `viewport-fit=cover` with
      `env(safe-area-inset-*)` so nothing sits under the rounded corners or the home bar. A test
      checks the rules.

**Added by ux-glass**
- [ ] **A demonstration a reader can use.** When the product turns input into something, the page
      lets the reader give it input and shows what comes out, computed the way the code computes
      it, from tables the build copies out of the code (ux-glass: click, scroll and type in a mock
      mirror window and see the socket line and the Bluetooth report for each). It is plainly
      labelled a simulation, sends nothing, and a test fails if its
      tables or sample bytes drift from the code.
- [ ] **It works without JavaScript too.** With no script the demo shows a sample transcript of the
      hero's story, worked out in Python from the same code.
- [ ] **Mock-ups of the app's own windows.** The tray menu, the Help window and the error message,
      drawn in HTML from the words and colours the app itself uses (read from the code), with a
      test that every menu item and Help row on the page is the app's.
- [ ] **One story across hero, demo and facts.** The hero's click lands on the same icon the demo's
      Notes target covers, and its line and bytes are the ones the demo logs; a test checks the
      click falls inside the icon.
- [ ] **Counters keep their decimals.** A fact like 0.53% counts up with `data-dp`, the unit sits
      outside the counter, and the build takes the number from the measured findings, not prose.
- [ ] **Long code never widens the page.** Row headings in tables wrap; a check at 1280px and 390px
      compares `scrollWidth` with the window width.
- [ ] **Answers before the evidence, for every band**, not only README sections: a test checks
      every band opens with its answer paragraph.
- [ ] **Private notes stay off the page.** Lines a spec marks personal or private, and test logs
      that talk about "the person", never reach the page, and a test checks.

**Added by Rawk On**
- [ ] **Tutorials you can step through.** Each animated scene carries its steps; clicking one takes
      the picture to the end of that step and holds it, arrow keys move between steps, and Play all
      runs it again. Without JavaScript the list is plain text beside the last frame.
- [ ] **The resting frame is enforced in code** (`art.settle()`), and a test re-checks every
      animated element on the page.
- [ ] **Labels in a drawing are the product's.** Every button or status a scene draws is checked
      against the code, so a renamed one breaks the build.

**Added by DriveIQ**
- [ ] **Ship the product's own code, not a port of it.** Where the product has a pure function a
      reader would want to try, lift it out of the source at build time and run that. No second
      version to keep in step, and a test fails if the lifted copy is older than the source.
- [ ] **One thing runs through the whole page.** The car a reader drives at the top is the same one
      in the header, in the cards and in the forecast further down, always at the same mileage. A
      demo that changes the page around it says more than several that don't know about each other.
- [ ] **A page that's useful to someone who never installs it.** The planner works out what a
      reader's own car needs and prints a card for the glovebox. It sends and saves nothing, and
      says so.
- [ ] **The setup guide is something you do, not only read.** Same words as the docs, with ticks
      that are still there tomorrow, a helper that does the one fiddly step, and a search over the
      troubleshooting table. A test checks every sentence of the guide is on the page.
- [ ] **The docs are checked against the code before the site repeats them.** When a page would
      promise something the code doesn't do, fix the doc in the same pull request and leave the
      claim off the page.
- [ ] **Demo data is plainly a demo**, never the owner's, and no car maker's name or logo. A test
      looks for anything shaped like a VIN, a private address or a private repository.
- [ ] **Every class drawn in a scene has a style**, checked by a test, because an unstyled shape
      paints black.
- [ ] **A grid item in a phone layout names its column.** Auto-placement put a field into the
      30px icon column on the planner. Check every form at 390px and 320px.
- [ ] **Every drawing fits its frame**, checked by a test. The phone version of a scene is taller
      than you think once its last row wraps, and what falls below the frame is cut off without a word.
- [ ] **A counter never runs below zero.** The first animation frame can carry a time from before
      the counter started, so clamp the progress at both ends.
- [ ] **The README and the site point at each other.** The README's picture is the site's demo, its
      setup steps link to the guide's stops in order, and a test follows every link and picture in it.

### Divergences (why some lines above don't apply)

- **The first real-browser check came after the merge.** The session that built this had no browser
  that could open an unpublished page. The scripts were run against the built pages in jsdom, and
  every page was laid out at 390px and 1280px in light and dark with WeasyPrint, which found two
  layout bugs. Chromium on the live site then found four that neither could show: counters that
  flashed a negative number, mileposts bunched at the top of the side road, their hover labels
  squeezed, and the bottom of the phone drawing of Aiana cut off. Safari and touch are still unseen.
- **No live count of anything but stars**, and no store listing: DriveIQ is a deploy button.
- **No real recall data.** The recall scene shows blank rows, because a made-up recall could be
  mistaken for a real one.

## What each site added

**proxmox-mcp-server over m0n0**: the ry-ops mark and ry-ops.dev links, the live star count, Star
buttons and share links; a generated reference page with its own ItemList; HowTo and
BreadcrumbList data, `llms-full.txt` and a JSON export; light and dark mode with a remembered
toggle; inline SVG art with a designed still frame and a site-wide pause; a pull-request build
and a social card checked by tests.

**fortigate-mcp-server**: an animated diagram for every story band with its own phone layout; a
read-only preview on the tool map; four tool kinds on the reference page; MCP resources and
prompts listed from the code; `speakable`, `mentions` and a web manifest; `configure-pages` only
when deploying.

**unifi-mcp-server**: a Content-Security-Policy; README sentences as copy; fork credit and a
trademark line; a settings preview; each tool's HTTP call with a link to the vendor's docs; a
terminal replay parsed from the repository's recorded test; view transitions between pages; a
stdlib-only builder.

**k3s-mcp-server**: FAQ answers checked word for word against the README; reference facts a
reader needs to act; a reproducible build with dates from the last commit; its own identity
inside the family.

**Cairn**: the first site for an app rather than an MCP server — the product's own covers,
stickers and badges inlined from `src/` and recolored by the app's own rule; scenes taken from the
README's pictures; one-shot motion with a Replay button per scene; a paper picker; a releases page
and Atom feed from `CHANGELOG.md`; and tests for duplicate ids, text contrast in both themes,
looping motion, labelled SVG and resolving JSON-LD `url`s. Merged the four MCP playbooks into one.

**Spudger**:
- The first site for a plain docs-and-shell-tools repo: no app, no server, no version, no
  changelog. It shows what divergence that forces (no releases page or feed, a roadmap band
  instead) and keeps the rest of the checklist.
- A scene stylesheet: scenes styled from one `.art`-scoped block, real objects in fixed dark hex so
  a TV reads as a TV in both themes, accent marks on the theme variable. Catches the "unstyled
  element paints black" and "label vanishes into the page colour" bugs before shipping.
- First-person authoring over we-voiced docs: author in "I", quote only we-free doc passages
  verbatim, mirror the raw docs untouched in `llms-full.txt`, and a test keeps the authored copy
  singular.
- Scenes true to the device: the real `tizen package` / `sdb install` command line, the real model
  number on the TV, the "you can with no root vs locked without root" ceiling, and the roadmap
  ridge — all from the README, the findings log and the device ceiling doc.
- An offline still render (`render_stills.py`) for reviewing art where no browser is available.

**Liner**:
- The first site for firmware on a device, and the first outside the ry-ops account (m5stack-lab),
  with unofficial-org branding that keeps ry-ops as author and says plainly it isn't M5Stack's.
- A hero that tells the product's one job end to end on one shared SMIL timeline, with a
  three-stop phone version written in the reader's terms.
- Facts from the firmware's own constants and render functions, the README's timing table drawn
  to scale and checked segment by segment, and the README's own example covers inlined.
- A real-browser check of every scene at several moments, on desktop, phone and dark mode, which
  found the `transform-box` trap that librsvg can't show.
- A five-screen device with an accessible radio-group picker and the panel's refresh flash.

**Twin Ports tracker**: phone, tablet and desktop margins with the iPhone safe area; base maps
behind the hero; a project map that loads only when asked.

**ux-glass**:
- The first site for a desktop app that drives another device, with a live demonstration: a mock
  mirror window that answers real clicks, scrolls and keys with the exact socket lines and
  Bluetooth reports ux-glass sends, from the app's own key tables, and a no-JS transcript.
- Mock-ups of the app's own tray menu, Help window and error message, from the app's own words.
- Seven animated scenes, each with a phone drawing, checked frame by frame in WebKit on desktop,
  phone and dark mode, and the demo exercised by synthetic events in the same browser.
- Facts from the code and the measured findings (0.53%, 32767 steps, 60 updates a second), decimal-aware counters, and a test that every band opens with its answer.

**Rawk On**:
- The first site for a browser extension, and the first with **tutorials you can step through**:
  each animated scene carries its steps (`art.STEPS`: a duration and the moment each step starts),
  the list beside it seeks the picture to the end of the step you click and holds it there, arrow
  keys move between steps, and Play all runs it again, lighting each step as it happens. Without
  JavaScript the list is plain text beside the last frame. Tests check every step is on the page
  and in the HowTo JSON-LD.
- **Resting frame enforced in code.** `art.settle()` sets every element's opacity to where its
  opacity animation ends, so the base attributes are always the final frame (no-JS, print, librsvg
  and the og image all agree), and a test re-checks every animated element on the page.
- **A live algorithm, not a mock.** The matcher runs the extension's own scoring
  (`src/shared/match.ts`) in the browser, with weights the builder reads out of match.ts and hands
  over in a data attribute, so demo.js holds no numbers of its own. A Python port fills the no-JS
  table, and a test runs demo.js in Node against the Python port on edited inputs.
- **Real objects in real colours.** Pills, toasts and the Added red come from `src/content/ui.ts`;
  every label a scene draws is checked against the extension's code (`source.UI`), so a renamed
  button breaks the build.
- **A privacy page built from the manifest.** Every permission, host and storage key the code
  declares needs a plain reason in build.py, or the build stops, so the hosted policy can't fall
  behind the extension.
- Phone drawings with a taller row pitch (42 vs 34) so two-line rows never touch at phone size.
- The README links the site at the top, in each setup section and for the privacy policy, and a
  test checks it.

**DriveIQ** (this site, the current benchmark):
- The first site to run **the product's own TypeScript in the page**, lifted out at build time: the
  forecast behind the dashboard and the planner, the login check behind "Try to get in", and the
  address helper in the setup guide.
- **A car you can drive.** Hold the pedal and the odometer rolls, road signs for the next services
  come up through the windshield, the warning lamps light, and the cards below re-sort. Log a
  service and the lamp goes out. Mouse, touch, keyboard, a slider and a screen reader can all do it,
  and with motion off it moves in steps.
- **Day and night.** The world outside the windshield follows the theme, with headlights on in dark.
- **A road trip for navigation**: a car that moves down a road as the reader moves down the page,
  with a milepost for each question on a wide screen.
- **A planner** for the reader's own car, printable, and **a setup guide with ticks**.
- Pages for things to do (`/planner/`, `/setup/`) that can be found by search on their own.
