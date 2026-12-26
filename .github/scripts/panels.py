"""Merge several SVG cards into one image, so the README needs one request instead of many."""
import re

FONT_RE = re.compile(r"@font-face\{.*?\}")


def compose(cards, w, h):
    """cards: [(svg_text, x, y, width, height)]. Ids are prefixed per card; the font is embedded once."""
    font, css, out = "", [], []
    for i, (s, x, y, cw, ch) in enumerate(cards):
        p = f"c{i}-"
        for st in re.findall(r"<style>(.*?)</style>", s, re.S):
            font = font or "".join(FONT_RE.findall(st))
            rest = FONT_RE.sub("", st)
            if rest not in css: css.append(rest)
        s = re.sub(r"<style>.*?</style>", "", s, flags=re.S)
        s = re.sub(r'\bid="', f'id="{p}', s)
        s = s.replace("url(#", f"url(#{p}").replace('href="#', f'href="#{p}')
        vb = re.search(r'viewBox="([^"]+)"', s).group(1)
        body = re.sub(r"^.*?<svg[^>]*>", "", s, count=1, flags=re.S).rsplit("</svg>", 1)[0]
        out.append(f'<svg x="{x}" y="{y}" width="{cw}" height="{ch}" viewBox="{vb}">{body}</svg>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>{font}{"".join(css)}</style>{"".join(out)}</svg>')
