"""Rebuild the two merged panels that do not change daily (run by hand after editing a source card):
  assets/work.svg     from case-1..4.svg
  assets/tools.svg    from every tool-*.svg tile on the shared 1200x624 toolbox canvas
"""
import glob, os, re
from panels import compose

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets")
rd = lambda n: open(os.path.join(A, n)).read()

G, W, H = 12, 594, 174.24
open(os.path.join(A, "work.svg"), "w").write(compose(
    [(rd(f"case-{i+1}.svg"), (i % 2) * (W + G), (i // 2) * (H + G), W, H) for i in range(4)], 1200, 361))

base, tiles = None, []
for f in sorted(glob.glob(os.path.join(A, "tool-*.svg"))):
    s = open(f).read()
    if '<rect width="1200" height="624"' not in s: continue      # older standalone icons
    cut = s.rfind("<line"); cut = s.index("/>", cut) + 2
    base = base or s[:cut]
    tiles.append(s[cut:].rsplit("</svg>", 1)[0])
base = re.sub(r"<svg[^>]*>", '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="624" viewBox="0 0 1200 624">', base, count=1)
open(os.path.join(A, "tools.svg"), "w").write(base + "".join(tiles) + "</svg>")
print("work.svg, tools.svg:", len(tiles), "tools")
