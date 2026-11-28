"""Daily refresh for the RatLabs profile README.

Writes, from public data only:
  assets/stats.svg      pitch, live numbers, skill chips
  assets/contrib.svg    contribution grid with the pixel rat running across it
  assets/post-1..3.svg  the three newest write-ups
and rewrites the README block between <!-- LATEST:START --> and <!-- LATEST:END -->.

Only big, flattering-by-being-true numbers are shown. If a source fails, the last
good value in assets/lab-data.json is kept, so the page never shows a zero.
Needs GITHUB_TOKEN (any token) for the contribution calendar.
"""
import base64, datetime as dt, json, math, os, re, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "assets")
G, BG = "#39d353", "#050805"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
FONT = base64.b64encode(open(os.path.join(HERE, "ps2p.woff2"), "rb").read()).decode()
CSS = f"@font-face{{font-family:'PS2P';src:url(data:font/woff2;base64,{FONT}) format('woff2')}}.px{{font-family:'PS2P',{MONO}}}"
RAT = json.load(open(os.path.join(HERE, "rat.json")))
UA = {"User-Agent": "ratlabs-profile-refresh/1.0"}
DEFS = (f'<pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="1" fill="{G}" opacity=".12"/></pattern>'
        f'<filter id="glow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4" result="b"/><feFlood flood-color="{G}" flood-opacity=".55"/>'
        f'<feComposite in2="b" operator="in" result="g"/><feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def nice(n):
    """12148 -> '12,000+', 653 -> '650+', 3835 -> '3,800+'."""
    if n < 100: return str(n)
    mag = 10 ** (len(str(n)) - 2)
    return f"{(n // mag) * mag:,}+"


def load_cache():
    try: return json.load(open(os.path.join(A, "lab-data.json")))
    except Exception: return {}


def fetch(cache):
    data = dict(cache)
    try:
        s = get("https://ratlabs.tech/radar/api/v1/summary.json")
        data["sites"] = int(s["sites_probed"]); data["countries"] = len(s.get("by_country", {}))
    except Exception as e: print("radar:", e)
    try:
        items = get("https://api.apify.com/v2/store?username=labrat011&limit=200")["data"]["items"]
        runs = sum(i.get("stats", {}).get("totalRuns", 0) for i in items)
        if len(items) >= data.get("actors", 0) or "actors" not in data: data["actors"] = len(items)
        if runs >= data.get("runs", 0): data["runs"] = runs   # never let a delisted actor shrink the number
    except Exception as e: print("apify:", e)
    try:
        q = '{user(login:"labrat-0"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}'
        tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        cal = get("https://api.github.com/graphql", json.dumps({"query": q}).encode(),
                  {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        data["contrib_total"] = cal["totalContributions"]
        data["weeks"] = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    except Exception as e: print("github:", e)
    try:
        posts = get("https://mickdonahue.io/blog/index.json")
        posts = sorted(posts, key=lambda p: p.get("date", ""), reverse=True)[:3]
        data["posts"] = [{"title": p["title"], "date": p["date"], "slug": p.get("filename") or p.get("slug") or p.get("url") or ""} for p in posts]
    except Exception as e: print("blog:", e)
    data["updated"] = dt.date.today().isoformat()
    return data


def stats_svg(d):
    w, h = 1200, 250
    nums = [("24/7", "self-hosted agent fleet"), (nice(d.get("sites", 650)), "sites probed weekly"),
            (nice(d.get("runs", 12000)), "runs on my public tools"), (nice(d.get("contrib_total", 3800)), "contributions this year")]
    chips = ["AI AGENTS", "RAG", "MODEL ROUTING", "EVALS", "GUARDRAILS", "MICROSOFT 365", "IDENTITY &amp; SECURITY"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DEFS}</defs>',
         f'<style>{CSS}.pulse{{animation:p 2s ease-in-out infinite}}@keyframes p{{50%{{opacity:.25}}}}{RM}</style>',
         f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{BG}" stroke="{G}" stroke-opacity=".45" stroke-width="1.5"/><rect width="{w}" height="{h}" rx="16" fill="url(#grid)"/>',
         f'<text x="600" y="48" text-anchor="middle" font-family="{MONO}" font-size="21" fill="#e8f5ea">I find the work that eats a team\'s hours and replace it with agents people use.</text>']
    for i, (n, l) in enumerate(nums):
        cx = 150 + i * 300
        s.append(f'<g filter="url(#glow)"><text class="px" x="{cx}" y="114" text-anchor="middle" font-size="{34 if len(n) < 7 else 28}" fill="{G}">{n}</text></g>')
        s.append(f'<text x="{cx}" y="142" text-anchor="middle" font-family="{MONO}" font-size="16" fill="#9fb5a5">{l}</text>')
        if i: s.append(f'<line x1="{cx-150}" y1="82" x2="{cx-150}" y2="148" stroke="{G}" stroke-opacity=".25"/>')
    cw = [len(c.replace("&amp;", "&")) * 9.6 + 28 for c in chips]; x = (w - sum(cw) - 10 * (len(chips) - 1)) / 2
    for c, wd in zip(chips, cw):
        s.append(f'<rect x="{x:.0f}" y="168" width="{wd:.0f}" height="32" rx="16" fill="#0b130c" stroke="{G}" stroke-opacity=".55"/>'
                 f'<text x="{x+wd/2:.0f}" y="189" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{G}" letter-spacing="1">{c}</text>')
        x += wd + 10
    s.append(f'<circle class="pulse" cx="1050" cy="228" r="4" fill="#ff5a5a"/><text x="1062" y="232" font-family="{MONO}" font-size="12" fill="#6f8676" letter-spacing="1">LIVE · {d["updated"]}</text>')
    s.append('</svg>')
    return "".join(s)


def contrib_svg(d):
    weeks = d.get("weeks") or []
    if not weeks: return None
    cell, gap = 15, 5; ox, oy = 36, 56
    w = ox * 2 + len(weeks) * (cell + gap) - gap; h = oy + 7 * (cell + gap) + 64
    mx = max(1, max(max(wk) for wk in weeks if wk))
    shades = ["#0b130c", "#0e4429", "#006d32", "#26a641", "#39d353"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DEFS}</defs>',
         f'<style>{CSS}.run{{animation:run 14s linear infinite}}@keyframes run{{from{{transform:translateX(-120px)}}to{{transform:translateX({w+40}px)}}}}'
         f'.hop{{animation:hop .35s steps(2) infinite}}@keyframes hop{{50%{{transform:translateY(-2px)}}}}{RM}</style>',
         f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{BG}" stroke="{G}" stroke-opacity=".45" stroke-width="1.5"/>',
         f'<text class="px" x="{ox}" y="36" font-size="13" fill="{G}">{nice(d.get("contrib_total", 0))} CONTRIBUTIONS · LAST 12 MONTHS</text>',
         f'<text x="{w-ox}" y="36" text-anchor="end" font-family="{MONO}" font-size="13" fill="#6f8676">the rat never clocks out</text>']
    for i, wk in enumerate(weeks):
        for j, c in enumerate(wk):
            lvl = 0 if c == 0 else min(4, 1 + int(4 * math.sqrt(c / mx)))
            x = ox + i * (cell + gap); y = oy + j * (cell + gap)
            s.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{shades[lvl]}"/>')
    rat = "".join(f'<rect x="{a*3}" y="{b*3}" width="2.6" height="2.6" fill="{"#ffffff" if wt else "#9aa6ad"}"/>' for a, b, wt in RAT)
    s.append(f'<g class="run"><g class="hop" transform="translate(0,{oy + 7*(cell+gap) + 6})">{rat}</g></g>')
    s.append('</svg>')
    return "".join(s)


def apify_svg(d):
    w, h = 1200, 150
    logo = "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "apify.svg"), "rb").read()).decode()
    facts = [(str(d.get("actors", 19)), "public actors"), (nice(d.get("runs", 12000)), "runs"), ("★", "featured in an official Apify tutorial")]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{DEFS}</defs><style>{CSS}</style>',
         f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{BG}" stroke="{G}" stroke-opacity=".55" stroke-width="1.8"/><rect width="{w}" height="{h}" rx="16" fill="url(#grid)"/>',
         f'<rect x="30" y="30" width="90" height="90" rx="20" fill="#f3f6f2" stroke="{G}" stroke-opacity=".6" stroke-width="1.5"/><image href="{logo}" x="48" y="48" width="54" height="54"/>',
         f'<text class="px" x="146" y="56" font-size="11" fill="#6f8676" letter-spacing="2">APIFY DEVELOPER</text>',
         f'<g filter="url(#glow)"><text class="px" x="146" y="90" font-size="22" fill="{G}">LABRAT011</text></g>',
         f'<text x="146" y="120" font-family="{MONO}" font-size="16" fill="#a9bfae">scrapers and data tools for agents</text>']
    pos = [560, 720, 940]
    for (n, l), x in zip(facts, pos):
        s.append(f'<text class="px" x="{x}" y="82" font-size="22" fill="{G}">{n}</text>')
        if n == "★":
            s.append(f'<text x="{x}" y="108" font-family="{MONO}" font-size="14" fill="#9fb5a5">featured in an official</text>')
            s.append(f'<text x="{x}" y="126" font-family="{MONO}" font-size="14" fill="#9fb5a5">Apify tutorial</text>')
        else:
            s.append(f'<text x="{x}" y="108" font-family="{MONO}" font-size="14" fill="#9fb5a5">{l}</text>')
    s.append(f'<text x="{w-28}" y="40" text-anchor="end" font-family="{MONO}" font-size="15" fill="{G}">apify.com/labrat011 →</text></svg>')
    return "".join(s)


def post_svg(p):
    w, h = 1200, 84
    title = p["title"]
    if len(title) > 70: title = title[:67].rsplit(" ", 1)[0] + "…"
    try: date = dt.date.fromisoformat(p["date"]).strftime("%b %d, %Y").upper()
    except Exception: date = p["date"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><style>{CSS}</style>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="14" fill="#070b07" stroke="{G}" stroke-opacity=".32" stroke-width="1.3"/>'
            f'<rect x="1" y="1" width="6" height="{h-2}" rx="3" fill="{G}" opacity=".85"/>'
            f'<text class="px" x="30" y="48" font-size="11" fill="{G}">{esc(date)}</text>'
            f'<text x="220" y="50" font-family="{MONO}" font-size="21" font-weight="700" fill="#eef3ec">{esc(title)}</text>'
            f'<text x="{w-26}" y="50" text-anchor="end" font-family="{MONO}" font-size="16" fill="{G}">read →</text></svg>')


def post_url(p):
    s = p.get("slug") or ""
    if s.startswith("http"): return s
    s = s.strip("/").removesuffix(".md")
    if not s.startswith("blog/"): s = "blog/" + s
    return f"https://mickdonahue.io/{s}/"


def main():
    d = fetch(load_cache())
    open(os.path.join(A, "stats.svg"), "w").write(stats_svg(d))
    c = contrib_svg(d)
    if c: open(os.path.join(A, "contrib.svg"), "w").write(c)
    open(os.path.join(A, "apify.svg"), "w").write(apify_svg(d))
    posts = d.get("posts", [])
    for i, p in enumerate(posts, 1):
        open(os.path.join(A, f"post-{i}.svg"), "w").write(post_svg(p))
    rd = os.path.join(ROOT, "README.md"); s = open(rd).read()
    block = "\n".join(f'<a href="{post_url(p)}"><img src="assets/post-{i}.svg" alt="{esc(p["title"])}" width="100%"></a>' for i, p in enumerate(posts, 1))
    s = re.sub(r"(<!-- LATEST:START -->).*?(<!-- LATEST:END -->)", lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), s, flags=re.S)
    open(rd, "w").write(s)
    keep = {k: v for k, v in d.items() if k != "weeks"}
    json.dump(keep, open(os.path.join(A, "lab-data.json"), "w"), indent=1)
    print("refreshed", {k: keep.get(k) for k in ("sites", "runs", "contrib_total", "updated")}, [p["title"][:40] for p in posts])


if __name__ == "__main__":
    main()
