"""Draws the animated SVGs on the profile page.

usage: python scripts/build_art.py <out-dir>

Every file is one self-contained SVG: text is outlined, motion is CSS keyframes, there is no
script and nothing is loaded from elsewhere, so GitHub's image proxy serves it as it is.
The screenshots in scripts/ui, cut to card size at 2x, are embedded in the cards.
Each is written twice, for the light and the dark theme. With reduced motion set, the
animations are off and the resting drawing shows.
"""
import base64
import math
import random
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
FONTS = {k: TTFont(HERE / "fonts" / f) for k, f in
         {"head": "jakarta-700.ttf", "body": "figtree-500.ttf"}.items()}
EYE = "#f0b429"
THEMES = {
    "dark": dict(bg="#121212", panel="#1c1c1c", line="#333333", fg="#ececec", mute="#a3a3a3",
                 dim="#4a4a4a", app="#8fb0ff", plugin="#5fd3b0", extension="#d9a3f2", cat="#0d0d0d", rim="#ececec", rim_o=".55", hot="#f0b429"),
    "light": dict(bg="#ffffff", panel="#f4f4f4", line="#dcdcdc", fg="#1a1a1a", mute="#5c5c5c",
                  dim="#c4c4c4", app="#2b59c3", plugin="#0d7a5c", extension="#9a3fb8", cat="#0d0d0d", rim="#0d0d0d", rim_o="0", hot="#c98a00"),
}


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if "." in f"{v:.2f}" else f"{v:.2f}"


def glyphs(s, x, y, size, font="body", track=0.0):
    """Yield (path data, centre x) for each visible character."""
    f = FONTS[font]
    cmap, gs, hmtx = f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    k = size / f["head"].unitsPerEm
    for ch in s:
        g = cmap[ord(ch)]
        pen = SVGPathPen(gs, ntos=lambda v: n(v))
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        w = hmtx[g][0] * k
        if pen.getCommands():
            yield pen.getCommands(), x + w / 2
        x += w + track * size


def width(s, size, font="body", track=0.0):
    f = FONTS[font]
    cmap = f.getBestCmap()
    return sum(f["hmtx"][cmap[ord(c)]][0] * size / f["head"].unitsPerEm + track * size for c in s)


def text(s, x, y, size, fill, font="body", track=0.0, anchor="start", extra=""):
    if anchor != "start":
        w = width(s, size, font, track)
        x -= w if anchor == "end" else w / 2
    d = "".join(p for p, _ in glyphs(s, x, y, size, font, track))
    return f'<path fill="{fill}" d="{d}"{extra}/>'


def kf(name, frames):
    return f"@keyframes {name}{{" + "".join(f"{n(p)}%{{{c}}}" for p, c in frames) + "}"


def svg(w, h, label, css, body, top=0):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 {top} {w} {h}" '
            f'role="img" aria-label="{label}"><title>{label}</title><style>{css}'
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
            f"{body}</svg>\n")


def spline(points, t):
    """Catmull-Rom through (time, x, y) points."""
    i = max(0, min(len(points) - 2, next((j for j in range(len(points) - 1) if points[j + 1][0] >= t),
                                         len(points) - 2)))
    p0, p1, p2, p3 = (points[max(0, min(len(points) - 1, i + d))] for d in (-1, 0, 1, 2))
    u = (t - p1[0]) / ((p2[0] - p1[0]) or 1)
    return tuple(.5 * (2 * p1[a] + (p2[a] - p0[a]) * u + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * u * u
                       + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * u ** 3) for a in (1, 2))


# ---------------------------------------------------------------- header: the cat and the firefly

def header_firefly(t):
    W, H, dur = 846, 250, 14
    cx, cy, k = 596, 22, 3.3                               # cat origin and scale
    nose = (cx + (32 + 4) * k, cy + (32.4 + 1) * k)
    route = [(0, -30, 60), (6, 90, 52), (13, 215, 84), (20, 340, 58), (26, 440, 120), (31, 330, 178),
             (37, 440, 196), (43, 560, 120), (48, 640, 22), (53, 800, 40), (57, 780, 150),
             (61, nose[0] + 14, nose[1] - 34), (64, *nose), (77, *nose), (81, nose[0] - 40, nose[1] - 50),
             (87, 760, 24), (93, 880, 60), (100, 900, 60)]
    steps = 100
    pos = [nose if 64 <= p <= 77 else spline(route, p) for p in (i * 100 / steps for i in range(steps + 1))]
    css = [kf("fly", [(i * 100 / steps, f"transform:translate({n(x)}px,{n(y)}px)") for i, (x, y) in enumerate(pos)])]
    # pupils: aim at the firefly, eased so that the loop joins up
    for e, (ex, ey) in enumerate(((22, 28), (42, 28))):
        ox = oy = 0.0
        out = []
        for lap in range(2):
            out = []
            for x, y in pos:
                dx, dy = x - (cx + (ex + 4) * k), y - (cy + (ey + 1) * k)
                d = math.hypot(dx, dy) or 1
                reach = min(1, d / 40)
                ox += (dx / d * 2.7 * reach - ox) * .55
                oy += (dy / d * 1.7 * reach - oy) * .55
                out.append((ox, oy, 1 + .75 * max(0, 1 - d / 190)))
        out[-1] = out[0]
        css.append(kf(f"p{e}", [(i * 100 / steps, f"transform:translate({n(a)}px,{n(b)}px) scaleX({n(s)})")
                                for i, (a, b, s) in enumerate(out)]))
    blinks = [(9, 1), (34, 1), (69, 2.6), (74.5, 1), (90, 1)]  # the third is the slow one, firefly on his nose
    fr = [(0, "transform:translateY(-12px)")]
    for at, hold in blinks:
        fr += [(at, "transform:translateY(-12px)"), (at + .8, "transform:translateY(0)"),
               (at + .8 + hold * .5, "transform:translateY(0)"), (at + 1.8 + hold * .5, "transform:translateY(-12px)")]
    css.append(kf("blink", fr + [(100, "transform:translateY(-12px)")]))
    css.append("@keyframes sway{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(4deg)}}"
               "@keyframes flick{0%,88%,94%,100%{transform:none}91%{transform:rotate(-12deg)}97%{transform:rotate(8deg)}}"
               "@keyframes pulse{0%,100%{opacity:.35}50%{opacity:.9}}"
               f".fly{{animation:fly {dur}s linear infinite;transform:translate(560px,60px)}}"
               f".p0{{animation:p0 {dur}s linear infinite}}.p1{{animation:p1 {dur}s linear infinite}}"
               ".p0,.p1{transform-box:fill-box;transform-origin:center}"
               f".bl{{transform:translateY(-12px);animation:blink {dur}s ease-in-out infinite}}"
               ".hair{transform-origin:31px 13px;animation:sway 4.6s ease-in-out infinite}"
               f".tl{{transform-origin:6px 32px;animation:flick 7s ease-in-out infinite}}"
               f".tr{{transform-origin:58px 31px;animation:flick 7s ease-in-out 3.1s infinite}}"
               ".glow{animation:pulse 1.3s ease-in-out infinite}")
    # letters warm up as the firefly goes past
    letters, m = [], 0
    for line, y, size in (("Hi, I’m Macdara.", 108, 46), ("I’m a developer in Perth.", 164, 46)):
        for d, gx in glyphs(line, 0, y, size, "head", -.018):
            near = [max(0, 1 - math.hypot(px - gx, py - (y - 15)) / 62) for px, py in pos]
            if max(near) > .12:
                lo = max(0, next(i for i, v in enumerate(near) if v > 0) - 1)
                hi = min(steps, max(i for i, v in enumerate(near) if v > 0) + 5)
                pk = near.index(max(near))
                css.append(kf(f"g{m}", [(0, f"fill:{t['fg']}"), (lo, f"fill:{t['fg']}"), (pk, f"fill:{t['hot']}"),
                                        (hi, f"fill:{t['fg']}"), (100, f"fill:{t['fg']}")])
                           + f".g{m}{{animation:g{m} {dur}s linear infinite}}")
                letters.append(f'<path class="g{m}" d="{d}"/>')
                m += 1
            else:
                letters.append(f'<path d="{d}"/>')
    rim = f'stroke="{t["rim"]}" stroke-opacity="{t["rim_o"]}" stroke-width=".8"'
    c = t["cat"]
    hair = t["rim"]
    eyes = ""
    for e, (ex, rx, ry, lid, blank) in enumerate((
            (22, 5, 5.5, "M16 20H28V26.4Q22 24.6 16 26.4Z", 16), (42, 5.4, 5.9, "M36 20H48.4V25.8Q42 23.8 36 25.8Z", 36))):
        eyes += (f'<g clip-path="url(#e{e})"><ellipse cx="{ex}" cy="28" rx="{rx}" ry="{ry}" fill="{EYE}"/>'
                 f'<ellipse class="p{e}" cx="{ex}" cy="28.6" rx="1.75" ry="4.3" fill="{c}"/>'
                 f'<path d="{lid}" fill="{c}"/>'
                 f'<rect class="bl" x="{blank}" y="21" width="13" height="14" fill="{c}"/></g>')
    cat = (f'<g transform="translate({cx + 4 * k} {cy + k}) scale({k})">'
           f'<g class="hair"><path d="M26 13q-2-6-7-7M31 12q1-7-2-11M35 13q4-5 9-4" fill="none" stroke="{hair}" '
           f'stroke-width="1.6" stroke-linecap="round"/></g>'
           f'<path class="tl" d="M6 34l-6-1 5-3-5-4 7 1z" fill="{c}" {rim}/><path class="tr" d="M58 32l6-2-5-3 5-5-7 2z" fill="{c}" {rim}/>'
           f'<path d="M8 6l13 10q11-4 22 0l11-6 6 6-4 2v14q0 24-24 24T8 32z" fill="{c}" {rim}/>'
           '<path d="M32 36q-9 0-10 8-1 9 10 14 11-5 10-14-1-8-10-8z" fill="#fff"/><ellipse cx="32" cy="35" rx="5.5" ry="4" fill="#fff"/>'
           f"{eyes}"
           '<path d="M16.6 26.2Q22 24.6 27.4 26.2M36.6 25.6Q42 23.8 47.8 25.6M17.6 35q4.4 2.2 8.8 0M18.6 37q3.4 1.4 6.8 0'
           'M37.6 35.4q4.4 2.2 8.8 0M38.6 37.4q3.4 1.4 6.8 0" fill="none" stroke="#5a5a5a" stroke-width=".9" stroke-linecap="round"/>'
           f'<path d="M30 33h4l-2 2.4z" fill="{c}"/>'
           '<path d="M24 40l-14-2M24 42l-15 3M40 40l14-3M40 42l13 4M40 43l10 7" fill="none" stroke="#fff" stroke-width=".8" stroke-linecap="round"/></g>')
    defs = ('<defs><clipPath id="e0"><ellipse cx="22" cy="28" rx="5" ry="5.5"/></clipPath>'
            '<clipPath id="e1"><ellipse cx="42" cy="28" rx="5.4" ry="5.9"/></clipPath>'
            f'<radialGradient id="gl"><stop offset="0" stop-color="{EYE}" stop-opacity=".75"/>'
            f'<stop offset="1" stop-color="{EYE}" stop-opacity="0"/></radialGradient></defs>')
    fly = (f'<g class="fly"><circle class="glow" r="17" fill="url(#gl)"/><circle r="3.6" fill="{EYE}"/>'
           '<circle r="1.5" fill="#fff8e1"/></g>')
    return svg(W, 208, "Hi, I’m Macdara. I’m a developer in Perth. A black and white cat watches a firefly.", "".join(css),
               f'{defs}<g fill="{t["fg"]}">{"".join(letters)}</g>{cat}{fly}', top=16)


# ---------------------------------------------------------------- project cards

CW, CH, GAP = 411, 248, 8          # the gap is clear space on the right and below, part of every card
WIDE = 834, 308                    # one card across both columns; narrow screens get the normal size instead


def chips(t, kinds, right):
    out = ""
    for k in reversed(kinds):
        c, w = t.get(k.lower(), t["mute"]), width(k, 11.5) + 16
        right -= w
        out += (f'<rect x="{n(right)}" y="20" width="{n(w)}" height="20" rx="10" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-opacity=".35"/>'
                + text(k, right + 8, 34, 11.5, c))
        right -= 6
    return out


def card(t, title, line, kinds, css, art, wide=False):
    w, h = WIDE if wide else (CW, CH)
    return svg(w + GAP, h + GAP, f"{title}: {line}", css,
               f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>'
               + text(title, 20, 36, 20, t["fg"], "head", -.01) + chips(t, kinds, w - 20)
               + text(line, 20, 60, 14.5, t["mute"]) + art)


def ui(name):
    return "data:image/webp;base64," + base64.b64encode((HERE / "ui" / f"{name}.webp").read_bytes()).decode()


def shot_card(t, title, line, kinds, shots, css="", cls="", delay=0, tall=None, wide=False):
    """A card with a real screenshot running off its bottom edge.

    A second shot fades in over the first; with reduced motion set, the first one stays."""
    (w, h), x, top = WIDE if wide else (CW, CH), 20, 78
    iw = w - 40
    window = f"M{x} {h}V{top + 8}q0-8 8-8h{iw - 16}q8 0 8 8V{h}"
    if len(shots) > 1 and not css:
        css = ("@keyframes swap{0%,42%{opacity:0}46%,92%{opacity:1}96%,100%{opacity:0}}"
               f".swap{{opacity:0;animation:swap 12s ease-in-out -{delay}s infinite}}")
        cls = "swap"
    img = ""
    for i, name in enumerate(shots):
        moving = f'class="{cls}" ' if cls and i == len(shots) - 1 else ""
        img += (f'<image {moving}x="{x}" y="{top}" width="{iw}" height="{tall or h - top}" '
                f'preserveAspectRatio="xMidYMin slice" href="{ui(name)}"/>')
    return card(t, title, line, kinds, css,
                f'<defs><clipPath id="u"><path d="{window}z"/></clipPath></defs><g clip-path="url(#u)">{img}</g>'
                f'<path d="{window}" fill="none" stroke="{t["line"]}"/><path d="M10 {h - .5}H{w - 10}" stroke="{t["line"]}"/>', wide)


# An animated WebP over its still: with reduced motion set, only the still shows
LIVE = dict(css="@media (prefers-reduced-motion:reduce){.live{display:none}}", cls="live")


def themed(t, name):
    theme = "dark" if t is THEMES["dark"] else "light"
    return [f"{name}-{theme}", f"{name}-live-{theme}"]


def card_portpilot(t):
    # the VS Code panel: a server Claude started crashes and comes back, then all five start one by one
    return shot_card(t, "PortPilot", "Every dev server you have running, and who started it.", ("App", "Plugin", "Extension"),
                     themed(t, "portpilot"), **LIVE)


def card_alight(t):
    return shot_card(t, "Alight", "Free piano songs and lessons, with the keys lit.", ("App",), ["alight-home", "alight-loop"], delay=6)


def card_cornerman(t):
    return shot_card(t, "Cornerman", "Carries a long Claude Code chat into a fresh one.", ("Plugin", "Extension"),
                     ["cornerman-full", "cornerman-loaded"])


def card_questlog(t):
    return shot_card(t, "Questlog", "Shows what every Claude Code session is doing.", ("Plugin", "Extension"), themed(t, "questlog"), **LIVE)


def card_cosy(t):
    return shot_card(t, "Cosy Arcade", "Four small browser games for young children.", ("App",), ["cosyarcade", "cosyarcade-intro"], **LIVE)


def card_cosmos(t, wide=False):
    end = "-wide" if wide else ""
    return shot_card(t, "Cosmos Collective", "Real astronomical data, made to explore.", ("App",),
                     [f"cosmos-webb{end}", f"cosmos-explore{end}"], delay=5, wide=wide)


def product_solaisoft(t, wide=False):
    return shot_card(t, "Solaisoft", "SEO and app development in Perth.", ("Studio",), ["solaisoft-wide" if wide else "solaisoft"], wide=wide)


def product_azureprep(t):
    return shot_card(t, "AzurePrep", "Practice exams for Azure and Microsoft certifications.", ("App",),
                     ["azureprep-today", "azureprep-question"], delay=2)


def product_tagsheet(t):
    # one phone screen, scrolled from the item to the Save button and back
    tall = 688
    css = (f"@keyframes scroll{{0%,22%{{transform:none}}45%,78%{{transform:translateY({CH - 78 - tall}px)}}96%,100%{{transform:none}}}}"
           ".scroll{animation:scroll 14s ease-in-out infinite}")
    return shot_card(t, "TagSheet", "Test and tag results on a phone, with or without signal.", ("App",),
                     ["tagsheet-test"], css, "scroll", tall=tall)


def card_echoes(t):
    rnd, css, art = random.Random(11), [], ""
    css.append("@keyframes rip{0%{transform:scale(.02);opacity:.9}38%,100%{transform:scale(1);opacity:0}}"
               ".rip{transform-origin:44px 157px;opacity:0;animation:rip 7s ease-out infinite}")
    hits = {(1, 7), (4, 2), (6, 8), (3, 9)}
    k = 0
    for col in range(8):
        for row in range(11):
            x, y, w = 84 + col * 39.5, 82 + row * 14, 14 + rnd.random() * 17
            art += f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="4" rx="2" fill="{t["dim"]}"/>'
            if (col, row) in hits:
                a = math.hypot(x - 44, y - 157) / 360 * 38 * .62
                css.append(kf(f"r{k}", [(0, "opacity:0"), (a, "opacity:0"), (a + 3, "opacity:1"), (80, "opacity:1"), (92, "opacity:0"), (100, "opacity:0")])
                           + f".r{k}{{animation:r{k} 7s linear infinite}}")
                art += (f'<g class="r{k}"><rect x="{n(x - 4)}" y="{n(y - 4)}" width="{n(w + 8)}" height="12" rx="6" fill="{EYE}" opacity=".22"/>'
                        f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="4" rx="2" fill="{EYE}"/></g>')
                k += 1
    ring = "".join(f'<circle class="rip" style="animation-delay:{d}s" cx="44" cy="157" r="360" fill="none" stroke="{EYE}" stroke-width="{w}"/>'
                   for d, w in ((0, 3), (.25, 1.5)))
    glass = f'<g fill="none" stroke="{t["fg"]}" stroke-width="2.600" stroke-linecap="round"><circle cx="42" cy="155" r="9"/><path d="M49 162l8 8"/></g>'
    clip = '<defs><clipPath id="k"><rect x="20" y="72" width="373" height="158"/></clipPath></defs>'
    return card(t, "claude-echoes", "Search every Claude Code chat by meaning.", ("Self-hosted",), "".join(css), clip + art + f'<g clip-path="url(#k)">{ring}</g>' + glass)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    made = {"header": header_firefly, "product-azureprep": product_azureprep, "product-tagsheet": product_tagsheet,
            "card-portpilot": card_portpilot, "card-cornerman": card_cornerman,
            "card-questlog": card_questlog, "card-echoes": card_echoes, "card-cosmos": card_cosmos,
            "card-cosmos-wide": lambda t: card_cosmos(t, True), "product-solaisoft": product_solaisoft,
            "product-solaisoft-wide": lambda t: product_solaisoft(t, True),
            "card-alight": card_alight, "card-cosyarcade": card_cosy}
    for name, fn in made.items():
        for theme, t in THEMES.items():
            s = fn(t)
            (out / f"{name}-{theme}.svg").write_text(s, encoding="utf-8", newline="\n")
            if theme == "dark":
                print(f"{name}: {len(s.encode()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
