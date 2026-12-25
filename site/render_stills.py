"""Render the site's SVG scenes to still PNGs (their final frame) via librsvg, for review where no
browser runs, and draw the social card.

python3 site/render_stills.py [OUTDIR] [--dark] [--only=name,name]   (default: site/stills)
Not part of the build or tests. Each scene is wrapped with the page's CSS, light or dark, with its
custom properties inlined (librsvg honours neither light-dark() nor var()), and with the shared defs.
The fonts in site/fonts have to be installed for the lettering to match the page.
"""

import ctypes
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import art  # noqa: E402

_LD = re.compile(r"light-dark\(\s*((?:[^,()]|\([^()]*\))+?)\s*,\s*((?:[^,()]|\([^()]*\))+?)\s*\)")


def page_css(dark: bool = False) -> tuple[str, str]:
    css = (HERE / "style.css").read_text() + (HERE / "driveiq.css").read_text()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    if dark:
        css += ".wind .stars,.wind .beam{display:block}"
    css = re.sub(r"@(?:media|supports|view-transition|keyframes|font-face)[^{]*\{(?:[^{}]|\{[^{}]*\})*\}", "", css)
    css = _LD.sub(r"\2" if dark else r"\1", css)
    props = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+);", css.split("}", 1)[0]))
    for block in re.findall(r":root\{([^}]*)\}", css):
        props.update(re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+)", block))
    for _ in range(4):
        css = re.sub(r"var\((--[\w-]+)(?:,([^)]*))?\)", lambda m: props.get(m.group(1), (m.group(2) or "").strip()), css)
    return css, props["--bg"]


def flatten(svg: str, *, dark: bool) -> str:
    css, _ = page_css(dark)
    svg = svg.replace(">", f'><defs>{art.DEFS_INNER}</defs><style>{css}</style>', 1)
    return svg.replace("&nbsp;", "&#160;")


def render(svg: str, out: Path, w: int, h: int, *, bg: str = "#ffffff", scale: float = 1.5) -> None:
    lib, cairo = ctypes.CDLL("librsvg-2.so.2"), ctypes.CDLL("libcairo.so.2")

    class Rect(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("w", ctypes.c_double), ("h", ctypes.c_double)]

    lib.rsvg_handle_new_from_data.restype = ctypes.c_void_p
    lib.rsvg_handle_new_from_data.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p]
    lib.rsvg_handle_render_document.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(Rect), ctypes.c_void_p]
    cairo.cairo_image_surface_create.restype = ctypes.c_void_p
    cairo.cairo_create.restype = ctypes.c_void_p
    cairo.cairo_create.argtypes = [ctypes.c_void_p]
    cairo.cairo_surface_write_to_png.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    cairo.cairo_set_source_rgb.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double, ctypes.c_double]
    cairo.cairo_paint.argtypes = [ctypes.c_void_p]
    data = svg.encode()
    hnd = lib.rsvg_handle_new_from_data(data, len(data), None)
    assert hnd, f"librsvg couldn't read {out.name}"
    W, H = round(w * scale), round(h * scale)
    surf = cairo.cairo_image_surface_create(0, W, H)
    cr = cairo.cairo_create(surf)
    cairo.cairo_set_source_rgb(cr, *(int(bg.strip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    cairo.cairo_paint(cr)
    assert lib.rsvg_handle_render_document(hnd, cr, ctypes.byref(Rect(0, 0, W, H)), None)
    assert cairo.cairo_surface_write_to_png(surf, str(out).encode()) == 0


SCENES = {
    "forecast": art.forecast_scene, "ask": art.ask_scene, "upload": art.upload_scene, "lock": art.lock_scene,
    "built": art.built_scene, "recalls": art.recall_scene, "route": art.route_scene,
}


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dark = "--dark" in sys.argv
    only = [a[7:] for a in sys.argv[1:] if a.startswith("--only=")]
    out = Path(args[0]) if args else HERE / "stills"
    out.mkdir(parents=True, exist_ok=True)
    bg = page_css(dark)[1]
    jobs = [("windshield", art.windshield())] + [(f"{n}{'-phone' if nar else ''}", fn(narrow=nar)) for n, fn in SCENES.items() for nar in (False, True)]
    for name, svg in jobs:
        if only and name.split("-")[0] not in only[0].split(","):
            continue
        w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
        f = out / f"{name}{'-dark' if dark else ''}.png"
        render(flatten(svg, dark=dark), f, round(w), round(h), bg=bg)
        print("drew", f)


if __name__ == "__main__":
    main()
