"""Rebuild the panels that do not change daily (run by hand):
  hero.svg, wiki-card.svg, work.svg, tools.svg, endcard.svg
The tool icons are read from the tool-*.svg tiles; the carved art is in art/.
"""
import base64, glob, os, re
from lab import A, HERE, BG, BORDER, DIM, FG, GLYPHS, LINE, MUTED, chip, cut, panel, svg
from panels import compose


SCREEN = 'style="mix-blend-mode:screen"'      # drops the art's black background


def art(name, x, y, w, h, extra=""):
    data = base64.b64encode(open(os.path.join(HERE, "art", name), "rb").read()).decode()
    return f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{w}" height="{h}" {extra}/>'


def matrix(text, x0, y0, px, ident, glint=False):
    """Dot-matrix lettering cut from polished silver: each font pixel is a 3x3 cluster of dots."""
    p = px / 3; path = ""; x = 0
    for ch in text:
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for c, on in enumerate(row):
                if on: path += f"M{x+c*px:g} {r*px:g}h{px:g}v{px:g}h-{px:g}z"
        x += (len(g[0]) + 1) * px
    w, h = x, 7 * px
    move = (f'<linearGradient id="{ident}g"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<rect class="glint" y="0" x="-160" width="160" height="{h}" fill="url(#{ident}g)"/>' if glint else "")
    return (f'<g transform="translate({x0},{y0})"><defs><pattern id="{ident}d" width="{p:g}" height="{p:g}" patternUnits="userSpaceOnUse"><circle cx="{p/2:g}" cy="{p/2:g}" r="{p*.46:g}" fill="#fff"/></pattern>'
            f'<mask id="{ident}m" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><path d="{path}" fill="url(#{ident}d)"/></mask></defs>'
            f'<g mask="url(#{ident}m)"><rect width="{w}" height="{h}" fill="url(#sv)"/>{move}</g></g>')


def fade(ident, x, w, solid):
    """Art fades to black on its left side, so no lines sit behind the words."""
    return (f'<linearGradient id="{ident}f"><stop offset="0" stop-color="#000"/><stop offset="{solid}" stop-color="#fff"/></linearGradient>'
            f'<mask id="{ident}" maskUnits="userSpaceOnUse" x="{x}" y="0" width="{w}" height="600"><rect x="{x}" width="{w}" height="600" fill="url(#{ident}f)"/></mask>')


def frame(w, h, inner, ident="cl"):
    return (f'<clipPath id="{ident}"><path d="{cut(1, 1, w-2, h-2)}"/></clipPath><g clip-path="url(#{ident})"><rect width="{w}" height="{h}" fill="{BG}"/>{inner}</g>'
            f'<path d="{cut(1, 1, w-2, h-2)}" fill="none" stroke="{BORDER}" stroke-width="1.5"/><path d="M15 3H{w-15}" stroke="#e0f0ff" stroke-opacity=".28" stroke-width="1.5"/>')


def label(x, y, t, size=13, fill=DIM):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="700" fill="{fill}" letter-spacing="2.5">{t}</text>'


def hero():
    w, h = 1200, 480
    aw = round(h * 1160 / 980); x = w - aw
    b = fade("fa", x, aw, .3) + f'<g mask="url(#fa)">{art("marcus-melt.png", x, 0, aw, h)}</g>'
    ch = 162; cw = round(ch * 280 / 330)
    b += art("crest.png", 504, 22, cw, ch, SCREEN) + label(48, 62, "RATLABS") + matrix("MICK", 48, 100, 10.8, "a", True) + matrix("DONAHUE", 48, 194, 10.8, "b", True)
    b += f'<text x="48" y="332" font-size="29" fill="{FG}">AI automation builder</text><path d="M48 356H640" stroke="{BORDER}"/>'
    b += f'<text x="48" y="388" font-size="18" fill="{MUTED}">Unethical science. Undeniable results.</text>'
    b += f'<text x="48" y="418" font-size="18" fill="{MUTED}">agents · RAG · model routing · guardrails · evals</text>'
    return svg(w, h, frame(w, h, b), ".glint{animation:gl 9s ease-in-out infinite}@keyframes gl{0%,55%{transform:translateX(0)}100%{transform:translateX(960px)}}")


def wiki():
    w, h = 1200, 270
    aw = round(h * 577 / 440); x = w - aw
    b = f'<path d="{cut(1, 1, w-2, h-2)}" fill="url(#pg)"/>' + fade("fa", x, aw, .3) + f'<rect x="{x-140}" width="{aw+140}" height="{h}" fill="url(#bk)"/><linearGradient id="bk"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset=".4" stop-color="{BG}"/></linearGradient><g mask="url(#fa)">{art("paris.png", x, 0, aw, h)}</g>'
    b += label(40, 48, "FEATURED BUILD · NEW · OPEN SOURCE") + matrix("WIKI ENGINE", 40, 68, 6.6, "a", True)
    b += f'<text x="40" y="153" font-size="20" font-weight="700" fill="{FG}">Drop in documents. Any agent builds a clean, linked wiki.</text>'
    b += f'<text x="40" y="180" font-size="14" fill="{MUTED}">People read it in Obsidian, Notion or SharePoint. Teams asks it through Copilot Studio or Foundry.</text>'
    x = 40
    for c in ["any agent", "obsidian", "notion", "sharepoint", "teams agent", "self-maintaining"]:
        cw, s = chip(x, 204, c); b += s; x += cw + 8
    return svg(w, h, frame(w, h, b), ".glint{animation:gl 11s ease-in-out infinite}@keyframes gl{0%,60%{transform:translateX(0)}100%{transform:translateX(900px)}}")


def case(i):
    s = re.sub(r"<style>.*?</style>", "", open(os.path.join(A, f"case-{i}.svg")).read(), flags=re.S)
    t = [re.sub(r"<tspan.*?</tspan>", "", x).strip() for x in re.findall(r"<text[^>]*>(.*?)</text>", s)]
    head, title, rows = t[0], t[1], list(zip(t[2::2], t[3::2]))
    b = panel(600, 176) + label(26, 36, head) + f'<text x="26" y="67" font-size="23" font-weight="700" fill="{FG}">{title}</text>'
    for k, (a, c) in enumerate(rows):
        y = 100 + k * 26; last = k == len(rows) - 1
        b += label(26, y, a, 11) + f'<text x="112" y="{y}" font-size="14.5" fill="{FG if last else MUTED}">{c}</text>'
    return svg(600, 176, b)


def tools():
    b = '<filter id="gy" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values=".42 .72 .34 0 .1 .42 .73 .35 0 .11 .43 .74 .36 0 .13 0 0 0 1 0"/></filter>' + panel(1200, 624)
    b += '<filter id="lt2"><feColorMatrix type="matrix" values="-1 0 0 0 1  0 -1 0 0 1  0 0 -1 0 1  0 0 0 1 0"/></filter>'
    b += "".join(f'<line x1="24" y1="{y}" x2="1176" y2="{y}" stroke="{LINE}"/>' for y in (156, 312, 468))
    n = 0
    for f in sorted(glob.glob(os.path.join(A, "tool-*.svg"))):
        s = open(f).read()
        if '<rect width="1200" height="624"' not in s: continue      # older standalone icons
        tile = s[s.index("/>", s.rfind("<line")) + 2:].rsplit("</svg>", 1)[0].replace(' filter="url(#lg)"', "").replace("#f4f4f5", MUTED)
        cutat = tile.rindex("<text"); b += f'<g filter="url(#gy)">{tile[:cutat]}</g>{tile[cutat:]}'; n += 1
    print(n, "tools")
    return svg(1200, 624, b)


def endcard():
    w, h = 1200, 440
    sh = 418; sw = round(sh * 695 / 619); rw = 590; rh = round(rw * 212 / 729)
    b = (f'<pattern id="hl" width="14" height="6" patternUnits="userSpaceOnUse"><path d="M1 2l7 1" stroke="#8a95a6" stroke-opacity=".22"/></pattern>' + fade("fa", 0, w, .75)
         + f'<rect width="{w}" height="{h}" fill="url(#hl)" mask="url(#fa)"/>'
         + art("skeleton.png", w - sw - 40, h - sh, sw, sh, SCREEN) + art("site-rat.png", 40, h - rh - 34, rw, rh, SCREEN))
    b += matrix("MICK DONAHUE", 40, 44, 5.4, "a", True)
    b += f'<text x="40" y="122" font-size="20" fill="{FG}">Thanks for stopping by the lab.</text><text x="40" y="152" font-size="15" fill="{MUTED}">ratlabs.tech · mickdonahue.io · @shiftmick</text>'
    return svg(w, h, frame(w, h, b), ".glint{animation:gl 10s ease-in-out infinite}@keyframes gl{0%,60%{transform:translateX(0)}100%{transform:translateX(900px)}}")


if __name__ == "__main__":
    G, W, H = 12, 594, 174.24
    out = {"hero.svg": hero(), "wiki-card.svg": wiki(), "tools.svg": tools(), "endcard.svg": endcard(),
           "work.svg": compose([(case(i + 1), (i % 2) * (W + G), (i // 2) * (H + G), W, H) for i in range(4)], 1200, 361)}
    for n, s in out.items():
        open(os.path.join(A, n), "w").write(s); print(n, len(s) // 1024, "KB")
