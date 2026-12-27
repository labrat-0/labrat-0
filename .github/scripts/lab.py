"""Daily refresh for the profile README, in the .darkroom carved silver style.

Writes, from public data only:
  assets/live.svg       one panel: pitch, live numbers, skill chips, Rat Radar card, Apify card
  assets/contrib.svg    contribution grid; the pixel rat walks under it and lights up each column
and rewrites the README text between <!-- LATEST:START --> and <!-- LATEST:END --> (the three newest
write-ups, blog + external) plus the live panel's alt text, so the numbers survive a failed image.

Only big, true numbers are shown (rounded down: 653 -> 650+). If a source fails, the last
good value in assets/lab-data.json is kept, so the page never shows a zero.
"""
import base64, datetime as dt, json, math, os, re, urllib.request
from panels import compose

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "assets")
# Carved silver (.darkroom): black, bone and steel. Color only where it means something.
BG, PANEL, BORDER, LINE = "#06080b", "#0c0f14", "#39424f", "#1b222d"
FG, MUTED, DIM = "#edf3fb", "#c9d2de", "#8a95a6"
UP, WARN, HOT, DOWN = "#7ad48a", "#e0b35a", "#ff9a5a", "#ff6b5a"
CUT = 13      # corner cut; shows as about 9 px at the README's width
FONT = base64.b64encode(open(os.path.join(HERE, "jbm.woff2"), "rb").read()).decode()
CSS = f"@font-face{{font-family:'JBM';src:url(data:font/woff2;base64,{FONT}) format('woff2');font-weight:100 800}}text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}"
DOTS = ('<pattern id="d" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r=".8" fill="#e0f0ff" opacity=".09"/></pattern>'
        '<linearGradient id="pg" x2="0" y2="1"><stop offset="0" stop-color="#1c222d"/><stop offset=".55" stop-color="#11151c"/><stop offset="1" stop-color="#0b0e13"/></linearGradient>'
        '<linearGradient id="sv" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".48" stop-color="#c9d2de"/><stop offset=".52" stop-color="#8a95a6"/><stop offset="1" stop-color="#edf3fb"/></linearGradient>')
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
RAT = json.load(open(os.path.join(HERE, "rat.json")))
GLYPHS = json.load(open(os.path.join(HERE, "glyphs.json")))


def dots(text, x0, y0, pitch, fill, per=3):
    """Fine dot-matrix text like ratlabs.tech: each font pixel is a per x per cluster of small dots."""
    out = []; x = x0; r = pitch * 0.47
    for ch in text.upper():
        g = GLYPHS.get(ch, GLYPHS[" "])
        for ry, row in enumerate(g):
            for rx, on in enumerate(row):
                if not on: continue
                for sy in range(per):
                    for sx in range(per):
                        out.append(f'<circle cx="{x + (rx*per+sx+.5)*pitch:.1f}" cy="{y0 + (ry*per+sy+.5)*pitch:.1f}" r="{r:.2f}"/>')
        x += (len(g[0]) + 1) * per * pitch
    return f'<g fill="{fill}">{"".join(out)}</g>'
UA = {"User-Agent": "profile-refresh/1.0"}
# Posts published elsewhere that should show up in the write-ups list
EXTERNAL = [{"title": "How AI agents misread your Apify Actor's input schema", "date": "2026-09-30",
             "url": "https://blog.apify.com/reddit-actor-ai-agent-input-schema/", "pill": "PUBLISHED ON THE APIFY BLOG"}]
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def svg(w, h, body, style=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DOTS}</defs><style>{CSS}{style}{RM}</style>{body}</svg>'


def cut(x, y, w, h, c=CUT):
    return f"M{x+c} {y}H{x+w-c}L{x+w} {y+c}V{y+h-c}L{x+w-c} {y+h}H{x+c}L{x} {y+h-c}V{y+c}Z"


def panel(w, h):
    """Steel plate: cut corners, silver edge, a lit top edge and a fine dot grid."""
    return (f'<path d="{cut(1, 1, w-2, h-2)}" fill="url(#pg)" stroke="{BORDER}" stroke-width="1.5"/>'
            f'<path d="{cut(1, 1, w-2, h-2)}" fill="url(#d)"/>'
            f'<path d="M{CUT+2} 3H{w-CUT-2}" stroke="#e0f0ff" stroke-opacity=".28" stroke-width="1.5"/>')


def chip(x, y, label, size=14, h=30):
    cw = len(label.replace("&amp;", "&")) * size * .62 + 24
    return cw, (f'<path d="{cut(x, y, cw, h, 6)}" fill="{PANEL}" stroke="{BORDER}"/>'
                f'<text x="{x+12:.0f}" y="{y+h/2+size*.35:.1f}" font-size="{size}" fill="{MUTED}">{label}</text>')


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def nice(n):
    if n < 100: return str(n)
    mag = 10 ** (len(str(n)) - 2)
    return f"{(n // mag) * mag:,}+"


def fetch(cache):
    d = dict(cache)
    try:
        s = get("https://ratlabs.tech/radar/api/v1/summary.json"); d["sites"] = int(s["sites_probed"])
        d["verdicts"] = s.get("verdicts", {}); d["countries"] = len(s.get("by_country", {})); d["radar_date"] = s.get("generated", "")
    except Exception as e: print("radar:", e)
    try:
        items = get("https://api.apify.com/v2/store?username=labrat011&limit=200")["data"]["items"]
        runs = sum(i.get("stats", {}).get("totalRuns", 0) for i in items)
        top = sorted(items, key=lambda i: -i.get("stats", {}).get("totalRuns", 0))[:3]
        names = [re.sub(r"\s*[-:|(].*$", "", i.get("title") or i["name"]).strip() for i in top]
        d["top_actors"] = [n if len(n) <= 25 else n[:24].rsplit(" ", 1)[0] + "…" for n in names]
        if runs >= d.get("runs", 0): d["runs"] = runs
        d["actors"] = len(items)
    except Exception as e: print("apify:", e)
    try:
        q = '{user(login:"labrat-0"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}'
        tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        cal = get("https://api.github.com/graphql", json.dumps({"query": q}).encode(),
                  {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        d["contrib_total"] = cal["totalContributions"]
        d["weeks"] = [[x["contributionCount"] for x in w["contributionDays"]] for w in cal["weeks"]]
    except Exception as e: print("github:", e)
    try:
        q2 = ('{user(login:"labrat-0"){repositories(first:30,privacy:PUBLIC,ownerAffiliations:OWNER,isArchived:false,orderBy:{field:PUSHED_AT,direction:DESC})'
              '{nodes{name description defaultBranchRef{target{... on Commit{history(first:8){nodes{message committedDate}}}}}}}}}')
        tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        nodes = get("https://api.github.com/graphql", json.dumps({"query": q2}).encode(),
                    {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})["data"]["user"]["repositories"]["nodes"]
        skip = re.compile(r"^(readme|daily lab refresh|docs?[:(]|chore|merge|remove unused|cache-bust)", re.I)
        best = None
        for n in nodes:
            if n["name"] == "labrat-0" or not n.get("description"): continue
            for c in ((n.get("defaultBranchRef") or {}).get("target") or {}).get("history", {}).get("nodes", []):
                if skip.search(c["message"].strip()): continue
                if not best or c["committedDate"] > best[0]: best = (c["committedDate"], n["name"], n["description"])
                break
        if best:
            desc = re.sub(r"[^\x20-\x7E·]", "", best[2]).strip(); desc = re.sub(r"\s{2,}", " ", desc)
            cut = desc if len(desc) <= 50 else desc[:50].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            d["now"] = {"repo": best[1], "desc": cut, "date": best[0][:10]}
    except Exception as e: print("now:", e)
    try:
        posts = [{"title": p["title"], "date": p["date"], "url": "https://mickdonahue.io/blog/" + p["filename"].removesuffix(".md") + "/"}
                 for p in get("https://mickdonahue.io/blog/index.json") if p.get("filename")]
        d["posts"] = sorted(posts + EXTERNAL, key=lambda p: p["date"], reverse=True)[:3]
    except Exception as e: print("blog:", e)
    d["updated"] = dt.date.today().isoformat()
    return d


def stats_svg(d):
    w, h = 1200, 276
    nums = [("24/7", "self-hosted agent fleet"), (nice(d.get("sites", 650)), "sites probed weekly"),
            (nice(d.get("runs", 12000)), "runs on my public tools"), (nice(d.get("contrib_total", 3800)), "contributions / 12 mo")]
    chips = ["ai agents", "rag", "model routing", "evals", "guardrails", "microsoft 365", "identity &amp; security"]
    b = panel(w, h) + f'<text x="40" y="52" font-size="21" fill="{FG}">I find the work that eats a team\'s hours and replace it with agents people use.</text>'
    b += f'<line x1="40" y1="76" x2="{w-40}" y2="76" stroke="{LINE}"/>'
    for i, (n, l) in enumerate(nums):
        x = 40 + i * 290
        b += dots(n, x, 96, 1.55, FG) + f'<text x="{x}" y="158" font-size="16" fill="{MUTED}">{l}</text>'
    x = 40
    for c in chips:
        cw, s = chip(x, 180, c); b += s; x += cw + 8
    nw = d.get("now")
    if nw:
        b += f'<line x1="40" y1="228" x2="{w-40}" y2="228" stroke="{LINE}"/><text x="40" y="256" font-size="15" font-weight="700" fill="{DIM}" letter-spacing="2">NOW BUILDING</text>'
        b += f'<text x="190" y="256" font-size="16" fill="{FG}">{esc(nw["repo"])}<tspan fill="{MUTED}">  ·  {esc(nw["desc"])}</tspan></text>'
    b += f'<circle class="p" cx="{w-196}" cy="{252 if nw else 196}" r="3.5" fill="{UP}"/><text x="{w-184}" y="{256 if nw else 200}" font-size="13" fill="{DIM}" letter-spacing="1">LIVE · {d["updated"]}</text>'
    return svg(w, h, b, ".p{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.2}}")


def contrib_svg(d):
    weeks = d.get("weeks") or []
    if not weeks: return None
    cell, gap = 15, 5; ox, oy = 40, 66
    w = ox * 2 + len(weeks) * (cell + gap) - gap; h = oy + 7 * (cell + gap) + 62
    mx = max(1, max(max(wk) for wk in weeks if wk))
    shades = ["#12161d", "#39424f", "#6b7686", "#a9b4c3", "#f4f8ff"]
    T = 40.0; start, end = -120.0, w + 40.0
    style = f".run{{animation:run {T:.0f}s linear infinite}}@keyframes run{{from{{transform:translateX({start:.0f}px)}}to{{transform:translateX({end:.0f}px)}}}}"
    style += f".lit{{opacity:0;animation:lit {T:.0f}s linear infinite}}@keyframes lit{{0%{{opacity:0}}1%{{opacity:.85}}5%{{opacity:0}}100%{{opacity:0}}}}"
    b = panel(w, h) + (f'<text x="{ox}" y="40" font-size="16" font-weight="700" fill="{DIM}" letter-spacing="3">CONTRIBUTIONS / {nice(d.get("contrib_total", 0))} IN 12 MONTHS</text>'
                       f'<text x="{w-ox}" y="40" text-anchor="end" font-size="15" fill="{MUTED}">the rat never clocks out</text>')
    lit = ""
    for i, wk in enumerate(weeks):
        x = ox + i * (cell + gap)
        t = ((x - 96 - start) / (end - start)) * T      # when the rat's nose reaches this column
        for j, c in enumerate(wk):
            lvl = 0 if c == 0 else min(4, 1 + int(4 * math.sqrt(c / mx)))
            y = oy + j * (cell + gap)
            b += f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{shades[lvl]}"/>'
            if c: lit += f'<rect class="lit" style="animation-delay:{t:.2f}s" x="{x-1}" y="{y-1}" width="{cell+2}" height="{cell+2}" fill="none" stroke="#edf3fb" stroke-width="1.8"/>'
    rat = "".join(f'<rect x="{a*3}" y="{bb*3}" width="2.6" height="2.6" fill="{"#f4f8ff" if wt else "#8a95a6"}"/>' for a, bb, wt in RAT)
    b += lit + f'<g class="run"><g transform="translate(0,{oy + 7*(cell+gap) + 4})">{rat}</g></g>'
    return svg(w, h, b, style)


def apify_svg(d):
    w, h = 600, 200
    logo = "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "apify.svg"), "rb").read()).decode()
    b = '<filter id="gy"><feColorMatrix type="saturate" values="0"/></filter>' + panel(w, h)
    b += (f'<path d="{cut(28, 28, 64, 64, 8)}" fill="{PANEL}" stroke="{BORDER}"/><image href="{logo}" x="40" y="40" width="40" height="40" filter="url(#gy)"/>'
        f'<text x="112" y="44" font-size="13" font-weight="700" fill="{DIM}" letter-spacing="2">APIFY DEVELOPER</text>'
        f'<text x="112" y="76" font-size="26" font-weight="700" fill="{FG}">labrat011</text>'
        f'<text x="112" y="98" font-size="14" fill="{MUTED}">Apify Blog author</text>'
        f'<text x="28" y="150" font-size="30" font-weight="700" fill="{FG}">{d.get("actors", 19)}</text><text x="28" y="176" font-size="15" fill="{MUTED}">public actors</text>'
        f'<text x="190" y="150" font-size="30" font-weight="700" fill="{FG}">{nice(d.get("runs", 12000))}</text><text x="190" y="176" font-size="15" fill="{MUTED}">runs</text>'
        f'<text x="360" y="150" font-size="26" fill="{FG}">★</text><text x="360" y="176" font-size="14" fill="{MUTED}">official tutorial feature</text>')
    b += f'<text x="360" y="44" font-size="13" font-weight="700" fill="{DIM}" letter-spacing="2">TOP ACTORS</text>'
    b += "".join(f'<text x="360" y="{67+j*22}" font-size="14" fill="{FG}">{esc(t)}</text>' for j, t in enumerate(d.get("top_actors", [])))
    return svg(w, h, b)


def radar_svg(d):
    w, h = 600, 200
    v = d.get("verdicts") or {}; total = sum(v.values()) or 1
    cols = [("open", UP), ("guarded", WARN), ("hostile", HOT), ("blocked", DOWN)]
    b = panel(w, h) + (f'<text x="28" y="44" font-size="13" font-weight="700" fill="{DIM}" letter-spacing="2">RAT RADAR · LIVE</text>'
        f'<text x="{w-28}" y="44" text-anchor="end" font-size="13" fill="{DIM}">updated {esc(d.get("radar_date", ""))}</text>'
        f'<text x="28" y="88" font-size="30" font-weight="700" fill="{FG}">{nice(d.get("sites", 650))} <tspan font-size="18" font-weight="400" fill="{MUTED}">sites · {d.get("countries", 45)} countries</tspan></text>')
    x = 28; bw = w - 56
    for k, c in cols:
        seg = bw * v.get(k, 0) / total
        if seg > 0: b += f'<rect x="{x:.1f}" y="108" width="{max(seg-3,1):.1f}" height="14" fill="{c}"/>'
        x += seg
    lx = 28
    for k, c in cols:
        b += f'<rect x="{lx}" y="143" width="10" height="10" fill="{c}"/><text x="{lx+18}" y="153" font-size="15" fill="{FG}">{k} <tspan fill="{MUTED}">{v.get(k, 0)}</tspan></text>'
        lx += 136
    b += f'<text x="28" y="181" font-size="13" fill="{MUTED}">can an AI agent scrape this site, and how? · API + MCP</text>'
    return svg(w, h, b)


def live_svg(d):
    return compose([(stats_svg(d), 0, 0, 1200, 276), (radar_svg(d), 0, 288, 594, 198), (apify_svg(d), 606, 288, 594, 198)], 1200, 486)


def live_alt(d):
    return (f"I find the work that eats a team's hours and replace it with agents people use. 24/7 self-hosted agent fleet. "
            f"{nice(d.get('sites', 650))} sites probed weekly by Rat Radar. {d.get('actors', 19)} public Apify actors, "
            f"{nice(d.get('runs', 12000))} runs. {nice(d.get('contrib_total', 3800))} contributions in 12 months.")


def post_line(p):
    title = re.sub(r"([\\\[\]*_`<])", r"\\\1", p["title"])
    return f'- [**{title}**]({p["url"]}) · {p["date"]}' + (" · published on the Apify Blog" if "blog.apify.com" in p["url"] else "")


def main():
    try: cache = json.load(open(os.path.join(A, "lab-data.json")))
    except Exception: cache = {}
    d = fetch(cache)
    open(os.path.join(A, "live.svg"), "w").write(live_svg(d))
    c = contrib_svg(d)
    if c: open(os.path.join(A, "contrib.svg"), "w").write(c)
    posts = d.get("posts", [])
    rd = os.path.join(ROOT, "README.md"); s = open(rd).read()
    if posts:
        block = "\n".join(map(post_line, posts))
        s = re.sub(r"(<!-- LATEST:START -->).*?(<!-- LATEST:END -->)", lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), s, flags=re.S)
    s = re.sub(r'(src="[^"]*assets/live\.svg[^"]*" alt=")[^"]*', lambda m: m.group(1) + esc(live_alt(d)), s)
    open(rd, "w").write(s)
    json.dump({k: v for k, v in d.items() if k != "weeks"}, open(os.path.join(A, "lab-data.json"), "w"), indent=1)
    print("refreshed", {k: d.get(k) for k in ("sites", "runs", "actors", "contrib_total", "updated")}, [p["title"][:40] for p in posts])


if __name__ == "__main__":
    main()
