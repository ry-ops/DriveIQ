"""Inline SVG art for DriveIQ's site.

One car, one road. The hero is a windshield: a road that really moves (site/drive.js projects it the
way windshield() does here), with a sign for every service DriveIQ's forecast sees ahead. The
tutorials keep to the same world: a service interval is a stretch of road, the login is a pair of
toll gates, setup is a route with four stops. The car is the one in the repository's docs/hero.svg.

Everything drawn is true to the app: the words on buttons and pills are checked against its source
(source.UI), the numbers come from its code (source.facts()), and the car, the manual and the answer
are the made-up ones in the README's screenshots (site/demo.json). No car maker's name, badge or
artwork appears anywhere.

Motion rule, from the ry-ops family: every scene moves once, when it scrolls into view, then holds
still. One shared timeline per scene: every SMIL animation waits with begin="indefinite", site.js
starts them all at once, and the choreography lives in each animation's keyTimes. Each element's
base attributes are its final frame, so reduced motion, "Pause motion", no JavaScript, print and the
still render all show the finished picture. The tutorial scenes also carry their steps (STEPS), so
site.js can seek a scene to any step and light the step that's playing.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

import source as S

HERE = Path(__file__).parent
F = S.facts()
DEMO = S.demo()

# --- ry-ops mark and small icons (shared with every ry-ops site) ----------------------------------

RYOPS_PATH = re.search(r' d="([^"]+)"', (HERE / "ry-ops.svg").read_text()).group(1)
RYOPS_BOX = "0 0 163.493 180.469"


def ryops(cls: str = "mark", title: str = "") -> str:
    label = f'role="img" aria-label="{escape(title)}"' if title else 'aria-hidden="true"'
    return f'<svg class="{cls}" viewBox="{RYOPS_BOX}" {label} focusable="false"><path fill="currentColor" d="{RYOPS_PATH}"/></svg>'


SUN = (
    '<svg class="sun ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/>'
    '<path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>'
)
MOON = '<svg class="moon ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>'
STAR = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"/></svg>'
)
DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/></svg>'
PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 5.5v13l10-6.5z"/></svg>'
HEART = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 '
         '19 10c0 5.6-7 10-7 10z"/></svg>')

_OPA = re.compile(r'<(?!animate)(\w+)((?:\s[^<>]*?)?)(\s*)(?<!/)>(<animate begin="indefinite" attributeName="opacity" values="([^"]*)")')


def settle(body: str) -> str:
    """Give every element whose first child animates its opacity that animation's last value as its
    own opacity, so the markup at rest is the final frame (the motion rule), wherever it was built."""
    def fix(m: re.Match) -> str:
        tag, attrs, sp, anim, vals = m.groups()
        last = vals.split(";")[-1]
        attrs = re.sub(r'\sopacity="[^"]*"', "", attrs)
        return f'<{tag}{attrs} opacity="{last}"{sp}>{anim}'
    return _OPA.sub(fix, body)


def svg(w: float, h: float, cls: str, tid: str, title: str, desc: str, body: str) -> str:
    body = settle(body)
    return (
        f'<svg class="art {cls}" viewBox="0 0 {w:g} {h:g}" role="img" aria-labelledby="{tid}-t {tid}-d" '
        f'xmlns="http://www.w3.org/2000/svg"><title id="{tid}-t">{escape(title)}</title>'
        f'<desc id="{tid}-d">{escape(desc)}</desc>{body}</svg>'
    )


DEFS_INNER = (
    '<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    '<path d="M1 1.5L8.5 5L1 8.5" fill="none" stroke="context-stroke" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>'
    # A roadside pine, one unit tall at its foot (0 0), scaled by the projection.
    '<symbol id="pine" viewBox="-50 -200 100 200" overflow="visible"><path class="trunk" d="M-6 0V-34H6V0z"/>'
    '<path class="pine1" d="M0 -200L-34 -122H-20L-44 -74H-26L-50 -26H50L26 -74H44L20 -122H34z"/>'
    '<path class="pine2" d="M0 -200L34 -122H20L44 -74H26L50 -26H0z"/></symbol>'
)
DEFS = f'<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>{DEFS_INNER}</defs></svg>'


# --- One shared timeline -------------------------------------------------------------------------

def _k(t: float) -> str:
    return f"{min(max(t, 0), 1):.4f}".rstrip("0").rstrip(".") or "0"


def at(attr: str, frames: list[tuple[float, str]], dur: str, *, ease: bool = False, tag: str = "animate", extra: str = "") -> str:
    """A step on a scene's single timeline: frames are (time 0..1, value); the first frame is
    pinned at 0 and the last held to 1. Between frames it moves linearly, or eased with ease."""
    if frames[0][0] > 0:
        frames = [(0.0, frames[0][1])] + frames
    if frames[-1][0] < 1:
        frames = frames + [(1.0, frames[-1][1])]
    kt = ";".join(_k(t) for t, _ in frames)
    vals = ";".join(v for _, v in frames)
    n = len(frames) - 1
    mode = (f'calcMode="spline" keySplines="{";".join(["0.35 0 0.25 1"] * n)}"' if ease else 'calcMode="linear"')
    return (f'<{tag} begin="indefinite" attributeName="{attr}" values="{vals}" keyTimes="{kt}" '
            f'dur="{dur}" {mode} fill="freeze" {extra}/>')


def move(frames: list[tuple[float, float, float]], dur: str) -> str:
    """A translate on the timeline: (time, dx, dy); the last frame should be 0 0, the base."""
    return at("transform", [(t, f"{x:g} {y:g}") for t, x, y in frames], dur, ease=True,
              tag="animateTransform", extra='type="translate"')


def show(t: float, dur: str, *, fade: float = 0.012) -> str:
    """Hidden until t, then shown: the base (final) frame is opacity 1."""
    return at("opacity", [(0, "0"), (t, "0"), (t + fade, "1")], dur)


def hide(t: float, dur: str, *, fade: float = 0.012) -> str:
    """Shown until t, then gone: the base (final) frame is opacity 0."""
    return at("opacity", [(0, "1"), (t, "1"), (t + fade, "0")], dur)


def blink(t0: float, t1: float, dur: str, *, fade: float = 0.004) -> str:
    """Shown only between t0 and t1: the base (final) frame is opacity 0."""
    if t0 <= 0:
        return at("opacity", [(0, "1"), (t1, "1"), (t1 + fade, "0")], dur)
    return at("opacity", [(0, "0"), (t0, "0"), (t0 + fade, "1"), (t1, "1"), (t1 + fade, "0")], dur)


def rise(t: float, dur: str, dy: float = 10) -> str:
    """Fade in and settle up by dy at t."""
    return show(t, dur, fade=0.03) + move([(0, 0, dy), (t, 0, dy), (t + 0.04, 0, 0)], dur)


def draw(t0: float, t1: float, dur: str, length: float = 1000) -> str:
    """A stroke that draws itself between t0 and t1 (the path carries pathLength)."""
    return at("stroke-dashoffset", [(0, f"{length:g}"), (t0, f"{length:g}"), (t1, "0")], dur)


def ripple(x: float, y: float, t: float, dur: str, *, r0: float = 3, r1: float = 18, span: float = 0.07, cls: str = "ripple") -> str:
    """A click: a ring that grows and fades from t. Hidden in the final frame."""
    return (f'<circle class="{cls}" cx="{x:g}" cy="{y:g}" r="{r1:g}" opacity="0">'
            + at("r", [(0, f"{r0:g}"), (t, f"{r0:g}"), (t + span, f"{r1:g}")], dur)
            + at("opacity", [(0, "0"), (t, "0"), (t + 0.004, "1"), (t + span, "0")], dur)
            + "</circle>")


def pulse(d: str, t0: float, t1: float, dur: str, *, r: float = 5, cls: str = "pulse") -> str:
    """One dot that runs path d from t0 to t1, then goes."""
    return (f'<circle class="{cls}" r="{r:g}" opacity="0">{blink(t0, t1, dur)}'
            f'<animateMotion begin="indefinite" dur="{dur}" path="{d}" keyPoints="0;0;1;1" '
            f'keyTimes="0;{_k(t0)};{_k(t1)};1" calcMode="linear" fill="freeze"/></circle>')


def ticks(items: list[tuple[float, str, str]], y: float, x0: float, x1: float, dur: str) -> str:
    """A baseline of steps that light in turn: (time, value, label)."""
    n = len(items)
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    out = [f'<path class="tickline" d="M{x0:g} {y:g}H{x1:g}"/>',
           f'<path class="tickfill" d="M{x0:g} {y:g}H{x1:g}" pathLength="1000" stroke-dasharray="1000">'
           f'{draw(items[0][0], items[-1][0], dur)}</path>']
    for (t, val, label), x in zip(items, xs):
        anchor = "start" if x == x0 else "end" if x == x1 else "middle"
        out.append(
            f'<circle class="tickring" cx="{x:g}" cy="{y:g}" r="7"/>'
            f'<circle class="tickdot" cx="{x:g}" cy="{y:g}" r="4">{show(t, dur)}</circle>'
            f'<text class="tickval" x="{x:g}" y="{y - 16:g}" text-anchor="{anchor}">{show(t, dur)}{escape(val)}</text>'
            f'<text class="ticklabel" x="{x:g}" y="{y + 25:g}" text-anchor="{anchor}">{escape(label)}</text>')
    return "".join(out)


def mtext(x: float, y: float, cls: str, s: str, anim: str = "", anchor: str = "start") -> str:
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text class="{cls}" x="{x:g}" y="{y:g}"{a}>{anim}{escape(s)}</text>'


def _nb(s: str) -> str:
    """Keep a run's leading and trailing space when it sits beside another run."""
    return re.sub(r"^ | $", "\u00a0", s)


def rich(x: float, y: float, cls: str, parts: list[tuple[str, bool]], anchor: str = "start") -> str:
    """Text with bold runs, like the toasts' <strong>."""
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    spans = "".join(f'<tspan{" class=" + chr(34) + "b" + chr(34) if b else ""}>{escape(_nb(s))}</tspan>' for s, b in parts)
    return f'<text class="{cls}" x="{x:g}" y="{y:g}"{a} xml:space="preserve">{spans}</text>'


# --- Icons -----------------------------------------------------------------------------------------

# One warning lamp for each service on the schedule. A service the schedule gains without a lamp
# here gets the wrench.
LAMPS = {
    "oil_change": '<path d="M3 11h9l3-3h4M3 11v6h11l5-7M8 11V8h3M20.5 13.5c0 1.6-2.2 1.6-2.2 0 0-.9 1.1-2.3 1.1-2.3s1.1 1.4 1.1 2.3z"/>',
    "tire_rotation": '<circle cx="12" cy="12" r="4"/><path d="M4.5 9A8 8 0 0 1 19 8M19.5 4v4h-4M19.5 15A8 8 0 0 1 5 16M4.5 20v-4h4"/>',
    "cabin_filter": '<path d="M4 6h16v5H4zM7 6v5M10 6v5M13 6v5M16 6v5M8 15c1.4 0 1.4 4 0 4M12 15c1.4 0 1.4 4 0 4M16 15c1.4 0 1.4 4 0 4"/>',
    "wiper_blades": '<path d="M3 17C5 8 19 8 21 17zM12 17L7.5 10.5M5.5 12.5l4.5-3"/>',
    "air_filter": '<path d="M4 5h16l-6 7.5V19l-4-2v-4.5z"/>',
    "brake_fluid": '<circle cx="12" cy="12" r="6"/><path d="M4.2 6a9.5 9.5 0 0 0 0 12M19.8 6a9.5 9.5 0 0 1 0 12M12 8.8s2.2 2.5 2.2 4a2.2 2.2 0 0 1-4.4 0c0-1.5 2.2-4 2.2-4z"/>',
    "brake_pads_front": '<circle cx="12" cy="12" r="5.5"/><path d="M4 6a9.5 9.5 0 0 0 0 12M20 6a9.5 9.5 0 0 1 0 12M12 9.2v3.4M12 14.8v.1"/>',
    "brake_pads_rear": '<circle cx="12" cy="12" r="5.5"/><path d="M4 6a9.5 9.5 0 0 0 0 12M20 6a9.5 9.5 0 0 1 0 12M9.8 12h4.4"/>',
    "battery": '<path d="M3 8h18v11H3zM6 8V5.5h3V8M15 8V5.5h3V8M6.5 13.5h3.4M14.4 13.5h3.4M16.1 11.8v3.4"/>',
    "transmission_fluid": '<circle cx="12" cy="12" r="6"/><path d="M12 3.5V6M12 18v2.500M3.500 12H6M18 12h2.500M6 6l1.700 1.700M16.300 16.300L18 18M18 6l-1.700 1.700M7.700 16.300L6 18M12 9.500v3M12 14.500v.1"/>',
    "coolant": '<path d="M12 14V4.500M12 6h3M12 9h3M4 15c1.300-1.200 2.700-1.200 4 0s2.700 1.200 4 0 2.700-1.200 4 0 2.700 1.200 4 0M4 19c1.300-1.200 2.700-1.200 4 0s2.700 1.200 4 0 2.700-1.200 4 0 2.700 1.200 4 0"/>',
    "spark_plugs": '<path d="M10 3h4v5h-4zM8.500 8h7v4h-7zM10 12v5h4v-5M12 17v1.500M9.500 20.500h5.500v-3"/>',
    "drive_belt": '<circle cx="7.500" cy="15" r="3.500"/><circle cx="17" cy="8" r="2.500"/><path d="M5.200 12.300L15.200 6.200M9.200 18.100L19.300 9.300"/>',
}
WRENCH = '<path d="M14.700 6.300a1 1 0 0 0 0 1.400l1.600 1.600a1 1 0 0 0 1.400 0l3.200-3.200a5.500 5.500 0 0 1-7.300 7.300L7 20a2.100 2.100 0 0 1-3-3l6.600-6.600a5.500 5.500 0 0 1 7.300-7.300z"/>'


def lamp(kind: str) -> str:
    return f'<svg class="lampico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{LAMPS.get(kind, WRENCH)}</svg>'


_ICON = {
    "next": '<path d="M5 12a7 7 0 0 1 14 0v4l2 3H3l2-3z"/><path class="a" d="M10 21.500h4"/>',
    "history": '<path d="M5 3h11l3 3v15H5zM16 3v3h3"/><path class="a" d="M8 11h8M8 14.500h8M8 18h5"/>',
    "aiana": '<path d="M4 5h16v11H10l-5 4v-4H4z"/><path class="a" d="M12 7.500l.9 2.100 2.100.9-2.100.9-.9 2.100-.9-2.100-2.100-.9 2.100-.9z"/>',
    "schedule": '<path d="M4 5.500h16V20H4zM4 10h16M8 3v4M16 3v4"/><path class="a" d="M8.500 15l2.200 2.200L15.500 12.800"/>',
    "recalls": '<path d="M12 4L3 20h18z"/><path class="a" d="M12 10v4.500M12 17v.2"/>',
}


def icon(name: str) -> str:
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{_ICON[name]}</svg>'


CAR_D, CAR_WHEELS = S.car_paths()
CAR_D = CAR_D.replace("v30 Z", "v10 Z")      # filled in, its sill has to be level


def car(x: float, y: float, w: float, cls: str = "carred", *, spin: str = "", flip: bool = False) -> str:
    """The repository's own car (docs/hero.svg), standing on y with its tail at x."""
    k = w / 240
    wheels = "".join(
        f'<g transform="translate({cx:g} {cy:g})"><circle class="tyre" r="{r:g}"/><g>{spin}<path class="spoke" d="M{-r * .5:g} 0H{r * .5:g}M0 {-r * .5:g}V{r * .5:g}"/></g></g>'
        for cx, cy, r in CAR_WHEELS)
    t = f"translate({x + 250 * k:g} {y - 147 * k:g}) scale({-k:g} {k:g})" if flip else f"translate({x - 10 * k:g} {y - 147 * k:g}) scale({k:g})"
    return (f'<g class="{cls}" transform="{t}"><path class="body" d="{CAR_D}"/>'
            f'<path class="glass" d="M42 82L62 52H98V82zM108 82V52H142L166 82z"/><path class="lightf" d="M236 98h14v12h-14z"/>{wheels}</g>')


def logo() -> str:
    """The header's mark: the same car, in the page's accent."""
    ws = "".join(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}"/>' for cx, cy, r in CAR_WHEELS)
    return f'<svg class="logo" viewBox="0 30 260 125" aria-hidden="true" focusable="false"><path d="{CAR_D}"/>{ws}</svg>'


# --- The windshield (drive.js redraws the road, trees and signs with this same projection) --------

HORIZON, DEPTH, CX = 205, 215, 600    # a point on the road at distance z is drawn at y = HORIZON + DEPTH / z
MILES_PER_Z = 180                     # how many miles off a sign is, for each unit of distance
SIGN_X, SIGN_W = 690, 360             # where a sign stands beside the road, and its size, at distance 1
DASH, GAP, LANE = 0.7, 1.6, 9


def _dash(z0: float, z1: float) -> str:
    y0, y1 = HORIZON + DEPTH / z0, HORIZON + DEPTH / z1
    return f"M{CX - LANE / z0:.1f} {y0:.1f}L{CX + LANE / z0:.1f} {y0:.1f}L{CX + LANE / z1:.1f} {y1:.1f}L{CX - LANE / z1:.1f} {y1:.1f}z"


def road_dashes(p: float = 0) -> str:
    return "".join(_dash(max(.9, i * GAP - p % GAP + .9), i * GAP - p % GAP + .9 + DASH) for i in range(16)
                   if i * GAP - p % GAP + .9 + DASH > .95)


def road_trees(p: float = 0) -> str:
    out = []
    for i in range(15, -1, -1):
        n = i + int(p // GAP)
        z = i * GAP - p % GAP + 1.3
        for side in (-1, 1):
            j = (n * 7 + (3 if side > 0 else 0)) % 5
            x = CX + side * (900 + j * 130) / z
            h = (250 + (n * 37 + side * 11) % 90) / z
            out.append(f'<use href="#pine" x="{x - h / 4:.1f}" y="{HORIZON + DEPTH / z - h:.1f}" width="{h / 2:.1f}" height="{h:.1f}"/>')
    return "".join(out)


def road_signs(ahead: list[tuple[int, list[str]]]) -> str:
    """A road sign for each mileage where something's due: (miles away, the lines on it)."""
    out = []
    for miles, lines in sorted(ahead, key=lambda a: -a[0]):
        z = 1.15 + miles / MILES_PER_Z
        if z > 26:
            continue
        k = 1 / z
        out.append(f'<g transform="translate({CX + SIGN_X * k:.1f} {HORIZON + DEPTH * k:.1f}) scale({k:.4f})">{sign_face(lines)}</g>')
    return "".join(out)


def sign_face(lines: list[str]) -> str:
    h = 34 + 46 * len(lines)
    top = -150 - h
    text = "".join(f'<text x="0" y="{top + 54 + 46 * i:g}" text-anchor="middle" class="{"signmi" if i == len(lines) - 1 else "signtx"}">{escape(t)}</text>'
                   for i, t in enumerate(lines))
    return (f'<path class="post" d="M-120 0V{top + 20:g}M120 0V{top + 20:g}"/>'
            f'<rect class="signb" x="{-SIGN_W / 2:g}" y="{top:g}" width="{SIGN_W:g}" height="{h:g}" rx="14"/>'
            f'<rect class="signl" x="{-SIGN_W / 2 + 9:g}" y="{top + 9:g}" width="{SIGN_W - 18:g}" height="{h - 18:g}" rx="8"/>{text}')


def signs_ahead(items: list[dict], miles: int) -> list[tuple[int, list[str]]]:
    by: dict[int, list[str]] = {}
    for u in items:
        due = u["dueMileage"]
        if due is not None and due > miles:
            by.setdefault(due, []).append(u["name"])
    return [(due - miles, names[:2] + [f"{due:,} mi"]) for due, names in sorted(by.items())]


WIND_DESC = ("The view through a windshield: a two-lane road runs to a lake and low hills between pines. Road signs show the "
             "next services due on the made-up demo car, the nearest reading Oil & Filter Change, Tire Rotation, 38,700 mi.")


def windshield() -> str:
    d = DEMO
    ahead = signs_ahead(S.engine()["upcoming"], d["miles"])
    stars = "".join(f'<circle cx="{(i * 197 + 60) % 1200}" cy="{(i * 71) % 130 + 10}" r="{1 + i % 3 * .5:g}"/>' for i in range(46))
    return (
        '<svg class="art wind" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMid slice" role="img" aria-labelledby="wind-t wind-d" xmlns="http://www.w3.org/2000/svg">'
        f'<title id="wind-t">The road ahead</title><desc id="wind-d">{escape(WIND_DESC)}</desc>'
        '<defs><linearGradient id="w-sky" x1="0" y1="0" x2="0" y2="1"><stop class="sky1" offset="0"/><stop class="sky2" offset="1"/></linearGradient>'
        '<linearGradient id="w-beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#fff3c4" stop-opacity=".34"/><stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="w-hood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b9099"/><stop offset="1" stop-color="#4c515a"/></linearGradient></defs>'
        f'<rect fill="url(#w-sky)" width="1200" height="{HORIZON + 6}"/>'
        f'<g class="stars">{stars}</g><circle class="sun" cx="890" cy="92" r="34"/>'
        f'<path class="hill1" d="M0 178C120 140 210 150 320 170S520 128 640 160 860 132 960 158 1120 146 1200 168V{HORIZON + 4}H0z"/>'
        f'<path class="lake" d="M0 {HORIZON - 16}H1200V{HORIZON + 4}H0z"/><path class="glint" d="M760 {HORIZON - 8}h70M850 {HORIZON - 3}h110M700 {HORIZON - 2}h60"/>'
        f'<path class="hill2" d="M0 {HORIZON - 26}C90 {HORIZON - 40} 190 {HORIZON - 30} 300 {HORIZON - 12}S470 {HORIZON} 540 {HORIZON + 2}H0zM1200 {HORIZON - 22}C1100 {HORIZON - 36} 1000 {HORIZON - 24} 900 {HORIZON - 10}S720 {HORIZON + 1} 660 {HORIZON + 2}H1200z"/>'
        f'<rect class="grass" y="{HORIZON}" width="1200" height="{420 - HORIZON}"/>'
        f'<path class="tar" d="M{CX - 2} {HORIZON}h4L{CX + 575} 420H{CX - 575}z"/>'
        f'<path class="edge" d="M{CX - 1.6} {HORIZON}L{CX - 540} 420h18L{CX - 1.2} {HORIZON}zM{CX + 1.6} {HORIZON}L{CX + 540} 420h-18L{CX + 1.2} {HORIZON}z"/>'
        f'<path class="beam" fill="url(#w-beam)" d="M{CX - 40} {HORIZON + 26}h80L{CX + 420} 420H{CX - 420}z"/>'
        f'<path class="dashes" data-dashes="" d="{road_dashes()}"/>'
        f'<g data-trees="">{road_trees()}</g><g data-signs="">{road_signs(ahead)}</g>'
        '<path fill="url(#w-hood)" d="M120 420C260 392 420 380 600 380S940 392 1080 420z"/><path class="crease" d="M330 398C420 388 510 384 600 384S780 388 870 398"/>'
        "</svg>"
    )


# --- The dials -------------------------------------------------------------------------------------

def dial(cls: str, label: str, value: str, frac: float, marks: list[str], unit: str = "") -> str:
    """A round gauge from 7 to 5 o'clock. drive.js turns the needle with --turn."""
    import math

    def pt(a: float, r: float) -> tuple[float, float]:
        t = math.radians(a)
        return 100 + r * math.sin(t), 100 - r * math.cos(t)

    ticks_ = []
    for i in range(21):
        a = -130 + 13 * i
        (x0, y0), (x1, y1) = pt(a, 84), pt(a, 72 if i % 5 == 0 else 78)
        ticks_.append(f'<path class="{"tk5" if i % 5 == 0 else "tk"}" d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}"/>')
    nums = "".join(f'<text class="dn" x="{pt(-130 + 65 * i, 58)[0]:.1f}" y="{pt(-130 + 65 * i, 58)[1] + 5:.1f}" text-anchor="middle">{escape(m)}</text>'
                   for i, m in enumerate(marks))
    return (f'<div class="dial {cls}"><svg viewBox="0 0 200 176" aria-hidden="true" focusable="false"><circle class="rim" cx="100" cy="100" r="92"/>'
            f'{"".join(ticks_)}{nums}<g class="needle" data-needle="" style="transform:rotate({-130 + 260 * frac:.1f}deg)"><path d="M97 108L100 26L103 108z"/><circle cx="100" cy="100" r="8"/></g></svg>'
            f'<p><b data-value>{escape(value)}</b>{f" <i>{escape(unit)}</i>" if unit else ""}<span>{escape(label)}</span></p></div>')


# --- Shared pieces for the scenes -------------------------------------------------------------------

def panel(x: float, y: float, w: float, h: float, cls: str = "panel", rx: float = 14) -> str:
    return f'<rect class="{cls}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}"/>'


def status(x: float, y: float, states: list[tuple[float, str, str]], dur: str, *, w: float, h: float = 30, anchor: str = "start") -> str:
    """The app's status pill. states are (time, label, kind): ok, soon or over. The last one is the base frame."""
    x0 = x - w / 2 if anchor == "middle" else x
    out = []
    for i, (t, label, kind) in enumerate(states):
        t_end = states[i + 1][0] if i + 1 < len(states) else None
        anim = (show(t, dur, fade=.006) if t > 0 else "") if t_end is None else blink(t, t_end, dur)
        out.append(f'<g class="st-{kind}">{anim}<rect x="{x0:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{h / 2:g}"/>'
                   f'<text x="{x0 + w / 2:g}" y="{y + h / 2 + 5:g}" text-anchor="middle">{escape(label)}</text></g>')
    return "".join(out)


def tick(x: float, y: float, r: float = 9, anim: str = "") -> str:
    return (f'<g class="tickok">{anim}<circle cx="{x:g}" cy="{y:g}" r="{r:g}"/>'
            f'<path d="M{x - r * .45:g} {y:g}l{r * .35:g} {r * .35:g} {r * .6:g} {-r * .7:g}"/></g>')


def sheet(x: float, y: float, w: float, h: float, head: str = "", *, lines: int = 5, cls: str = "sheet", num: str = "") -> str:
    """A page of the demo manual."""
    s = f'<rect class="{cls}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="4"/>'
    top = y + 14
    if head:
        s += f'<text class="sheeth" x="{x + 9:g}" y="{y + 19:g}">{escape(head)}</text><path class="sheetr" d="M{x + 9:g} {y + 25:g}H{x + w - 9:g}"/>'
        top = y + 36
    gap = min(11.0, (h - (top - y) - 16) / max(1, lines))
    for i in range(lines):
        s += f'<path class="sheetl" d="M{x + 9:g} {top + i * gap:g}h{(w - 18) * (.95 - (i * 37 % 40) / 100):.1f}"/>'
    if num:
        s += f'<text class="sheetn" x="{x + w - 8:g}" y="{y + h - 7:g}" text-anchor="end">{escape(num)}</text>'
    return s


def wrap(s: str, n: int) -> list[str]:
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + len(w) + 1 > n:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + [cur]


# Each tutorial's steps: how long the scene runs, and when each step starts (0..1) with its words.
STEPS: dict[str, tuple[float, list[tuple[float, str]]]] = {
    "forecast": (13, [
        (0, "You log an oil change at 40,000 miles."),
        (.17, "Every 5,000 miles or 6 months, says the schedule, so the next one is due at 45,000."),
        (.42, f"With {F['due_soon']:,} miles to go, the card turns amber: Due soon."),
        (.6, "At 45,000 miles, or when the six months are up, it turns red: Overdue."),
        (.8, "Log the service, and the count starts again from there."),
    ]),
    "ask": (14, [
        (0, "Ask in plain words."),
        (.14, f"It looks through every page you've uploaded and keeps the best matches, {F['matches']} at most."),
        (.42, "It adds what DriveIQ already knows about your car, from your own records."),
        (.58, "Claude writes the answer from those."),
        (.82, "The answer names the page, and the page is right there to open."),
    ]),
    "upload": (14, [
        (0, "Pick your owner's manual, as a PDF, in Settings."),
        (.14, "Your browser reads it, page by page. The PDF itself isn't sent anywhere."),
        (.36, f"The words go up in pieces of about {F['chunk']:,} characters, each marked with its page number."),
        (.62, "Then a picture of every page, so Aiana can show you the one it used."),
        (.88, "Done. Ask away."),
    ]),
    "lock": (13, [
        (0, "A stranger stops at the first gate. Cloudflare Access wants a sign-in."),
        (.24, "You sign in there, and Access stamps your request with a signed token."),
        (.46, "DriveIQ checks that token itself before it opens your records."),
        (.7, "Even if the first gate were left open by mistake, a forged token stops at the second."),
    ]),
}


def _dur(name: str) -> str:
    return f"{STEPS[name][0]:g}s"


# --- Tutorial: the forecast is a stretch of road ----------------------------------------------------

FORECAST_DESC = ("A car drives a stretch of road marked from 40,000 to 45,000 miles. An oil change was logged at 40,000. The pill above "
                 "the car reads 5,000 mi left, turns amber, Due soon, at 44,000, and red, Overdue, past 45,000. Then a new oil change is "
                 "logged at 45,200 miles and the pill is green again, 5,000 mi left.")


def forecast_scene(*, narrow: bool = False) -> str:
    dur = _dur("forecast")
    W, H = (420, 484) if narrow else (860, 446)
    x0, x1 = (34, 330) if narrow else (70, 690)      # 40,000 and 45,000 miles
    y = 356 if narrow else 330
    mi = lambda m: x0 + (x1 - x0) * (m - 40000) / 5000
    cw = 74 if narrow else 118
    end = mi(45200)
    xs = [(0, 40000), (.2, 40000), (.42, 44000), (.5, 44000), (.62, 45200), (1, 45200)]
    spin = at("transform", [(t, f"{(m - 40000) * .9:g}") for t, m in xs], dur, tag="animateTransform", extra='type="rotate"', ease=True)
    p = "fcn" if narrow else "fc"
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']
    # the hills, the road and its three stretches
    b.append(f'<path class="far" d="M0 {y - 60}C{W * .15:g} {y - 100} {W * .25:g} {y - 90} {W * .4:g} {y - 70}S{W * .7:g} {y - 116} {W} {y - 74}V{y - 14}H0z"/>')
    b.append(f'<rect class="tar2" y="{y - 14:g}" width="{W}" height="56"/><path class="lanes" d="M0 {y + 16:g}H{W}"/>')
    b.append(f'<path class="z-ok" d="M{mi(40000):g} {y + 54:g}H{mi(44000):g}"/><path class="z-soon" d="M{mi(44000):g} {y + 54:g}H{mi(45000):g}"/><path class="z-over" d="M{mi(45000):g} {y + 54:g}H{W}"/>')
    for m in ((40000, 44000, 45000) if narrow else (40000, 41000, 42000, 43000, 44000, 45000)):
        major = m in (40000, 44000, 45000)
        lab = f"{m:,}" if not (narrow and m == 44000) else "44,000"
        b.append(f'<path class="mpost" d="M{mi(m):g} {y + 46:g}v{16 if major else 10}"/>')
        if major or not narrow:
            dy = 84 if not (narrow and m == 45000) else 104
            b.append(mtext(mi(m), y + dy, "mlab b" if major else "mlab", lab, anchor="middle"))
    # the car, and the pill that rides above it
    drive = move([(t, mi(m) - end, 0) for t, m in xs], dur)
    pill_w = 132 if narrow else 142
    nudge = -28 if narrow else 0
    b.append(f'<g>{drive}{car(end - cw * .5, y + 14, cw, spin=spin)}'
             + status(end + nudge, y - 14 - cw * .55 - 40, [(0, "5,000 mi left", "ok"), (.42, "Due soon", "soon"), (.6, "Overdue", "over"), (.84, "5,000 mi left", "ok")],
                      dur, w=pill_w, anchor="middle")
             + "</g>")
    # the log book
    lx, ly, lw = (24, 24, 372) if narrow else (40, 34, 420)
    b.append(panel(lx, ly, lw, 128 if not narrow else 132))
    b.append(mtext(lx + 18, ly + 28, "eyeb", "SERVICE HISTORY"))
    b.append(f'<g>{rise(.03, dur)}{mtext(lx + 18, ly + 60, "row b", "Oil & Filter Change")}{mtext(lx + lw - 18, ly + 60, "row num", "40,000 mi", anchor="end")}</g>')
    b.append(f'<path class="hair" d="M{lx + 18} {ly + 76}h{lw - 36}"/>')
    b.append(f'<g>{rise(.82, dur)}{mtext(lx + 18, ly + 104, "row b", "Oil & Filter Change")}{mtext(lx + lw - 46, ly + 104, "row num", "45,200 mi", anchor="end")}{tick(lx + lw - 26, ly + 99)}</g>')
    # the schedule line, whichever comes first
    sx, sy, sw = (24, 170, 372) if narrow else (490, 34, 330)
    b.append(f'<g>{rise(.18, dur)}{panel(sx, sy, sw, 78 if narrow else 128)}')
    if narrow:
        b.append(mtext(sx + 18, sy + 28, "eyeb", "YOUR SCHEDULE") + mtext(sx + 18, sy + 57, "row", "Every 5,000 miles or 6 months"))
    else:
        b.append(mtext(sx + 18, sy + 28, "eyeb", "YOUR SCHEDULE") + mtext(sx + 18, sy + 60, "row b", "Every 5,000 miles or 6 months")
                 + mtext(sx + 18, sy + 84, "row dim", "Whichever comes first.") + mtext(sx + 18, sy + 108, "row dim", "You match it to your manual."))
    b.append("</g>")
    if not narrow:
        b.append(f'<g>{blink(.61, .8, dur)}{mtext(end - 82, y - 14 - cw * .55 - 20, "row over", "Time to book it", anchor="end")}</g>')
    return svg(W, H, "narrow" if narrow else "wide", p, "A service interval is a stretch of road", FORECAST_DESC, "".join(b))


# --- Tutorial: asking Aiana -------------------------------------------------------------------------

ASK_DESC = ("In the Aiana chat someone asks: How much oil does the engine take? The six pages of the demo owner's manual light up in turn and "
            "page 3, Engine oil, is the best match. The car's own records join in: service history, schedule, reminders, recalls and specs. Claude "
            "writes the answer, 4.8 quarts with the oil filter, and it cites Owner's Manual p.3 with the page beside it.")


def ask_scene(*, narrow: bool = False) -> str:
    dur = _dur("ask")
    m = DEMO["manual"]
    W, H = (420, 792) if narrow else (860, 536)
    p = "askn" if narrow else "ask"
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']
    # the chat
    cx, cy, cw, ch = (16, 16, 388, 330) if narrow else (24, 24, 392, 488)
    b.append(f'<rect class="appw" x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="14"/><path class="appbar" d="M{cx} {cy + 50}V{cy + 14}a14 14 0 0 1 14 -14H{cx + cw - 14}a14 14 0 0 1 14 14V{cy + 50}z"/>')
    b.append(f'<path class="spark" d="M{cx + 28} {cy + 15}l2.600 7.400 7.400 2.600-7.400 2.600-2.600 7.400-2.600-7.400-7.400-2.600 7.400-2.600z"/>{mtext(cx + 48, cy + 31, "apph", "Aiana")}')
    q = m["question"]
    b.append(f'<g>{rise(.02, dur)}<rect class="bubble" x="{cx + cw - 300}" y="{cy + 68}" width="284" height="40" rx="10"/>{mtext(cx + cw - 286, cy + 93, "bubt", q)}</g>')
    ay = cy + 126
    lines = [ln for s in m["answer"] for ln in wrap(s, 41)]
    ah = 24 * len(lines) + (84 if narrow else 214)
    b.append(f'<g>{show(.58, dur)}<rect class="reply" x="{cx + 16}" y="{ay}" width="{cw - 32}" height="{ah}" rx="10"/></g>')
    dots = "".join(f'<circle class="dot" cx="{cx + 36 + 14 * i}" cy="{ay + 20}" r="4"/>' for i in range(3))
    b.append(f'<g>{blink(.1, .58, dur)}{dots}</g>')
    for i, ln in enumerate(lines):
        b.append(f'<g>{show(.61 + i * .032, dur, fade=.02)}{mtext(cx + 32, ay + 30 + 24 * i, "rept", ln)}</g>')
    ry = ay + 24 * len(lines) + 34
    b.append(f'<g>{rise(.83, dur, 6)}{mtext(cx + 32, ry, "cite", "(" + m["cite"] + ")")}</g>')
    if narrow:
        b.append(f'<g>{rise(.86, dur)}{sheet(cx + cw - 110, ry - 18, 78, 66, "", lines=3, cls="sheet hit", num="3")}</g>')
    else:
        b.append(f'<g>{rise(.86, dur)}{sheet(cx + 32, ry + 14, 112, 138, "Engine oil", lines=7, cls="sheet hit", num="3")}'
                 f'{mtext(cx + 160, ry + 40, "rept b", "Owner’s Manual")}{mtext(cx + 160, ry + 62, "rept dimt", "Page 3")}</g>')
    # the manual
    if narrow:
        gx, gy, pw, ph, gap = 24, 392, 116, 84, 12
        b.append(mtext(24, 376, "eyeb", "YOUR DOCUMENTS"))
    else:
        gx, gy, pw, ph, gap = 452, 60, 116, 118, 14
        b.append(mtext(452, 42, "eyeb", "YOUR DOCUMENTS"))
    for i, name in enumerate(m["pages"]):
        x, y = gx + (i % 3) * (pw + gap), gy + (i // 3) * (ph + gap)
        hit = i == 2
        short = {"Maintenance schedule": "Schedule", "Climate control": "Climate"}.get(name, name)
        b.append(sheet(x, y, pw, ph, short, lines=4 if narrow else 6, num=str(i + 1)))
        t = .15 + i * .035
        b.append(f'<g>{blink(t, t + .035, dur)}<rect class="scan" x="{x - 3}" y="{y - 3}" width="{pw + 6}" height="{ph + 6}" rx="6"/></g>')
        if hit:
            b.append(f'<g>{show(.37, dur)}<rect class="best" x="{x - 4}" y="{y - 4}" width="{pw + 8}" height="{ph + 8}" rx="7"/>'
                     f'<rect class="bestl" x="{x + pw / 2 - 40:g}" y="{y + ph - 12:g}" width="80" height="22" rx="11"/>{mtext(x + pw / 2, y + ph + 3.500, "bestt", "best match", anchor="middle")}</g>')
    # what DriveIQ knows
    ky = gy + 2 * ph + gap + (44 if narrow else 48)
    b.append(mtext(gx, ky, "eyeb", "WHAT DRIVEIQ KNOWS"))
    chips = [("service history", 118), ("schedule", 84), ("reminders", 90), ("recalls", 70), ("your specs", 92)]
    x, y = gx, ky + 14
    for i, (c, w) in enumerate(chips):
        if x + w > W - 20:
            x, y = gx, y + 36
        b.append(f'<g>{show(.43 + i * .022, dur)}<rect class="chipr" x="{x}" y="{y}" width="{w}" height="28" rx="14"/>{mtext(x + w / 2, y + 19, "chipt", c, anchor="middle")}</g>')
        x += w + 8
    # Claude
    ly = y + (48 if narrow else 54)
    lw = 372 if narrow else 376
    b.append(panel(gx, ly, lw, 58, "claude"))
    b.append(mtext(gx + 18, ly + 25, "row b", "Claude") + mtext(gx + 18, ly + 45, "row small dim", "through your own AI Gateway"))
    b.append(f'<g>{blink(.55, .8, dur)}<rect class="scan" x="{gx - 3}" y="{ly - 3}" width="{lw + 6}" height="64" rx="16"/></g>')
    if narrow:
        b.append(pulse(f"M210 {cy + 108}V376", .06, .14, dur) + pulse(f"M300 {ly}V346", .56, .62, dur))
    else:
        b.append(pulse(f"M{cx + cw} {cy + 88}H{gx - 8}", .06, .14, dur) + pulse(f"M{gx} {ly + 28}H{cx + cw - 20}", .56, .62, dur))
        b.append(pulse(f"M{gx + lw / 2:g} {gy + 2 * ph + gap}V{ly}", .48, .56, dur))
    return svg(W, H, "narrow" if narrow else "wide", p, "Aiana answers from the owner's manual and cites the page", ASK_DESC, "".join(b))


# --- Tutorial: adding a manual ----------------------------------------------------------------------

UPLOAD_DESC = ("The demo owner's manual, a PDF, stays on the left, in your browser. Its text crosses to your Cloudflare account in pieces marked with "
               "page numbers, then a picture of each page follows, while the progress bar reads Reading pages, Indexing text and Rendering page "
               "images. At the end it says: Indexed, you can ask Aiana about it now.")


def upload_scene(*, narrow: bool = False) -> str:
    dur = _dur("upload")
    ph = F["phases"]
    W, H = (420, 700) if narrow else (860, 500)
    p = "upn" if narrow else "up"
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']
    if narrow:
        A, C = (16, 16, 388, 268), (16, 324, 388, 268)
    else:
        A, C = (24, 24, 372, 370), (464, 24, 372, 370)
    for (x, y, w, h), label, cls in ((A, "YOUR BROWSER", "zone"), (C, "YOUR CLOUDFLARE ACCOUNT", "zone cf")):
        b.append(panel(x, y, w, h, cls, 18) + mtext(x + 20, y + 30, "eyeb", label))
    # the PDF
    ax, ay = A[0], A[1]
    sx, sy, sw, sh = (ax + 26, ay + 56, 118, 150) if narrow else (ax + 34, ay + 66, 168, 214)
    b.append(f'<g>{rise(.03, dur, 24)}'
             + sheet(sx + 14, sy + 12, sw, sh, "", lines=0) + sheet(sx + 7, sy + 6, sw, sh, "", lines=0)
             + sheet(sx, sy, sw, sh, "Demo Motors", lines=8 if narrow else 12)
             + f'<rect class="pdfl" x="{sx + 10}" y="{sy + sh - 34}" width="46" height="22" rx="5"/>{mtext(sx + 33, sy + sh - 18, "pdft", "PDF", anchor="middle")}</g>')
    b.append(f'<g>{blink(.15, .36, dur)}<g>{move([(0, 0, 0), (.15, 0, 0), (.2, 0, sh - 20), (.255, 0, 0), (.31, 0, sh - 20), (.36, 0, 0), (1, 0, 0)], dur)}<path class="scanl" d="M{sx - 6} {sy + 10}h{sw + 12}"/></g></g>')
    note = ["The PDF", "stays here."]
    nx = sx + sw + (40 if narrow else 36)
    for i, ln in enumerate(note):
        b.append(f'<g>{show(.2, dur)}{mtext(nx, sy + (60 if narrow else 90) + i * 24, "row b" if i else "row b", ln)}</g>')
    b.append(tick(nx + 9, sy + (112 if narrow else 142), 9, show(.2, dur)))
    # where the pieces land
    bx, by = C[0] + 20, C[1] + 50
    rows = [(by, "What it says", "searchable, with its page number"), (by + (108 if narrow else 158), "What it looks like", "a picture of every page")]
    for ry, t1, t2 in rows:
        b.append(mtext(bx, ry + 12, "row b", t1) + mtext(bx, ry + 32, "row small dim", t2))
    src = (sx + sw / 2, sy + sh / 2)
    for i in range(4):
        w, h = 78, 34
        tx, ty = bx + i * (w + 8), rows[0][0] + 46
        t = .37 + i * .055
        go = move([(0, src[0] - tx - w / 2, src[1] - ty - h / 2), (t, src[0] - tx - w / 2, src[1] - ty - h / 2), (t + .07, 0, 0)], dur)
        b.append(f'<g>{show(t, dur)}<g>{go}<rect class="piece" x="{tx}" y="{ty}" width="{w}" height="{h}" rx="8"/>{mtext(tx + w / 2, ty + 22, "piecet", f"p.{i + 1}", anchor="middle")}</g></g>')
    for i in range(4):
        w, h = (56, 50) if narrow else (72, 92)
        tx, ty = bx + i * (78 + 8), rows[1][0] + 46
        t = .63 + i * .055
        go = move([(0, src[0] - tx - w / 2, src[1] - ty - h / 2), (t, src[0] - tx - w / 2, src[1] - ty - h / 2), (t + .07, 0, 0)], dur)
        b.append(f'<g>{show(t, dur)}<g>{go}{sheet(tx, ty, w, h, "", lines=3 if narrow else 6, num=str(i + 1))}</g></g>')
    # the app's progress bar, in its own words
    px, py, pw = (16, 612, 388) if narrow else (24, 414, 812)
    b.append(panel(px, py, pw, 70 if narrow else 66))
    stages = [(.0, "Pick a PDF, then Upload"), (.15, ph["parsing"]), (.37, ph["indexing-text"]), (.63, ph["rendering-images"]), (.88, "Indexed — you can ask Aiana about it now.")]
    for i, (t, s) in enumerate(stages):
        last = i == len(stages) - 1
        b.append(f'<g>{show(t, dur) if last else blink(t, stages[i + 1][0], dur)}{mtext(px + 20, py + 27, "row b" if not narrow else "row b s15", s)}</g>')
    b.append(tick(px + pw - 28, py + 22, 10, show(.88, dur)))
    bw = pw - 40
    b.append(f'<rect class="bar0" x="{px + 20}" y="{py + 42}" width="{bw}" height="8" rx="4"/><rect class="bar1" x="{px + 20}" y="{py + 42}" width="{bw}" height="8" rx="4">'
             + at("width", [(0, "0"), (.15, "0"), (.36, f"{bw * .2:g}"), (.6, f"{bw * .55:g}"), (.86, f"{bw:g}")], dur) + "</rect>")
    return svg(W, H, "narrow" if narrow else "wide", p, "Adding an owner's manual", UPLOAD_DESC, "".join(b))


# --- Tutorial: the two gates ------------------------------------------------------------------------

LOCK_DESC = ("A toll road with two gates, Cloudflare Access and DriveIQ, and three cars. A stranger's car stops at the first gate. Yours signs in "
             "there, gets a signed token, is checked again at the second gate and drives on to your records. Then the first gate is left up by mistake, and "
             "a car with a forged token still stops at the second.")


def lock_scene(*, narrow: bool = False) -> str:
    dur = _dur("lock")
    W, H = (420, 520) if narrow else (860, 480)
    p = "lockn" if narrow else "lock"
    top, lane = (112, 104) if narrow else (110, 100)
    g1, g2, dest = (150, 280, 340) if narrow else (270, 500, 610)
    cw = 62 if narrow else 96
    ys = [top + lane * (i + .5) + (8 if narrow else 26) for i in range(3)]       # where each car's wheels stand
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/><rect class="tar2" y="{top}" width="{W}" height="{lane * 3}"/>']
    b.append(f'<path class="lanes" d="M0 {top + lane}H{W}M0 {top + lane * 2}H{W}"/>')
    # your records, past both gates
    b.append(f'<rect class="recs" x="{dest}" y="{top}" width="{W - dest}" height="{lane * 3}"/>')
    names = ["History", "Manuals", "Reminders"]
    if not narrow:
        for i, n in enumerate(names):
            b.append(panel(dest + 124, top + 18 + i * 92, 108, 78, "panel", 8) + mtext(dest + 178, top + 63 + i * 92, "row b", n, anchor="middle"))
    b.append(mtext(W - 14 if narrow else dest + 125, top - 16, "row b" if not narrow else "row b s15", "Your records" if not narrow else "Records", anchor="end" if narrow else "middle"))
    # the cars: stranger, you, forger
    def drives(i: int, path: list[tuple[float, float]], cls: str, label: str, lcls: str) -> str:
        endx = path[-1][1]
        turns = at("transform", [(t, f"{(x - path[0][1]) * 3:g}") for t, x in path], dur, tag="animateTransform", extra='type="rotate"', ease=True)
        body = car(endx, ys[i], cw, cls, spin=turns)
        lw = 8.4 * len(label) + 16
        ly = ys[i] - cw * .46 - 26
        lx = endx + cw / 2 - (10 if narrow and i != 1 else 0)
        lab = f'<rect class="cartag" x="{lx - lw / 2:g}" y="{ly:g}" width="{lw:g}" height="21" rx="5"/>' + mtext(lx, ly + 15.5, lcls, label, anchor="middle")
        return f'<g>{move([(t, x - endx, 0) for t, x in path], dur)}{body}{lab}</g>'

    stop1, stop2 = g1 - cw - (12 if narrow else 14), g2 - cw - (12 if narrow else 14)
    off = -cw - 40
    b.append(drives(0, [(0, off), (.02, off), (.14, stop1), (1, stop1)], "cargrey", "A stranger", "carl"))
    park = dest + (10 if narrow else 16)
    b.append(drives(1, [(0, off), (.24, off), (.32, stop1), (.4, stop1), (.5, stop2), (.58, stop2), (.68, park), (1, park)], "carred", "You", "carl"))
    b.append(drives(2, [(0, off), (.7, off), (.86, stop2), (1, stop2)], "carink", "A forger", "carl"))
    # the token Access hands you, which rides along with your car
    for i, t0, cls, path in ((1, .37, "tokok", [(.37, stop1), (.4, stop1), (.5, stop2), (.58, stop2), (.68, park), (1, park)]),
                             (2, .7, "tokbad", [(0, off), (.7, off), (.86, stop2), (1, stop2)])):
        endx = path[-1][1]
        tx, ty = endx + cw * .5, ys[i] - cw * .16
        b.append(f'<g>{show(t0, dur)}<g>{move([(0, path[0][1] - endx, 0)] + [(t, x - endx, 0) for t, x in path], dur)}'
                 f'<rect class="{cls}" x="{tx - 21:g}" y="{ty - 9:g}" width="42" height="18" rx="5"/>{mtext(tx, ty + 4.500, "tokt", "token", anchor="middle")}</g></g>')
    # the gates and their arms
    arm = lane - 22
    for gx, title, opens in ((g1, "Cloudflare Access", {1: (.4, .53)}), (g2, "DriveIQ", {1: (.58, .72)})):
        b.append(f'<rect class="gatep" x="{gx - 7}" y="{top - 8}" width="14" height="{lane * 3 + 16}" rx="5"/>')
        for i in range(3):
            y0 = top + lane * i + 11
            spin = ""
            rest = ""
            if gx == g1 and i == 2:          # someone left this one up: the second gate still holds
                rest = ' transform="rotate(82 7 0)"'
                spin = at("transform", [(0, "0 7 0"), (.68, "0 7 0"), (.72, "82 7 0"), (1, "82 7 0")], dur, tag="animateTransform", extra='type="rotate"', ease=True)
            elif i in opens:
                a, z = opens[i]
                spin = at("transform", [(0, "0 7 0"), (a, "0 7 0"), (a + .02, "-82 7 0"), (z - .02, "-82 7 0"), (z, "0 7 0")], dur, tag="animateTransform", extra='type="rotate"', ease=True)
            b.append(f'<g transform="translate({gx - 7} {y0})"><g{rest}>{spin}<rect class="arm" x="3" y="0" width="8" height="{arm}" rx="4"/><path class="arms" d="M7 {arm * .18:.1f}v{arm * .16:.1f}M7 {arm * .5:.1f}v{arm * .16:.1f}M7 {arm * .82:.1f}v{arm * .12:.1f}"/></g></g>')
        if narrow:
            for k, w in enumerate(["Cloudflare", "Access"] if gx == g1 else ["DriveIQ"]):
                b.append(mtext(gx, top - (38 if gx == g1 else 18) + k * 20, "row b s15", w, anchor="middle"))
            b.append(mtext(gx, top + lane * 3 + 32, "row small dim", "gate 1" if gx == g1 else "gate 2", anchor="middle"))
        else:
            b.append(mtext(gx, top - 42, "row b", title, anchor="middle")
                     + mtext(gx, top - 22, "row small dim", "asks who you are" if gx == g1 else "checks the token itself", anchor="middle"))
    # what each car hears
    lk = S.engine()["lock"]
    says = [(.15, 0, stop1, "Sign in first", "over"), (.59, 1, None, "", "ok"), (.87, 2, stop2, f"{lk['fake']['status']}: refused", "over")]
    for t, i, x, s, kind in says:
        if not s:
            continue
        w = 104 if not narrow else 100
        px, py = (x + cw / 2 - 14, ys[i] + 9) if narrow else (x - 8 - w / 2, ys[i] - 34)
        b.append(status(px, py, [(t, s, kind)], dur, w=w, h=25, anchor="middle"))
    foot = top + lane * 3 + (62 if narrow else 40)
    if narrow:
        b.append(mtext(210, foot + 16, "row small", "Each request passes both, every time.", anchor="middle"))
    else:
        b.append(mtext(W / 2, foot, "row dim", "Every request passes both gates, every time.", anchor="middle"))
    return svg(W, H, "narrow" if narrow else "wide", p, "Two gates between the internet and your records", LOCK_DESC, "".join(b))


# --- How it's built ---------------------------------------------------------------------------------

BUILT_DESC = ("Your browser reaches one Worker through Cloudflare Access. The Worker keeps your records in D1, page pictures in R2 and the document "
              "index in Vectorize, uses Workers AI to search, and asks Claude through AI Gateway. All of it is inside your own Cloudflare account; "
              "only Claude, and NHTSA's recall lookup, sit outside.")


def built_scene(*, narrow: bool = False) -> str:
    dur = "11s"
    W, H = (420, 850) if narrow else (1100, 560)
    p = "bltn" if narrow else "blt"
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']

    def node(x: float, y: float, w: float, h: float, t: str, sub: str, on: tuple[float, float] | None, cls: str = "panel") -> str:
        s = panel(x, y, w, h, cls, 12) + mtext(x + 16, y + h / 2 - 4, "row b", t) + mtext(x + 16, y + h / 2 + 17, "row small dim", sub)
        if on:
            s += f'<g>{blink(on[0], on[1], dur)}<rect class="scan" x="{x - 3:g}" y="{y - 3:g}" width="{w + 6:g}" height="{h + 6:g}" rx="14"/></g>'
        return s

    services = [("D1", "your records and schedule", (.3, .38)), ("Vectorize", "finds the right page", (.4, .48)),
                ("Workers AI", "turns words into numbers", (.36, .42)), ("R2", "a picture of every page", (.78, .86)),
                ("AI Gateway", "logs each call to Claude", (.5, .74))]
    if narrow:
        b.append(node(24, 20, 372, 62, "Your browser", "the app, and where PDFs are read", (.9, 1)))
        b.append(panel(12, 108, 396, 610, "zone cf", 20) + mtext(32, 138, "eyeb", "YOUR CLOUDFLARE ACCOUNT"))
        b.append(node(24 + 8, 152, 356, 60, "Access", "signs you in", (.08, .16)))
        b.append(node(24 + 8, 240, 356, 66, "The Worker", "the app and its API, in one", (.18, .9), "panel key"))
        for i, (t, sub, on) in enumerate(services):
            b.append(node(56, 332 + i * 75, 332, 60, t, sub, on) + f'<path class="wire" d="M42 {306}V{362 + i * 75}H56"/>')
        b.append(node(32, 744, 172, 84, "Claude", "writes the answer", (.56, .72), "panel out") + node(216, 744, 172, 84, "NHTSA", "recall lookup", None, "panel out"))
        b.append('<path class="wire" d="M118 692V744M330 82V152M330 212V240"/>')
        b.append(pulse("M330 82V152", .03, .08, dur) + pulse("M330 212V240", .15, .18, dur) + pulse("M42 306V362H56", .26, .31, dur) + pulse("M42 306V437H56", .36, .41, dur)
                 + pulse("M118 692V744", .52, .56, dur) + pulse("M118 744V692", .7, .74, dur) + pulse("M330 240V82", .86, .92, dur))
        return svg(W, H, "narrow", p, "One Worker in your own account", BUILT_DESC, "".join(b))
    b.append(panel(214, 24, 640, 512, "zone cf", 20) + mtext(238, 56, "eyeb", "YOUR CLOUDFLARE ACCOUNT"))
    b.append(node(24, 236, 160, 84, "Your browser", "the app; reads PDFs", (.9, 1)))
    b.append(node(238, 236, 126, 84, "Access", "signs you in", (.08, .16)))
    b.append(node(410, 206, 168, 144, "The Worker", "app and API in one", (.18, .9), "panel key"))
    ys = [78, 168, 258, 348, 438]
    for (t, sub, on), y in zip(services, ys):
        b.append(node(634, y, 200, 72, t, sub, on))
        b.append(f'<path class="wire" d="M578 278C606 278 606 {y + 36} 634 {y + 36}"/>')
    b.append(node(900, 432, 176, 84, "Claude", "writes the answer", (.56, .72), "panel out"))
    b.append(node(900, 72, 176, 84, "NHTSA", "recalls, when you ask", None, "panel out"))
    b.append('<path class="wire" d="M184 278H238M364 278H410M834 474H900"/><path class="wire faint" d="M494 206V60C494 40 510 40 530 40H880C900 40 912 50 912 72"/>')
    wire = lambda y: f"M578 278C606 278 606 {y + 36} 634 {y + 36}"
    back = lambda y: f"M634 {y + 36}C606 {y + 36} 606 278 578 278"
    b.append(pulse("M184 278H238", .03, .08, dur) + pulse("M364 278H410", .15, .19, dur) + pulse(wire(ys[0]), .26, .3, dur) + pulse(back(ys[0]), .36, .4, dur)
             + pulse(wire(ys[2]), .32, .36, dur) + pulse(wire(ys[1]), .38, .42, dur) + pulse(back(ys[1]), .46, .5, dur) + pulse(wire(ys[4]), .48, .52, dur)
             + pulse("M834 474H900", .53, .56, dur) + pulse("M900 474H834", .7, .73, dur) + pulse(back(ys[4]), .74, .78, dur) + pulse(wire(ys[3]), .75, .79, dur)
             + pulse(back(ys[3]), .84, .88, dur) + pulse("M410 278H184", .87, .93, dur))
    b.append(mtext(24, 356, "row small dim", "Only you get") + mtext(24, 374, "row small dim", "past Access."))
    return svg(W, H, "wide", p, "One Worker in your own account", BUILT_DESC, "".join(b))


# --- Recalls ----------------------------------------------------------------------------------------

RECALL_DESC = ("One tap sends the car's year, make and model to NHTSA. Its recalls come back as a list, each marked Open until you mark it Remedied.")


def recall_scene(*, narrow: bool = False) -> str:
    dur = "8s"
    W, H = (420, 560) if narrow else (1100, 300)
    p = "rcn" if narrow else "rc"
    v = DEMO["vehicle"]
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']
    A, N, L = ((24, 24, 372, 128), (110, 206, 200, 76), (24, 336, 372, 200)) if narrow else ((40, 66, 300, 168), (450, 104, 180, 92), (740, 40, 320, 220))
    b.append(f'<rect class="appdark" x="{A[0]}" y="{A[1]}" width="{A[2]}" height="{A[3]}" rx="14"/>' + mtext(A[0] + 20, A[1] + 34, "eyebl", "RECALLS")
             + mtext(A[0] + 20, A[1] + 66, "darkb", f"{v['year']} {v['make']} {v['model']}"))
    by = A[1] + A[3] - (46 if narrow else 62)
    b.append(f'<rect class="appbtn" x="{A[0] + 20}" y="{by}" width="164" height="34" rx="8"/>{mtext(A[0] + 102, by + 22, "btnt", "Check NHTSA now", anchor="middle")}' + ripple(A[0] + 150, by + 20, .08, dur, r1=26))
    b.append(panel(*N, "panel out", 12) + mtext(N[0] + N[2] / 2, N[1] + N[3] / 2 - 2, "row b", "NHTSA", anchor="middle") + mtext(N[0] + N[2] / 2, N[1] + N[3] / 2 + 19, "row small dim", "public recall data", anchor="middle"))
    if narrow:
        d1, d2 = "M210 152V206", "M210 282V336"
    else:
        d1, d2 = f"M{A[0] + A[2]} 150H{N[0]}", f"M{N[0] + N[2]} 150H{L[0]}"
        b.append(mtext((A[0] + A[2] + N[0]) / 2, 138, "row small", "year, make,", anchor="middle") + mtext((A[0] + A[2] + N[0]) / 2, 172, "row small", "model", anchor="middle"))
    b.append(f'<path class="wire" d="{d1}"/><path class="wire" d="{d2}"/>' + pulse(d1, .14, .3, dur) + pulse(d2, .38, .52, dur))
    b.append(panel(*L))
    for i in range(3):
        y = L[1] + 18 + i * (L[3] - 24) / 3
        fixed = i < 2
        states = [(0, "Open", "over"), (.74 + i * .1, "Remedied", "ok")] if fixed else [(0, "Open", "over")]
        w = 96
        b.append(f'<g>{rise(.52 + i * .05, dur)}<path class="sheetl thick" d="M{L[0] + 20} {y + 18}h{150 - i * 22}"/><path class="sheetl" d="M{L[0] + 20} {y + 36}h{118 + i * 20}"/>'
                 + status(L[0] + L[2] - 20 - w, y + 10, states, dur, w=w, h=28) + "</g>")
        if i:
            b.append(f'<path class="hair" d="M{L[0] + 20} {y - 5:g}h{L[2] - 40}"/>')
    return svg(W, H, "narrow" if narrow else "wide", p, "Checking for recalls", RECALL_DESC, "".join(b))


# --- The route: setup in four stops -----------------------------------------------------------------

def route_stops() -> list[str]:
    """The numbered sections of docs/SETUP.md, without their numbers."""
    out = []
    for k in S.setup_sections():
        m = re.match(r"(\d+)\. (.+?)(?: \(required\))?$", k)
        if m:
            out.append(m.group(2))
    S.need(len(out) == 4, "the four numbered steps of docs/SETUP.md")
    return out


ROUTE_DESC = "A road winds past four numbered stops, and the car reaches each in turn: " + "; ".join(route_stops()) + "."


def route_scene(*, narrow: bool = False) -> str:
    dur = "9s"
    W, H = (420, 660) if narrow else (1100, 330)
    p = "rtn" if narrow else "rt"
    b = [f'<rect class="deskbg" width="{W}" height="{H}"/>']
    if narrow:
        pts = [(86, 90), (86, 230), (86, 370), (86, 510)]
        d = "M86 -20C86 40 86 60 86 90C86 130 58 130 58 160S86 200 86 230S114 270 114 300S86 340 86 370S58 410 58 440S86 480 86 510"
    else:
        pts = [(140, 200), (410, 130), (690, 200), (960, 130)]
        d = "M-30 170C40 170 70 200 140 200S320 130 410 130S600 200 690 200S870 130 960 130"
    ex, ey = (pts[-1][0] + 78, pts[-1][1])
    # animateMotion adds to where the car already stands, so its path is measured from the last stop.
    nums = re.findall(r"[MCSL]|-?\d+(?:\.\d+)?", d)
    out, k = [], 0
    for n in nums:
        if n.isalpha():
            out.append(n)
        else:
            out.append(f"{float(n) - (ex if k % 2 == 0 else ey):g}")
            k += 1
    on = "M86 510C86 566 112 584 160 584H440" if narrow else "M960 130H1130"
    b.append(f'<path class="tarline" d="{on}"/><path class="laneline" d="{on}"/><path class="tarline" d="{d}"/><path class="laneline" d="{d}"/>')
    b.append(f'<path class="done" d="{d}" pathLength="1000" stroke-dasharray="1000">{draw(.04, .9, dur)}</path>')
    ts = [.14, .4, .66, .9]
    for i, ((x, y), name) in enumerate(zip(pts, route_stops())):
        b.append(f'<g transform="translate({x} {y})"><path class="shield" d="M-19 -20C-12 -15 -6 -16 0 -21C6 -16 12 -15 19 -20C24 -8 24 12 0 24C-24 12 -24 -8 -19 -20z"/><text class="shieldo" x="0" y="7" text-anchor="middle">{i + 1}</text>'
                 f'<g>{show(ts[i], dur)}<path class="shieldon" d="M-19 -20C-12 -15 -6 -16 0 -21C6 -16 12 -15 19 -20C24 -8 24 12 0 24C-24 12 -24 -8 -19 -20z"/><text class="shieldn" x="0" y="7" text-anchor="middle">{i + 1}</text></g></g>')
        lines = wrap(name, 24)
        for j, ln in enumerate(lines):
            if narrow:
                b.append(mtext(150, y + 6 - (len(lines) - 1) * 11 + j * 23, "stopt", ln))
            else:
                up = y < 160
                b.append(mtext(x, (y - 44 - (len(lines) - 1 - j) * 22) if up else (y + 58 + j * 22), "stopt", ln, anchor="middle"))
    cw = 80
    if narrow:
        b.append(f'<g>{show(.88, dur)}{move([(0, -110, 0), (.88, -110, 0), (1, 0, 0)], dur)}{car(270, 592, 72)}</g>'
                 + mtext(24, 640, "row small dim", "About 20 minutes, most of it waiting."))
    else:
        cpath = " ".join(out)
        b.append(f'<g><animateMotion begin="indefinite" dur="{dur}" path="{cpath} L 0 0" keyPoints="0;0;.93;1;1" keyTimes="0;.04;.9;.95;1" calcMode="linear" fill="freeze"/>'
                 f'<g transform="translate({ex} {ey})">{car(-cw / 2, 8, cw)}</g></g>')
        b.append(mtext(28, 306, "row small dim", "About 20 minutes, most of it waiting."))
    return svg(W, H, "narrow" if narrow else "wide", p, "Setup is a route with four stops", ROUTE_DESC, "".join(b))



# --- Social card ------------------------------------------------------------------------------------

def social_card() -> str:
    """1200 by 630: the road ahead, over the dashboard."""
    w = windshield()
    inner = w[w.index(">") + 1:w.rindex("</svg>")]
    inner = re.sub(r"<title.*?</desc>", "", inner)
    st = {u["type"]: u["status"] for u in S.engine()["upcoming"]}
    col = {"ok": "#7d89a4", "due_soon": "#ffb42e", "overdue": "#ff4d57"}
    b = [f'<svg class="art wind" x="0" y="-34" width="1200" height="420" viewBox="0 0 1200 420">{inner}</svg>',
         '<rect y="352" width="1200" height="278" fill="#121824"/><rect y="348" width="1200" height="5" fill="#05070b"/>']
    b.append('<text x="54" y="432" style="font:700 56px Schibsted Grotesk;fill:#fff;letter-spacing:-1.5px">Know what your car</text>'
             '<text x="54" y="494" style="font:700 56px Schibsted Grotesk;fill:#fff;letter-spacing:-1.5px">needs next<tspan style="fill:#ff4d57">.</tspan></text>')
    for i, c in enumerate(f"{DEMO['miles']:06d}"):
        x = 742 + i * 68
        b.append(f'<rect x="{x}" y="384" width="62" height="88" rx="8" fill="#343a46"/><rect x="{x}" y="384" width="62" height="16" rx="8" fill="#171b24"/>'
                 f'<rect x="{x}" y="456" width="62" height="16" rx="8" fill="#171b24"/><text x="{x + 31}" y="449" text-anchor="middle" style="font:700 58px JetBrains Mono;fill:#fff">{c}</text>')
    for i, s in enumerate(S.engine()["demo_schedule"]):
        b.append(f'<svg x="{742 + i * 31.4:g}" y="500" width="27" height="27" viewBox="0 0 24 24" fill="none" stroke="{col[st[s["type"]]]}" stroke-width="1.8" '
                 f'stroke-linecap="round" stroke-linejoin="round">{LAMPS.get(s["type"], WRENCH)}</svg>')
    b.append(f'<g transform="translate(54 548) scale(.245)"><path fill="#fff" d="{RYOPS_PATH}"/></g>'
             '<text x="108" y="579" style="font:700 25px Schibsted Grotesk;fill:#fff">DriveIQ by ry-ops</text>'
             '<text x="1146" y="579" text-anchor="end" style="font:400 21px JetBrains Mono;fill:#a3adc2">ry-ops.dev</text>')
    return f'<svg class="art" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg">{"".join(b)}</svg>'
