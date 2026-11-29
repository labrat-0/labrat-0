"""Daily refresh for the profile README, in the mickdonahue.io blog style.

Writes, from public data only:
  assets/stats.svg      pitch, live numbers, skill chips
  assets/contrib.svg    contribution grid; the pixel rat walks under it and lights up each column
  assets/apify.svg      Apify developer card
  assets/post-1..3.svg  the three newest write-ups (blog + external, e.g. the Apify Blog)
and rewrites the README block between <!-- LATEST:START --> and <!-- LATEST:END -->.

Only big, true numbers are shown (rounded down: 653 -> 650+). If a source fails, the last
good value in assets/lab-data.json is kept, so the page never shows a zero.
"""
import base64, datetime as dt, json, math, os, re, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "assets")
BG, PANEL, BORDER, LINE = "#0a0a0b", "#141416", "#2a2a2e", "#1c1c1f"
FG, MUTED, DIM, FAINT = "#f4f4f5", "#c9c9ce", "#7aa2f7", "#7dcfff"
ACC = ["#9ece6a", "#bb9af7", "#ff9e64", "#7dcfff"]   # Tokyo Night accents
FONT = base64.b64encode(open(os.path.join(HERE, "jbm.woff2"), "rb").read()).decode()
CSS = f"@font-face{{font-family:'JBM';src:url(data:font/woff2;base64,{FONT}) format('woff2');font-weight:100 800}}text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}"
DOTS = '<pattern id="d" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="9" cy="9" r="1.2" fill="#ffffff" opacity=".16"/></pattern>'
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


def panel(w, h, dots=True):
    dots = True
    return (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{BORDER}"/>'
            + (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" fill="url(#d)"/>' if dots else ""))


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
    b = panel(w, h) + '<filter id="ng" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/><feMergeNode in="SourceGraphic"/></feMerge></filter>' + f'<text x="40" y="52" font-size="21" fill="{FG}">I find the work that eats a team\'s hours and replace it with agents people use.</text>'
    b += f'<line x1="40" y1="76" x2="{w-40}" y2="76" stroke="{LINE}"/>'
    for i, (n, l) in enumerate(nums):
        x = 40 + i * 290
        b += f'<g filter="url(#ng)">' + dots(n, x, 96, 1.55, ACC[i]) + '</g>' + f'<text x="{x}" y="158" font-size="16" fill="{MUTED}">{l}</text>'
    x = 40
    for k, c in enumerate(chips):
        cw = len(c.replace("&amp;", "&")) * 9.0 + 24; col = ACC[k % 4]
        b += f'<rect x="{x:.0f}" y="180" width="{cw:.0f}" height="30" rx="15" fill="{PANEL}" stroke="{col}" stroke-opacity=".6"/><text x="{x+12:.0f}" y="200" font-size="14" fill="{col}">#{c}</text>'
        x += cw + 8
    nw = d.get("now")
    if nw:
        b += f'<line x1="40" y1="228" x2="{w-40}" y2="228" stroke="{LINE}"/><text x="40" y="256" font-size="15" font-weight="700" fill="{ACC[2]}" letter-spacing="2">NOW BUILDING</text>'
        b += f'<text x="190" y="256" font-size="16" fill="{FG}">{esc(nw["repo"])}<tspan fill="{MUTED}">  ·  {esc(nw["desc"])}</tspan></text>'
    b += f'<circle class="p" cx="{w-196}" cy="{252 if nw else 196}" r="3.5" fill="#9ece6a"/><text x="{w-184}" y="{256 if nw else 200}" font-size="13" fill="{FAINT}" letter-spacing="1">LIVE · {d["updated"]}</text>'
    return svg(w, h, b, ".p{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.2}}")


def contrib_svg(d):
    weeks = d.get("weeks") or []
    if not weeks: return None
    cell, gap = 15, 5; ox, oy = 40, 66
    w = ox * 2 + len(weeks) * (cell + gap) - gap; h = oy + 7 * (cell + gap) + 62
    mx = max(1, max(max(wk) for wk in weeks if wk))
    shades = ["#141416", "#2f3f6b", "#3d59a1", "#7aa2f7", "#f4f4f5"]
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
            b += f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{shades[lvl]}"/>'
            if c: lit += f'<rect class="lit" style="animation-delay:{t:.2f}s" x="{x-1}" y="{y-1}" width="{cell+2}" height="{cell+2}" rx="3" fill="none" stroke="#9ece6a" stroke-width="1.8"/>'
    rat = "".join(f'<rect x="{a*3}" y="{bb*3}" width="2.6" height="2.6" fill="{"#f4f4f5" if wt else "#8a8a90"}"/>' for a, bb, wt in RAT)
    b += lit + f'<g class="run"><g transform="translate(0,{oy + 7*(cell+gap) + 4})">{rat}</g></g>'
    return svg(w, h, b, style)


def apify_svg(d):
    w, h = 600, 200
    logo = "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "apify.svg"), "rb").read()).decode()
    b = panel(w, h) + (f'<rect x="28" y="28" width="64" height="64" rx="10" fill="{PANEL}" stroke="{BORDER}"/><image href="{logo}" x="40" y="40" width="40" height="40"/>'
        f'<text x="112" y="50" font-size="14" font-weight="700" fill="{ACC[2]}" letter-spacing="3">APIFY DEVELOPER</text>'
        f'<text x="112" y="84" font-size="26" font-weight="700" fill="{FG}">labrat011 <tspan fill="{ACC[2]}" font-size="20">↗</tspan></text>'
        f'<rect x="112" y="96" width="176" height="24" rx="12" fill="#2a1a10" stroke="{ACC[2]}"/><text x="200" y="113" text-anchor="middle" font-size="12" font-weight="700" fill="{ACC[2]}" letter-spacing="1.5">✎ APIFY BLOG AUTHOR</text>'
        f'<text x="28" y="150" font-size="30" font-weight="700" fill="{ACC[0]}">{d.get("actors", 19)}</text><text x="28" y="176" font-size="15" fill="{MUTED}">public actors</text>'
        f'<text x="200" y="150" font-size="30" font-weight="700" fill="{ACC[2]}">{nice(d.get("runs", 12000))}</text><text x="200" y="176" font-size="15" fill="{MUTED}">runs</text>'
        f'<text x="400" y="150" font-size="28" fill="{ACC[1]}">★</text><text x="400" y="176" font-size="15" fill="{MUTED}">official</text><text x="400" y="193" font-size="15" fill="{MUTED}">tutorial feature</text>')
    b += f'<text x="360" y="44" font-size="12" font-weight="700" fill="{DIM}" letter-spacing="2">TOP ACTORS</text>'
    b += "".join(f'<circle cx="366" cy="{62+j*22}" r="3" fill="{ACC[j % 4]}"/><text x="378" y="{67+j*22}" font-size="15" fill="{FG}">{esc(t)}</text>' for j, t in enumerate(d.get("top_actors", [])))
    b += (f'<linearGradient id="eg" x1="0" x2="1"><stop offset="0" stop-color="{ACC[2]}" stop-opacity="0"/><stop offset=".5" stop-color="{ACC[2]}"/>'
          f'<stop offset="1" stop-color="{ACC[2]}" stop-opacity="0"/></linearGradient><rect x="12" y="1" width="{w-24}" height="2" rx="1" fill="url(#eg)"/>')
    return svg(w, h, b)


def apify_blog_svg():
    w, h = 1200, 128
    logo = "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "apify.svg"), "rb").read()).decode()
    b = panel(w, h) + (f'<rect x="1" y="1" width="6" height="{h-2}" rx="3" fill="{ACC[2]}"/>'
        f'<rect x="30" y="28" width="72" height="72" rx="10" fill="{PANEL}" stroke="{BORDER}"/><image href="{logo}" x="44" y="42" width="44" height="44"/>'
        f'<text x="126" y="50" font-size="14" font-weight="700" fill="{ACC[2]}" letter-spacing="3">PUBLISHED ON THE APIFY BLOG</text>'
        f'<text x="126" y="82" font-size="23" font-weight="700" fill="{FG}">How AI agents misread your Apify Actor\'s input schema</text>'
        f'<text x="126" y="108" font-size="15" fill="{MUTED}">by Mick “labrat” Donahue · tracing an agent\'s confidently wrong results back to the schema</text>'
        f'<text x="{w-30}" y="50" text-anchor="end" font-size="15" fill="{ACC[2]}">author page ↗</text>')
    return svg(w, h, b)


def radar_svg(d):
    w, h = 600, 200
    v = d.get("verdicts") or {}; total = sum(v.values()) or 1
    cols = [("open", ACC[0]), ("guarded", "#e0af68"), ("hostile", ACC[2]), ("blocked", "#f7768e")]
    b = panel(w, h) + (f'<text x="28" y="50" font-size="14" font-weight="700" fill="{ACC[3]}" letter-spacing="3">RAT RADAR · LIVE</text>'
        f'<text x="{w-28}" y="50" text-anchor="end" font-size="13" fill="{MUTED}">updated {esc(d.get("radar_date", ""))}</text>'
        f'<text x="28" y="92" font-size="30" font-weight="700" fill="{FG}">{nice(d.get("sites", 650))} <tspan font-size="18" font-weight="400" fill="{MUTED}">sites · {d.get("countries", 45)} countries</tspan></text>')
    x = 28; bw = w - 56
    for k, c in cols:
        seg = bw * v.get(k, 0) / total
        if seg > 0: b += f'<rect x="{x:.1f}" y="112" width="{max(seg-2,1):.1f}" height="16" rx="3" fill="{c}"/>'
        x += seg
    lx = 28
    for k, c in cols:
        b += f'<circle cx="{lx+6}" cy="160" r="6" fill="{c}"/><text x="{lx+18}" y="165" font-size="15" fill="{FG}">{k} <tspan fill="{MUTED}">{v.get(k, 0)}</tspan></text>'
        lx += 136
    b += f'<text x="28" y="190" font-size="13" fill="{MUTED}">can an AI agent scrape this site, and how? · API + MCP</text>'
    return svg(w, h, b)


def thumb_uri(p, w=176, h=99):
    """Cover image for a post, cropped to w x h (2x), as a data URI. Blog: first image in the post; external: og:image."""
    try:
        import io
        from PIL import Image, ImageOps
        if "mickdonahue.io" in p["url"]:
            md = urllib.request.urlopen(urllib.request.Request(p["url"] + "index.md", headers=UA), timeout=30).read().decode("utf-8", "replace")
            m = re.search(r"!\[[^\]]*\]\(([^)\s]+\.(?:png|jpe?g|webp))", md, re.I)
            src = m.group(1) if m else None
            if src and src.startswith("/"): src = "https://mickdonahue.io" + src
        else:
            html = urllib.request.urlopen(urllib.request.Request(p["url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8", "replace")
            m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html) or re.search(r'content="([^"]+)"[^>]+property="og:image"', html)
            src = m.group(1) if m else None
        if not src: return None
        raw = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
        im = ImageOps.fit(Image.open(io.BytesIO(raw)).convert("RGB"), (w * 2, h * 2), Image.LANCZOS, centering=(0.5, 0.4))
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=80)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception as e:
        print("thumb:", p.get("title", "")[:30], e); return None


def post_svg(p, k=0):
    w, h = 1200, 124; tw, th = 176, 99
    col = ACC[k % 4]
    title = p["title"] if len(p["title"]) <= 58 else p["title"][:55].rsplit(" ", 1)[0] + "…"
    uri = thumb_uri(p)
    tx = 222 if uri else 28
    b = panel(w, h) + f'<rect x="12" y="1" width="{w-24}" height="2" rx="1" fill="url(#eg)"/>'
    if uri:
        b += (f'<clipPath id="tc"><rect x="14" y="12" width="{tw}" height="{th}" rx="6"/></clipPath>'
              f'<image href="{uri}" x="14" y="12" width="{tw}" height="{th}" clip-path="url(#tc)" preserveAspectRatio="xMidYMid slice"/>'
              f'<rect x="14.5" y="12.5" width="{tw-1}" height="{th-1}" rx="6" fill="none" stroke="{BORDER}"/>')
    b += f'<text x="{tx}" y="48" font-size="15" font-weight="700" fill="{DIM}" letter-spacing="1">{esc(p["date"])}</text>'
    if p.get("pill"):
        pw = len(p["pill"]) * 8.0 + 26
        b += f'<rect x="{tx+110}.5" y="32.5" width="{pw:.0f}" height="22" rx="11" fill="#1f2a4a" stroke="#7aa2f7"/><text x="{tx+122}" y="48" font-size="12" fill="#f4f4f5">{esc(p["pill"])}</text>'
    arrow = "↗" if p.get("pill") else "→"
    b += f'<text x="{tx}" y="86" font-size="22" font-weight="700" fill="{FG}">{esc(title)} <tspan fill="{col}" font-weight="400">{arrow}</tspan></text>'
    eg = f'<linearGradient id="eg" x1="0" x2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".5" stop-color="{col}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>'
    return svg(w, h, eg + b)


def main():
    try: cache = json.load(open(os.path.join(A, "lab-data.json")))
    except Exception: cache = {}
    d = fetch(cache)
    open(os.path.join(A, "stats.svg"), "w").write(stats_svg(d))
    c = contrib_svg(d)
    if c: open(os.path.join(A, "contrib.svg"), "w").write(c)
    open(os.path.join(A, "apify.svg"), "w").write(apify_svg(d))
    open(os.path.join(A, "radar.svg"), "w").write(radar_svg(d))
    open(os.path.join(A, "apify-blog.svg"), "w").write(apify_blog_svg())
    posts = d.get("posts", [])
    for i, p in enumerate(posts, 1):
        open(os.path.join(A, f"post-{i}.svg"), "w").write(post_svg(p, i - 1))
    rd = os.path.join(ROOT, "README.md"); s = open(rd).read()
    ver = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
    block = "\n".join(f'<a href="{p["url"]}"><img src="assets/post-{i}.svg?v={ver}" alt="{esc(p["title"])}" width="100%"></a>' for i, p in enumerate(posts, 1))
    s = re.sub(r"(<!-- LATEST:START -->).*?(<!-- LATEST:END -->)", lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), s, flags=re.S)
    # bump the cache tag on the live images so GitHub's image proxy fetches the fresh files
    s = re.sub(r'(src="assets/(?:stats|contrib|apify|radar|apify-blog)\.svg)\?v=[0-9a-z]+"', lambda m: f'{m.group(1)}?v={ver}"', s)
    open(rd, "w").write(s)
    json.dump({k: v for k, v in d.items() if k != "weeks"}, open(os.path.join(A, "lab-data.json"), "w"), indent=1)
    print("refreshed", {k: d.get(k) for k in ("sites", "runs", "actors", "contrib_total", "updated")}, [p["title"][:40] for p in posts])


if __name__ == "__main__":
    main()
