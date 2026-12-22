"""Draws the animated SVGs on the profile page.

usage: python scripts/build_art.py <out-dir>                  the header, products and cards
       python scripts/build_art.py <out-dir> <calendar.json>  the contribution skyline only

Every file is one self-contained SVG: text is outlined, motion is CSS keyframes, there is no
script and nothing is loaded from elsewhere, so GitHub's image proxy serves it as it is.
Each is written twice, for the light and the dark theme. With reduced motion set, the
animations are off and the resting drawing shows.
"""
import json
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
                 dim="#4a4a4a", app="#8fb0ff", plugin="#5fd3b0", extension="#d9a3f2", cat="#0d0d0d", rim="#ececec", rim_o=".55", hot="#f0b429",
                 tower="#262626", tower_line="#4a4a4a", red="#f85149", green="#3fb950",
                 key="#ececec", black="#121212"),
    "light": dict(bg="#ffffff", panel="#f4f4f4", line="#dcdcdc", fg="#1a1a1a", mute="#5c5c5c",
                  dim="#c4c4c4", app="#2b59c3", plugin="#0d7a5c", extension="#9a3fb8", cat="#0d0d0d", rim="#0d0d0d", rim_o="0", hot="#c98a00",
                  tower="#1a1a1a", tower_line="#1a1a1a", red="#cf222e", green="#1a7f37",
                  key="#ffffff", black="#1a1a1a"),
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


def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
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
    return svg(W, H, "Hi, I’m Macdara. I’m a developer in Perth. A black and white cat watches a firefly.", "".join(css),
               f'{defs}<g fill="{t["fg"]}">{"".join(letters)}</g>{cat}{fly}')


# ---------------------------------------------------------------- a year of rooftops

def rooftops(t, cal):
    W, H, dur = 846, 212, 20
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]][-53:]
    pitch, bw = W / len(weeks), W / len(weeks) - 2
    top = max(map(sum, weeks))
    hs = [max(36, 34 + 128 * sum(w) / top) for w in weeks]
    roof = [H - h for h in hs]
    levels = sorted(v for w in weeks for v in w if v)
    q = [levels[int(len(levels) * f)] for f in (.25, .5, .75)]
    rnd = random.Random(7)
    css, body = [], []
    for i, w in enumerate(weeks):
        x = i * pitch + 1
        body.append(f'<path d="M{n(x)} {H}V{n(roof[i])}h{n(bw)}V{H}z" fill="{t["tower"]}" stroke="{t["tower_line"]}" stroke-width=".6"/>')
        for j, v in enumerate(w):
            o = .07 if not v else (.3, .5, .75, 1)[sum(v > a for a in q)]
            cls = f' class="w{rnd.randrange(5)}"' if v and rnd.random() < .16 else ""
            body.append(f'<rect{cls} x="{n(x + 3)}" y="{n(roof[i] + 5 + j * 4.2)}" width="{n(bw - 6)}" height="2.5" fill="{EYE}" opacity="{o}"/>')
    # hop from roof to roof, always landing on the taller of the two towers under his feet
    stops, i = [(-2, 200)], 0
    while i < len(weeks) - 1:
        a = min(i + 1, len(weeks) - 1)
        stops.append(((i + 1) * pitch, min(roof[i], roof[a])))
        i += 3
    last = ((len(weeks) - 2) * pitch, min(roof[-2], roof[-3]))
    stops[-1] = last
    run_end, fr, legs = 72.0, [], []
    seg = run_end / (len(stops) - 1)
    for s in range(len(stops) - 1):
        (x0, y0), (x1, y1) = stops[s], stops[s + 1]
        between = [roof[r] for r in range(len(weeks)) if x0 < (r + 1) * pitch and r * pitch < x1]
        peak = min([y0, y1] + between) - 13
        t0 = s * seg
        fr.append((t0, x0, y0))
        for u in (.15, .3, .45, .6, .75, .9):
            yb = (1 - u) * y0 + u * y1
            lift = 4 * u * (1 - u) * max(10, (y0 + y1) / 2 - peak)
            fr.append((t0 + seg * .82 * u, x0 + (x1 - x0) * u, yb - lift))
        fr.append((t0 + seg * .82, x1, y1))
    fr += [(run_end, *last), (94, *last), (97, last[0] + 26, last[1] - 26), (100, last[0] + 70, last[1] + 30)]
    css.append(kf("hop", [(p, f"transform:translate({n(x)}px,{n(y)}px)") for p, x, y in fr]))
    css.append(kf("run", [(0, "opacity:1"), (run_end, "opacity:1"), (run_end + .01, "opacity:0"), (94, "opacity:0"),
                          (94.01, "opacity:1"), (100, "opacity:1")]))
    css.append(kf("sit", [(0, "opacity:0"), (run_end, "opacity:0"), (run_end + .01, "opacity:1"), (94, "opacity:1"),
                          (94.01, "opacity:0"), (100, "opacity:0")]))
    beat = dur * seg / 100
    css.append(f".hop{{transform:translate({n(last[0])}px,{n(last[1])}px);animation:hop {dur}s linear infinite}}"
               f".run{{opacity:0;animation:run {dur}s linear infinite}}.sit{{animation:sit {dur}s linear infinite}}"
               "@keyframes la{0%,82%,100%{transform:rotate(8deg)}35%{transform:rotate(-48deg)}}"
               "@keyframes lb{0%,82%,100%{transform:rotate(-8deg)}35%{transform:rotate(48deg)}}"
               "@keyframes tail{0%,100%{transform:rotate(-9deg)}50%{transform:rotate(12deg)}}"
               "@keyframes bk{0%,44%,48%,100%{transform:none}46%{transform:scaleY(.08)}}"
               f".la{{transform-origin:9px -9px;animation:la {n(beat)}s linear infinite}}"
               f".lb{{transform-origin:-9px -9px;animation:lb {n(beat)}s linear infinite}}"
               ".tail{transform-origin:9px -3px;animation:tail 2.2s ease-in-out infinite}"
               ".bk{transform-box:fill-box;transform-origin:center;animation:bk 4s linear infinite}")
    for j in range(5):
        a = 12 + j * 15
        css.append(f"@keyframes w{j}{{0%,{a}%,{a + 22}%,100%{{opacity:.9}}{a + 2}%,{a + 20}%{{opacity:.12}}}}"
                   f".w{j}{{animation:w{j} {9 + j * 2}s linear infinite}}")
    c, r = t["cat"], f'stroke="{t["rim"]}" stroke-opacity="{t["rim_o"]}" stroke-width=".9" stroke-linejoin="round"'
    limb = f'fill="none" stroke="{t["rim"] if t["rim_o"] != "0" else c}" stroke-width="3" stroke-linecap="round"'
    run = (f'<g class="run"><path d="M-13-13q-9-2-12-11" {limb}/>'
           f'<g class="lb"><path d="M-9-9l-3 8M-6-9l-1 8" {limb}/></g><g class="la"><path d="M9-9l3 8M6-9l1 8" {limb}/></g>'
           f'<path d="M-14-12q0-6 7-6h12q7 0 8 6 0 5-7 5h-13q-7 0-7-5z" fill="{c}" {r}/>'
           f'<path d="M8-18l0-10 4 3h5l4-3 1 10q-1 6-7 6t-7-6z" fill="{c}" {r}/>'
           f'<ellipse cx="13" cy="-19" rx="1.7" ry="1.9" fill="{EYE}"/><ellipse cx="18.4" cy="-19" rx="1.7" ry="1.9" fill="{EYE}"/></g>')
    sit = (f'<g class="sit"><path class="tail" d="M9-3q12 1 11-11" {limb}/>'
           f'<path d="M-9 0q-2-14 9-17 11 3 9 17z" fill="{c}" {r}/><path d="M-3.5-3q-1-8 3.5-11 4.500 3 3.500 11-3.500 3-7 0z" fill="#fff"/>'
           f'<path d="M-11-33l5 4q6-2 12 0l5-4v11q0 9-11 9t-11-9z" fill="{c}" {r}/>'
           f'<g class="bk"><ellipse cx="-4.600" cy="-22.500" rx="2.500" ry="2.700" fill="{EYE}"/><ellipse cx="4.600" cy="-22.500" rx="2.500" ry="2.700" fill="{EYE}"/>'
           f'<ellipse cx="-4.600" cy="-22.500" rx=".9" ry="2.200" fill="{c}"/><ellipse cx="4.600" cy="-22.500" rx=".9" ry="2.200" fill="{c}"/></g>'
           '<ellipse cx="0" cy="-17.300" rx="2.800" ry="2" fill="#fff"/></g>')
    total = sum(map(sum, weeks))
    return svg(W, H, f"A cat crosses a skyline drawn from {total:,} GitHub contributions, one tower per week.",
               "".join(css), "".join(body) + f'<g class="hop">{run}{sit}</g>')


# ---------------------------------------------------------------- two slits, for the double-slit card

def bohm_paths(count=66, steps=70):
    """Bohmian trajectories behind two Gaussian slits. Units: hbar = m = 1."""
    a, s0, T = 1.0, .17, 1.05

    def vel(y, t):
        st = s0 * complex(1, t / (2 * s0 * s0))
        num = den = 0
        for c in (-a, a):
            g = complex(math.e) ** (-(y - c) ** 2 / (4 * s0 * st)) / st ** .5
            num += -(y - c) / (2 * s0 * st) * g
            den += g
        return (num / den).imag
    rnd = random.Random(3)
    from statistics import NormalDist
    out = []
    for c in (-a, a):
        for j in range(count // 2):
            y = c + s0 * NormalDist().inv_cdf((j + .5) / (count // 2))
            tr, sub = [y], 14
            for i in range(steps * sub):
                h, t0 = T / steps / sub, i * T / steps / sub
                k1 = vel(y, t0)
                y += h * vel(y + h * k1 / 2, t0 + h / 2)
                if (i + 1) % sub == 0:
                    tr.append(y)
            out.append(tr)
    rnd.shuffle(out)
    return out


# ---------------------------------------------------------------- project cards

CW, CH = 413, 178
PW, PH = 276, 196


def chips(t, kinds, right):
    out = ""
    for k in reversed(kinds):
        c, w = t.get(k.lower(), t["mute"]), width(k, 11.5) + 16
        right -= w
        out += (f'<rect x="{n(right)}" y="20" width="{n(w)}" height="20" rx="10" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-opacity=".35"/>'
                + text(k, right + 8, 34, 11.5, c))
        right -= 6
    return out


def card(t, title, line, kinds, css, art, w=CW, h=CH):
    return svg(w, h, f"{title}: {' '.join(line) if isinstance(line, tuple) else line}", css,
               f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>'
               + text(title, 20, 36, 20, t["fg"], "head", -.01) + chips(t, kinds, w - 20)
               + "".join(text(v, 20, 60 + i * 19, 14.5, t["mute"]) for i, v in enumerate(line if isinstance(line, tuple) else (line,))) + art)


def card_portpilot(t):
    css = ("@keyframes on{0%,100%{opacity:1}50%{opacity:.35}}.on{animation:on 2.4s ease-in-out infinite}"
           "@keyframes dup{0%,20%{opacity:0;transform:translateX(24px)}28%,46%{opacity:1;transform:none}52%,100%{opacity:0;transform:translateX(-26px)}}"
           ".dup{opacity:0;animation:dup 8s ease-in-out infinite}"
           "@keyframes hit{0%,52%{stroke-opacity:0}57%,72%{stroke-opacity:1}84%,100%{stroke-opacity:0}}.hit{stroke-opacity:0;animation:hit 8s linear infinite}")
    art, y = "", 78
    for i, (port, app, who) in enumerate(((":3000", "shop", "you"), (":5173", "docs", "Claude"), (":8080", "api", "you"))):
        yy = y + i * 28
        cls = ' class="hit"' if i == 0 else ' stroke-opacity="0"'
        art += (f'<rect x="20" y="{yy}" width="186" height="23" rx="5" fill="{t["bg"]}"/>'
                f'<rect{cls} x="20" y="{yy}" width="186" height="23" rx="5" fill="none" stroke="{EYE}" stroke-width="1.500"/>'
                f'<circle class="on" style="animation-delay:-{i * .8}s" cx="33" cy="{yy + 11.5}" r="3.500" fill="{t["green"]}"/>'
                + text(port, 45, yy + 16, 12.5, t["fg"]) + text(app, 96, yy + 16, 12.5, t["mute"])
                + text(who, 196, yy + 16, 12.5, t["mute"], anchor="end"))
    art += (f'<g class="dup"><rect x="207" y="78" width="186" height="23" rx="5" fill="{t["panel"]}" stroke="{t["dim"]}" stroke-dasharray="4 3"/>'
            + text("a second shop? use :3000", 300, 94, 12.5, t["fg"], anchor="middle") + "</g>")
    return card(t, "PortPilot", "Every dev server you have running, and who started it.", ("App", "Plugin", "Extension"), css, art)


def card_cornerman(t):
    css = ("@keyframes fill{0%{transform:scaleX(.05)}52%,58%{transform:scaleX(.84)}64%,100%{transform:scaleX(.05)}}"
           ".fill{transform-origin:20px 0;transform:scaleX(.84);animation:fill 9s ease-in infinite}"
           "@keyframes note{0%,50%{transform:translate(0,-8px);opacity:0}56%,60%{transform:none;opacity:1}72%,92%{transform:translate(-262px,0);opacity:1}100%{transform:translate(-262px,0);opacity:0}}"
           ".note{animation:note 9s ease-in-out infinite}")
    art = (f'<rect x="20" y="82" width="373" height="10" rx="5" fill="{t["bg"]}" stroke="{t["line"]}" stroke-width=".8"/>'
           f'<rect class="fill" x="20" y="82" width="373" height="10" rx="5" fill="{EYE}"/>'
           f'<path d="M334 77v20" stroke="{t["fg"]}" stroke-width="1.500" stroke-dasharray="3 2"/>')
    bits = "".join(f'<rect x="{294}" y="{122 + i * 8}" width="{w}" height="3" rx="1.500" fill="{t["dim"]}"/>' for i, w in enumerate((66, 52, 60)))
    art += (f'<g class="note"><rect x="282" y="110" width="100" height="48" rx="6" fill="{t["bg"]}" stroke="{EYE}" stroke-width="1.300"/>{bits}</g>')
    return card(t, "Cornerman", "Carries a long Claude Code chat into a fresh one.", ("Plugin", "Extension"), css, art)


def card_questlog(t):
    css, art = ["@keyframes need{0%,22%{opacity:0}25%,55%{opacity:1}58%,100%{opacity:0}}.need{opacity:0;animation:need 10s linear infinite}"], ""
    plans = (("fix login", 5, 1, 0), ("new pricing page", 6, 3, 1), ("search index", 4, 2, 2))
    for i, (name, steps, base, off) in enumerate(plans):
        y = 78 + i * 28
        art += f'<rect x="20" y="{y}" width="373" height="23" rx="5" fill="{t["bg"]}"/>' + text(name, 32, y + 16, 12.5, t["fg"])
        sw = 150 / steps
        for s in range(steps):
            x = 232 + s * sw
            art += f'<rect x="{n(x)}" y="{y + 9}" width="{n(sw - 4)}" height="5" rx="2.500" fill="{t["dim"]}"/>'
            if s < base:
                art += f'<rect x="{n(x)}" y="{y + 9}" width="{n(sw - 4)}" height="5" rx="2.500" fill="{EYE}"/>'
            else:
                a = (14, 62, 76)[s - base] if i == 1 else 8 + (s - base + 1) * 60 / (steps - base + 1) + off * 4
                css.append(kf(f"s{i}{s}", [(0, "opacity:0"), (a, "opacity:0"), (a + 2, "opacity:1"), (94, "opacity:1"), (100, "opacity:0")])
                           + f".s{i}{s}{{opacity:0;animation:s{i}{s} 10s linear infinite}}")
                art += f'<rect class="s{i}{s}" x="{n(x)}" y="{y + 9}" width="{n(sw - 4)}" height="5" rx="2.500" fill="{EYE}"/>'
    art += f'<g class="need"><circle cx="150" cy="117.500" r="4" fill="{t["red"]}"/>' + text("needs you", 160, 122, 12.5, t["red"]) + "</g>"
    return card(t, "Questlog", "Shows what every Claude Code session is doing.", ("Plugin", "Extension"), "".join(css), art)


def product_alight(t):
    whites, ww, x0, y0, h = 12, 236 / 12, 20, 98, 78
    semis = [0, 2, 4, 5, 7, 9, 11]
    pos = {}
    for i in range(whites):
        pos[semis[i % 7] + 12 * (i // 7)] = ("w", x0 + i * ww)
    for o in range(2):
        for s, after in ((1, 0), (3, 1), (6, 3), (8, 4), (10, 5)):
            if o * 7 + after + 1 >= whites:
                continue
            pos[s + 12 * o] = ("b", x0 + (o * 7 + after + 1) * ww - 5.5)
    chords = ((0, 12, 16, 19), (7, 11, 14, 19), (9, 12, 16), (5, 9, 12, 17))  # C, G, Am, F
    css = []
    for c in range(4):
        a = c * 25
        fr = [(0, "opacity:0"), (a, "opacity:0"), (a + 1.5, "opacity:1"), (a + 20, "opacity:.85"), (a + 24.5, "opacity:0"), (100, "opacity:0")]
        fr = fr[1:] if c == 0 else fr
        css.append(kf(f"c{c}", fr) + f".c{c}{{opacity:{1 if c == 0 else 0};animation:c{c} 9.600s linear infinite}}")

    def lit(kind):
        out = ""
        for c, ch in enumerate(chords):
            for note in ch:
                k, x = pos[note]
                if k == kind:
                    out += f'<rect class="c{c}" x="{n(x + 1.200)}" y="{y0}" width="{n(ww - 2.400)}" height="{h - 1}" rx="3" fill="{EYE}"/>'
        return out
    w = "".join(f'<rect x="{n(x + .7)}" y="{y0}" width="{n(ww - 1.400)}" height="{h}" rx="3" fill="{t["key"]}" stroke="{t["line"]}" stroke-width=".8"/>'
                for k, x in pos.values() if k == "w")
    b = "".join(f'<rect x="{n(x)}" y="{y0 - 1}" width="11" height="47" rx="2" fill="{t["black"]}"/>' for k, x in pos.values() if k == "b")
    return card(t, "Alight", ("Piano chords one at a time,", "with the keys lit."), ("App",), "".join(css), w + lit("w") + b, PW, PH)


def product_azureprep(t):
    css = ("@keyframes pick{0%,18%{opacity:0;transform:none}22%,34%{opacity:1;transform:none}40%,54%{opacity:1;transform:translateY(38px)}58%,100%{opacity:0;transform:translateY(38px)}}"
           ".pick{opacity:0;animation:pick 8s ease-in-out infinite}"
           "@keyframes right{0%,55%{opacity:0}59%,92%{opacity:1}97%,100%{opacity:0}}.right{opacity:0;animation:right 8s linear infinite}"
           "@keyframes tick{0%,57%{stroke-dashoffset:16}66%,100%{stroke-dashoffset:0}}.tick{animation:tick 8s ease-out infinite}")
    art = ""
    for i, (letter, w) in enumerate(zip("ABCD", (118, 146, 128, 98))):
        y = 97 + i * 19
        art += (f'<rect x="20" y="{y}" width="236" height="16" rx="4" fill="{t["bg"]}"/>' + text(letter, 28, y + 12, 11, t["mute"])
                + f'<rect x="46" y="{y + 6.5}" width="{w}" height="4" rx="2" fill="{t["dim"]}"/>')
    art += (f'<rect class="pick" x="20" y="97" width="236" height="16" rx="4" fill="none" stroke="{EYE}" stroke-width="1.600"/>'
            f'<g class="right"><rect x="20" y="135" width="236" height="16" rx="4" fill="{t["green"]}" fill-opacity=".16" stroke="{t["green"]}" stroke-width="1.600"/>'
            f'<path class="tick" d="M236 143l4 4 7-8" fill="none" stroke="{t["green"]}" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="16"/></g>')
    return card(t, "AzurePrep", ("Practice exams for Azure and", "Microsoft certifications."), ("App",), css, art, PW, PH)


def product_tagsheet(t):
    css = ["@keyframes sig{0%,24%{opacity:1}28%,72%{opacity:.18}76%,100%{opacity:1}}.sig{animation:sig 9s linear infinite}"
           "@keyframes off{0%,25%{opacity:0}29%,71%{opacity:1}75%,100%{opacity:0}}.off{opacity:0;animation:off 9s linear infinite}"]
    art = ""
    for i, name in enumerate(("Drill", "Extension lead", "Angle grinder")):
        y, a = 118 + i * 21, 12 + i * 22
        css.append(kf(f"t{i}", [(0, "opacity:0;transform:scale(1.5)"), (a, "opacity:0;transform:scale(1.5)"), (a + 3, "opacity:1;transform:none"),
                                (94, "opacity:1;transform:none"), (100, "opacity:0;transform:none")])
                   + f".t{i}{{transform-box:fill-box;transform-origin:center;animation:t{i} 9s ease-out infinite}}")
        art += (f'<rect x="20" y="{y}" width="236" height="17" rx="4" fill="{t["bg"]}"/>' + text(name, 29, y + 12.5, 11.5, t["fg"])
                + f'<g class="t{i}"><rect x="212" y="{y + 2}" width="38" height="13" rx="3" fill="{t["green"]}"/>' + text("PASS", 231, y + 12, 9.5, t["bg"], anchor="middle") + "</g>")
    bars = "".join(f'<rect x="{236 + i * 5}" y="{109 - 3 * (i + 1)}" width="3.500" height="{3 * (i + 1)}" rx="1" fill="{t["fg"]}"/>' for i in range(4))
    art += f'<g class="sig">{bars}</g><g class="off">' + text("No signal, still saving", 20, 109, 11.5, t["hot"]) + "</g>"
    return card(t, "TagSheet", ("Test and tag results on a", "phone, with or without signal."), ("App",), "".join(css), art, PW, PH)


def card_bohm(t):
    dur, x0, x1, yc, sc = 12, 96, 356, 120, 8.6
    paths = bohm_paths(36, 40)
    css = [f"@keyframes go{{0%{{stroke-dashoffset:22;opacity:1}}30%{{stroke-dashoffset:-1000;opacity:1}}30.010%,100%{{stroke-dashoffset:-1000;opacity:0}}}}"
           f".d{{animation:go {dur}s linear infinite;opacity:0}}"]
    lines = dots = marks = ""
    for i, p in enumerate(paths):
        pts = [(x0 + (x1 - x0) * j / (len(p) - 1), yc + sc * y) for j, y in enumerate(p)]
        d = f"M20 {n(pts[0][1])}L" + " ".join(f"{n(x)} {n(y)}" for x, y in pts)
        lines += f'<path d="{d}"/>'
        delay = i / len(paths) * dur * .6
        dots += f'<path class="d" pathLength="1000" stroke-dasharray="22 2000" style="animation-delay:{n(delay)}s" d="{d}"/>'
        hit = (delay + dur * .295) / dur * 100
        css.append(kf(f"h{i}", [(0, "opacity:0"), (hit, "opacity:0"), (hit + .3, "opacity:1"), (96, "opacity:1"), (100, "opacity:0")])
                   + f".h{i}{{animation:h{i} {dur}s linear infinite}}")
        marks += f'<circle class="h{i}" cx="{n(x1 + 8 + random.Random(i).random() * 26)}" cy="{n(pts[-1][1])}" r="1.900"/>'
    g = sc * .5
    wall = "".join(f'<rect x="{x0 - 4}" y="{n(a)}" width="4" height="{n(b - a)}" rx="1.500"/>' for a, b in
                   ((74, yc - sc - g), (yc - sc + g, yc + sc - g), (yc + sc + g, 166)))
    clip = '<defs><clipPath id="k"><rect x="20" y="72" width="373" height="96"/></clipPath></defs>'
    return card(t, "Double slit", "Particles riding Bohm’s pilot wave.", ("App",), "".join(css),
                f'{clip}<g clip-path="url(#k)"><g fill="none" stroke="{t["dim"]}" stroke-width=".8">{lines}</g>'
                f'<g fill="none" stroke="{EYE}" stroke-width="2.300" stroke-linecap="round">{dots}</g><g fill="{t["hot"]}">{marks}</g></g>'
                f'<g fill="{t["fg"]}">{wall}</g>')


def card_echoes(t):
    rnd, css, art = random.Random(11), [], ""
    css.append("@keyframes rip{0%{transform:scale(.02);opacity:.9}38%,100%{transform:scale(1);opacity:0}}"
               ".rip{transform-origin:44px 119px;opacity:0;animation:rip 7s ease-out infinite}")
    hits = {(1, 3), (4, 1), (6, 4)}
    k = 0
    for col in range(8):
        for row in range(6):
            x, y, w = 84 + col * 39.5, 82 + row * 14, 14 + rnd.random() * 17
            art += f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="4" rx="2" fill="{t["dim"]}"/>'
            if (col, row) in hits:
                a = math.hypot(x - 44, y - 119) / 360 * 38 * .62
                css.append(kf(f"r{k}", [(0, "opacity:0"), (a, "opacity:0"), (a + 3, "opacity:1"), (80, "opacity:1"), (92, "opacity:0"), (100, "opacity:0")])
                           + f".r{k}{{animation:r{k} 7s linear infinite}}")
                art += (f'<g class="r{k}"><rect x="{n(x - 4)}" y="{n(y - 4)}" width="{n(w + 8)}" height="12" rx="6" fill="{EYE}" opacity=".22"/>'
                        f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="4" rx="2" fill="{EYE}"/></g>')
                k += 1
    ring = "".join(f'<circle class="rip" style="animation-delay:{d}s" cx="44" cy="119" r="360" fill="none" stroke="{EYE}" stroke-width="{w}"/>'
                   for d, w in ((0, 3), (.25, 1.5)))
    glass = f'<g fill="none" stroke="{t["fg"]}" stroke-width="2.600" stroke-linecap="round"><circle cx="42" cy="117" r="9"/><path d="M49 124l8 8"/></g>'
    clip = '<defs><clipPath id="k"><rect x="20" y="72" width="373" height="96"/></clipPath></defs>'
    return card(t, "claude-echoes", "Search every Claude Code chat by meaning.", ("Self-hosted",), "".join(css), clip + art + f'<g clip-path="url(#k)">{ring}</g>' + glass)


def card_550(t):
    sx, sy, foc = 150, 120, 352
    css = ["@keyframes ray{from{stroke-dashoffset:0}to{stroke-dashoffset:-240}}.ray{animation:ray 5s linear infinite}"
           "@keyframes ring{0%,100%{transform:scale(.92);opacity:.65}50%{transform:scale(1.06);opacity:1}}"
           f".ring{{transform-origin:{foc}px {sy}px;animation:ring 5s ease-in-out infinite}}"]
    rays = ""
    for j, b in enumerate((19, 25, 32)):
        for s in (-1, 1):
            d = f"M20 {sy + s * b}H{sx - 18}Q{sx + 6} {sy + s * b} {sx + 30} {n(sy + s * b * .86)}L{foc} {sy}"
            rays += (f'<path d="{d}" stroke="{t["dim"]}" stroke-width=".9"/>'
                     f'<path class="ray" style="animation-delay:-{j * .7}s" d="{d}" stroke="{EYE}" stroke-width="1.700" stroke-linecap="round" stroke-dasharray="26 214"/>')
    art = (f'<defs><radialGradient id="s"><stop offset=".25" stop-color="{EYE}" stop-opacity=".55"/><stop offset="1" stop-color="{EYE}" stop-opacity="0"/></radialGradient></defs>'
           f'<g fill="none">{rays}</g><circle cx="{sx}" cy="{sy}" r="34" fill="url(#s)"/><circle cx="{sx}" cy="{sy}" r="14" fill="{EYE}"/>'
           f'<g class="ring"><circle cx="{foc}" cy="{sy}" r="17" fill="{t["panel"]}" stroke="{EYE}" stroke-width="3.500"/><circle cx="{foc}" cy="{sy}" r="5" fill="#4f9cf9"/></g>')
    return card(t, "550 AU", "The Sun as a telescope, simulated with real physics.", ("App",), "".join(css), art)


def card_alight(t):
    whites, x0, y0, h = 20, 20, 78, 80
    ww, left, semis = 373 / whites, "#5b9ab8", [0, 2, 4, 5, 7, 9, 11]
    at = {semis[i % 7] + 12 * (i // 7): x0 + i * ww for i in range(whites)}
    # each chord: two notes in the left hand together, then three in the right, one after another
    chords = (((0, 7), (16, 19, 24)), ((7, 14), (19, 23, 26)), ((9, 16), (21, 24, 28)), ((5, 12), (17, 21, 24)))
    css, lit = [], ""
    for c, hands in enumerate(chords):
        for hand, notes in enumerate(hands):
            for i, note in enumerate(notes):
                a, name = c * 25 + hand * (4 + i * 4), f"k{c}{hand}{i}"
                fr = [(0, "opacity:0"), (a, "opacity:0"), (a + 1, "opacity:1"), (c * 25 + 22, "opacity:.85"), (c * 25 + 24.5, "opacity:0"), (100, "opacity:0")]
                css.append(kf(name, fr[1:] if a == 0 else fr) + f".{name}{{opacity:{int(c == 0)};animation:{name} 11s linear infinite}}")
                lit += (f'<rect class="{name}" x="{n(at[note] + 1.2)}" y="{y0}" width="{n(ww - 2.4)}" height="{h - 1}" rx="3" '
                        f'fill="{EYE if hand else left}"/>')
    w = "".join(f'<rect x="{n(x + .7)}" y="{y0}" width="{n(ww - 1.4)}" height="{h}" rx="3" fill="{t["key"]}" stroke="{t["line"]}" stroke-width=".8"/>'
                for x in at.values())
    b = "".join(f'<rect x="{n(x0 + (i + 1) * ww - 5.5)}" y="{y0 - 1}" width="11" height="48" rx="2" fill="{t["black"]}"/>'
                for i in range(whites - 1) if i % 7 not in (2, 6))
    return card(t, "Alight", "Free piano songs and lessons, with the keys lit.", ("App",), "".join(css), w + lit + b)


def card_cosy(t):
    dur, ground = 9, 156
    tops = ((92, 136, 136), (176, 220, 122), (262, 306, 138))            # platforms: left, right, top
    stops = [(34, ground), (74, ground), (114, 136), (198, 122), (284, 138), (344, ground)]
    hops = [(3, 10, 0), (10, 21, 24), (28, 41, 30), (48, 61, 26), (68, 78, 18)]  # start %, end %, height
    fr, nuts, css = [(0, f"transform:translate({stops[0][0]}px,{stops[0][1]}px)")], "", []
    for i, (a, z, up) in enumerate(hops):
        (x1, y1), (x2, y2) = stops[i], stops[i + 1]
        for k in range(9):
            u = k / 8
            fr.append((a + (z - a) * u, f"transform:translate({n(x1 + (x2 - x1) * u)}px,{n(y1 + (y2 - y1) * u - 4 * up * u * (1 - u))}px)"))
        if 0 < i < 4:
            mid, x, y = (a + z) / 2, (x1 + x2) / 2 + 6, (y1 + y2) / 2 - up - 12
            css.append(kf(f"n{i}", [(0, "opacity:1;transform:none"), (mid - 1, "opacity:1;transform:none"), (mid + 4, "opacity:0;transform:translateY(-12px)"),
                                    (97, "opacity:0;transform:none"), (100, "opacity:1;transform:none")]) + f".n{i}{{animation:n{i} {dur}s linear infinite}}")
            nuts += f'<circle class="n{i}" cx="{n(x)}" cy="{n(y)}" r="4.5" fill="{EYE}"/>'
    end = f"transform:translate({stops[-1][0]}px,{stops[-1][1]}px)"
    css.append(kf("hop", fr + [(100, end)]) + f".hop{{{end};animation:hop {dur}s linear infinite}}"
               + kf("show", [(0, "opacity:0"), (3, "opacity:1"), (94, "opacity:1"), (98, "opacity:0"), (100, "opacity:0")])
               + f".show{{animation:show {dur}s linear infinite}}"
               + kf("flag", [(0, "transform:translateY(24px)"), (78, "transform:translateY(24px)"), (84, "transform:none"), (95, "transform:none"), (100, "transform:translateY(24px)")])
               + f".flag{{animation:flag {dur}s ease-out infinite}}"
               "@keyframes tail{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(12deg)}}.tail{transform-origin:-9px -7px;animation:tail 1.1s ease-in-out infinite}")
    land = f'<rect x="20" y="{ground}" width="373" height="6" rx="3" fill="{t["dim"]}"/>'
    land += "".join(f'<rect x="{a}" y="{y}" width="{b - a}" height="6" rx="3" fill="{t["dim"]}"/>' for a, b, y in tops)
    pole = (f'<g class="flag"><path d="M373 101h-19l5 7-5 7h19z" fill="{EYE}"/></g>'
            f'<path d="M374 {ground}V98" stroke="{t["mute"]}" stroke-width="2.5" stroke-linecap="round"/>')
    c, rim = t["cat"], f'stroke="{t["rim"]}" stroke-opacity="{t["rim_o"]}" stroke-width="1"'
    cat = (f'<g class="show"><g class="hop"><path class="tail" d="M-9 -7q-9 -2 -7 -13" fill="none" stroke="{t["rim"]}" stroke-width="3.6" stroke-linecap="round"/>'
           f'<path d="M-11 0v-6q0 -8 9 -8h8q6 0 6 7v7h-4v-4h-11v4z" fill="{c}" {rim}/>'
           f'<path d="M2 -21l1 -8 5 4h5l5 -4 1 8q1 10 -8.500 10t-8.500 -10z" fill="{c}" {rim}/>'
           f'<circle cx="8" cy="-19.500" r="1.500" fill="{EYE}"/><circle cx="14" cy="-19.500" r="1.500" fill="{EYE}"/>'
           '<ellipse cx="11" cy="-14.500" rx="3.400" ry="2.400" fill="#fff"/></g></g>')
    return card(t, "Cosy Arcade", "Four small browser games for young children.", ("App",), "".join(css), land + pole + nuts + cat)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2:
        raw = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        cal = raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        made = {"rooftops": lambda t: rooftops(t, cal)}
    else:
        made = {"header": header_firefly, "product-azureprep": product_azureprep, "product-tagsheet": product_tagsheet,
                "product-alight": product_alight, "card-portpilot": card_portpilot, "card-cornerman": card_cornerman,
                "card-questlog": card_questlog, "card-bohm": card_bohm, "card-echoes": card_echoes, "card-550au": card_550,
                "card-alight": card_alight, "card-cosyarcade": card_cosy}
    for name, fn in made.items():
        for theme, t in THEMES.items():
            s = fn(t)
            (out / f"{name}-{theme}.svg").write_text(s, encoding="utf-8", newline="\n")
            if theme == "dark":
                print(f"{name}: {len(s.encode()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
