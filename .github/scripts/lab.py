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
BG, PANEL, BORDER, LINE = "#0a0a0b", "#111111", "#222222", "#1c1c1f"
FG, MUTED, DIM, FAINT = "#f4f4f5", "#b4b4b8", "#7a7a80", "#5c5c62"
FONT = base64.b64encode(open(os.path.join(HERE, "jbm.woff2"), "rb").read()).decode()
CSS = f"@font-face{{font-family:'JBM';src:url(data:font/woff2;base64,{FONT}) format('woff2');font-weight:100 800}}text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}"
DOTS = '<pattern id="d" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="9" cy="9" r=".9" fill="#ffffff" opacity=".07"/></pattern>'
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
RAT = json.load(open(os.path.join(HERE, "rat.json")))
UA = {"User-Agent": "profile-refresh/1.0"}
# Posts published elsewhere that should show up in the write-ups list
EXTERNAL = [{"title": "How AI agents misread your Apify Actor's input schema", "date": "2026-09-30",
             "url": "https://blog.apify.com/reddit-actor-ai-agent-input-schema/", "pill": "PUBLISHED ON THE APIFY BLOG"}]
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def svg(w, h, body, style=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DOTS}</defs><style>{CSS}{style}{RM}</style>{body}</svg>'


def panel(w, h, dots=True):
    return (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="4" fill="{BG}" stroke="{BORDER}"/>'
            + (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="4" fill="url(#d)"/>' if dots else ""))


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
    except Exception as e: print("radar:", e)
    try:
        items = get("https://api.apify.com/v2/store?username=labrat011&limit=200")["data"]["items"]
        runs = sum(i.get("stats", {}).get("totalRuns", 0) for i in items)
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
        posts = [{"title": p["title"], "date": p["date"], "url": "https://mickdonahue.io/blog/" + p["filename"].removesuffix(".md") + "/"}
                 for p in get("https://mickdonahue.io/blog/index.json") if p.get("filename")]
        d["posts"] = sorted(posts + EXTERNAL, key=lambda p: p["date"], reverse=True)[:3]
    except Exception as e: print("blog:", e)
    d["updated"] = dt.date.today().isoformat()
    return d


def stats_svg(d):
    w, h = 1200, 236
    nums = [("24/7", "self-hosted agent fleet"), (nice(d.get("sites", 650)), "sites probed weekly"),
            (nice(d.get("runs", 12000)), "runs on my public tools"), (nice(d.get("contrib_total", 3800)), "contributions / 12 mo")]
    chips = ["ai agents", "rag", "model routing", "evals", "guardrails", "microsoft 365", "identity &amp; security"]
    b = panel(w, h) + f'<text x="40" y="52" font-size="20" fill="{FG}">I find the work that eats a team\'s hours and replace it with agents people use.</text>'
    b += f'<line x1="40" y1="76" x2="{w-40}" y2="76" stroke="{LINE}"/>'
    for i, (n, l) in enumerate(nums):
        x = 40 + i * 290
        b += f'<text x="{x}" y="128" font-size="34" font-weight="700" fill="{FG}">{n}</text><text x="{x}" y="154" font-size="14" fill="{DIM}" letter-spacing=".5">{l}</text>'
    x = 40
    for c in chips:
        cw = len(c.replace("&amp;", "&")) * 8.6 + 22
        b += f'<rect x="{x:.0f}.5" y="182.5" width="{cw:.0f}" height="26" rx="3" fill="{PANEL}" stroke="{BORDER}"/><text x="{x+11:.0f}" y="200" font-size="13" fill="#888888">#{c}</text>'
        x += cw + 8
    b += f'<circle class="p" cx="{w-196}" cy="196" r="3.5" fill="{FG}"/><text x="{w-184}" y="200" font-size="12" fill="{FAINT}" letter-spacing="1">LIVE · {d["updated"]}</text>'
    return svg(w, h, b, ".p{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.2}}")


def contrib_svg(d):
    weeks = d.get("weeks") or []
    if not weeks: return None
    cell, gap = 15, 5; ox, oy = 40, 66
    w = ox * 2 + len(weeks) * (cell + gap) - gap; h = oy + 7 * (cell + gap) + 62
    mx = max(1, max(max(wk) for wk in weeks if wk))
    shades = ["#151517", "#2e2e33", "#5c5c62", "#a1a1a6", "#f4f4f5"]
    T = 40.0; start, end = -120.0, w + 40.0
    style = f".run{{animation:run {T:.0f}s linear infinite}}@keyframes run{{from{{transform:translateX({start:.0f}px)}}to{{transform:translateX({end:.0f}px)}}}}"
    style += f".lit{{opacity:0;animation:lit {T:.0f}s linear infinite}}@keyframes lit{{0%{{opacity:0}}1%{{opacity:.85}}5%{{opacity:0}}100%{{opacity:0}}}}"
    b = panel(w, h) + (f'<text x="{ox}" y="40" font-size="14" fill="{DIM}" letter-spacing="3">CONTRIBUTIONS / {nice(d.get("contrib_total", 0))} IN 12 MONTHS</text>'
                       f'<text x="{w-ox}" y="40" text-anchor="end" font-size="13" fill="{FAINT}">the rat never clocks out</text>')
    lit = ""
    for i, wk in enumerate(weeks):
        x = ox + i * (cell + gap)
        t = ((x - 96 - start) / (end - start)) * T      # when the rat's nose reaches this column
        for j, c in enumerate(wk):
            lvl = 0 if c == 0 else min(4, 1 + int(4 * math.sqrt(c / mx)))
            y = oy + j * (cell + gap)
            b += f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{shades[lvl]}"/>'
            if c: lit += f'<rect class="lit" style="animation-delay:{t:.2f}s" x="{x-1}" y="{y-1}" width="{cell+2}" height="{cell+2}" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/>'
    rat = "".join(f'<rect x="{a*3}" y="{bb*3}" width="2.6" height="2.6" fill="{"#ffffff" if wt else "#8a8a90"}"/>' for a, bb, wt in RAT)
    b += lit + f'<g class="run"><g transform="translate(0,{oy + 7*(cell+gap) + 4})">{rat}</g></g>'
    return svg(w, h, b, style)


def apify_svg(d):
    w, h = 1200, 140
    logo = "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "apify.svg"), "rb").read()).decode()
    b = panel(w, h) + (f'<rect x="28.5" y="28.5" width="83" height="83" rx="4" fill="{PANEL}" stroke="#2a2a2e"/><image href="{logo}" x="46" y="46" width="48" height="48"/>'
        f'<text x="136" y="52" font-size="12" fill="{DIM}" letter-spacing="3">APIFY DEVELOPER</text>'
        f'<text x="136" y="84" font-size="26" font-weight="700" fill="{FG}">labrat011 <tspan fill="{DIM}" font-weight="400" font-size="20">↗</tspan></text>'
        f'<text x="136" y="110" font-size="14" fill="{MUTED}">scrapers and data tools built for AI agents</text>'
        f'<text x="600" y="78" font-size="28" font-weight="700" fill="{FG}">{d.get("actors", 19)}</text><text x="600" y="104" font-size="13" fill="{DIM}">public actors</text>'
        f'<text x="760" y="78" font-size="28" font-weight="700" fill="{FG}">{nice(d.get("runs", 12000))}</text><text x="760" y="104" font-size="13" fill="{DIM}">runs</text>'
        f'<text x="960" y="78" font-size="26" fill="{FG}">★</text><text x="960" y="104" font-size="13" fill="{DIM}">featured in an official</text><text x="960" y="121" font-size="13" fill="{DIM}">Apify tutorial</text>')
    return svg(w, h, b)


def post_svg(p):
    w, h = 1200, 96
    title = p["title"] if len(p["title"]) <= 64 else p["title"][:61].rsplit(" ", 1)[0] + "…"
    b = panel(w, h, False) + f'<text x="28" y="38" font-size="13" fill="{DIM}" letter-spacing="1">{esc(p["date"])}</text>'
    if p.get("pill"):
        pw = len(p["pill"]) * 7.2 + 24
        b += f'<rect x="138.5" y="22.5" width="{pw:.0f}" height="22" rx="11" fill="#0f1a2e" stroke="#2c4a7a"/><text x="150" y="38" font-size="11" fill="#a8c4f0" letter-spacing="1">{esc(p["pill"])}</text>'
    arrow = "↗" if p.get("pill") else "→"
    b += f'<text x="28" y="74" font-size="22" font-weight="600" fill="{FG}">{esc(title)} <tspan fill="{DIM}" font-weight="400">{arrow}</tspan></text>'
    return svg(w, h, b)


def main():
    try: cache = json.load(open(os.path.join(A, "lab-data.json")))
    except Exception: cache = {}
    d = fetch(cache)
    open(os.path.join(A, "stats.svg"), "w").write(stats_svg(d))
    c = contrib_svg(d)
    if c: open(os.path.join(A, "contrib.svg"), "w").write(c)
    open(os.path.join(A, "apify.svg"), "w").write(apify_svg(d))
    posts = d.get("posts", [])
    for i, p in enumerate(posts, 1):
        open(os.path.join(A, f"post-{i}.svg"), "w").write(post_svg(p))
    rd = os.path.join(ROOT, "README.md"); s = open(rd).read()
    ver = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
    block = "\n".join(f'<a href="{p["url"]}"><img src="assets/post-{i}.svg?v={ver}" alt="{esc(p["title"])}" width="100%"></a>' for i, p in enumerate(posts, 1))
    s = re.sub(r"(<!-- LATEST:START -->).*?(<!-- LATEST:END -->)", lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), s, flags=re.S)
    # bump the cache tag on the live images so GitHub's image proxy fetches the fresh files
    s = re.sub(r'(src="assets/(?:stats|contrib|apify)\.svg)\?v=[0-9a-z]+"', lambda m: f'{m.group(1)}?v={ver}"', s)
    open(rd, "w").write(s)
    json.dump({k: v for k, v in d.items() if k != "weeks"}, open(os.path.join(A, "lab-data.json"), "w"), indent=1)
    print("refreshed", {k: d.get(k) for k in ("sites", "runs", "actors", "contrib_total", "updated")}, [p["title"][:40] for p in posts])


if __name__ == "__main__":
    main()
