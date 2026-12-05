"""Render assets/github.svg from the GitHub GraphQL API (contribution data).

Standard library only. Reads GITHUB_TOKEN (or `gh auth token`). Only counts and
dates are used; no private repository names are ever read or shown.

The chart is a "speed-line sun": one ray per day for the last year (length =
contributions that day), wrapped around a rising sun, plus a seismograph strip
of weekly totals.
"""
import base64, html, json, math, os, subprocess, urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "destopianpirate")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "github" + ("-light" if os.environ.get("THEME") == "light" else "") + ".svg")
THEME = os.environ.get("THEME", "dark")
INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#0a0a0f", "#13131c", "#f4f1ea", "#e63946", "#f4c542", "#8d8d9b", "#2a2a38"
RAMP1 = "#8f2a38"
if THEME == "light":
    INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#f6f3ec", "#ebe6da", "#14141c", "#e63946", "#c98a00", "#5d5d6c", "#d6d0c2"
    RAMP1 = "#eaa5af"
SUF = "-light" if THEME == "light" else ""
F = "'Plus Jakarta Sans','Segoe UI',Helvetica,Arial,sans-serif"
_font = base64.b64encode(open(os.path.join(HERE, "PlusJakartaSans-subset.woff2"), "rb").read()).decode()
FONTCSS = f"<style>@font-face{{font-family:'Plus Jakarta Sans';src:url(data:font/woff2;base64,{_font}) format('woff2');font-weight:200 800;font-style:normal}}</style>"
esc = html.escape

def token():
    t = os.environ.get("GITHUB_TOKEN")
    if t: return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip() or None
    except Exception:
        return None

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
totalCommitContributions totalIssueContributions totalPullRequestContributions
totalPullRequestReviewContributions totalRepositoryContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token()}", "User-Agent": "profile-readme", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if "errors" in d: raise SystemExit(d["errors"])
    return d["data"]["user"]["contributionsCollection"]


# ---- overall languages ----
# With PROFILE_TOKEN (read-only, Actions secret) every repo you own is counted,
# private ones included. Only language byte totals are kept: no repo names,
# code or commit messages are ever read into the output. Without the token it
# falls back to public repos only and says so on the card.
def rest(path, tok):
    req = urllib.request.Request("https://api.github.com" + path, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "profile-readme"} if tok else {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def overall_languages():
    tok = os.environ.get("PROFILE_TOKEN") or (token() if os.environ.get("WITH_PRIVATE") else None)
    private = bool(tok)
    tok = tok or token()
    totals, page, n, saw_private = {}, 1, 0, False
    path = "/user/repos?affiliation=owner" if private else f"/users/{USER}/repos?type=owner"
    while True:
        batch = rest(f"{path}&per_page=100&page={page}" if "?" in path else f"{path}?per_page=100&page={page}", tok)
        if not batch: break
        for r in batch:
            if r["fork"]: continue
            if not private and r.get("private"): continue
            saw_private = saw_private or bool(r.get("private"))
            n += 1
            try:
                for k, v in rest(f"/repos/{r['full_name']}/languages", tok).items(): totals[k] = totals.get(k, 0) + v
            except Exception:
                pass
        page += 1
    return {"repos": n, "bytes": totals, "live": True, "private": saw_private}

cc = fetch()
LANG = overall_languages()
cal = cc["contributionCalendar"]
weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
counts = [c for _, c in days]
N = len(days); mx = max(counts) or 1
active = sum(1 for c in counts if c)
best_date, best = max(days, key=lambda x: x[1])
longest = cur = 0
for c in counts:
    cur = cur + 1 if c else 0
    longest = max(longest, cur)
streak = 0
for c in (counts[:-1] if counts and counts[-1] == 0 else counts)[::-1]:
    if not c: break
    streak += 1

W, H = 900, 1010
HDR = 70
dots = f'<pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="2" cy="2" r="1.1" fill="{PAPER}" opacity=".16"/></pattern>'
b = f'<rect width="{W}" height="{H}" fill="{INK}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>'
b += f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="none" stroke="{PAPER}" stroke-width="3"/>'

# ---- speed-line sun ----
cx, cy, r0, r1 = 240, 232, 92, 196
b += f'<circle cx="{cx}" cy="{cy}" r="{r0-10}" fill="{RED}"><animate attributeName="r" values="{r0-10};{r0-5};{r0-10}" dur="4s" repeatCount="indefinite"/></circle>'
b += f'<circle cx="{cx}" cy="{cy}" r="{r0-10}" fill="url(#dots)" opacity=".6"/>'
b += f'<circle cx="{cx}" cy="{cy}" r="{r1+6}" fill="none" stroke="{DIM}" stroke-width="1.5" stroke-dasharray="2 6"/>'
for i, (date, c) in enumerate(days):
    a = -math.pi / 2 + 2 * math.pi * i / N
    ln = 4 + (r1 - r0 - 4) * (c / mx) ** 0.65 if c else 3
    x1, y1 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
    x2, y2 = cx + (r0 + ln) * math.cos(a), cy + (r0 + ln) * math.sin(a)
    ratio = c / mx
    col = DIM if not c else (PAPER if ratio > .75 else GOLD if ratio > .4 else RED)
    anim = ""
    b += (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="1.5" stroke-linecap="round"'
          f'{' pathLength="1" stroke-dasharray="1" stroke-dashoffset="0"' if c else ""}>{anim}</line>')
# month labels
seen = set(); first_label = None
for i, (date, _) in enumerate(days):
    m = date[:7]
    name = datetime.strptime(date, "%Y-%m-%d").strftime("%b").upper()
    if m in seen or date[8:] > "07" or (i > N // 2 and name == first_label): continue
    first_label = first_label if seen else name
    seen.add(m)
    a = -math.pi / 2 + 2 * math.pi * i / N
    x, y = cx + (r1 + 20) * math.cos(a), cy + (r1 + 20) * math.sin(a)
    name = datetime.strptime(date, "%Y-%m-%d").strftime("%b").upper()
    b += f'<text x="{x:.0f}" y="{y+3:.0f}" text-anchor="middle" font-family="{F}" font-size="9" font-weight="700" fill="{GREY}" letter-spacing="1">{name}</text>'
b += f'<text x="{cx}" y="{cy+4}" text-anchor="middle" font-family="{F}" font-weight="800" font-size="30" fill="{PAPER}">{cal["totalContributions"]}</text>'
b += f'<text x="{cx}" y="{cy+22}" text-anchor="middle" font-family="{F}" font-weight="700" font-size="8.5" fill="{PAPER}" letter-spacing="2">CONTRIBUTIONS</text>'
b += f'<text x="{cx}" y="{cy-22}" text-anchor="middle" font-family="{F}" font-weight="700" font-size="8.5" fill="{PAPER}" letter-spacing="2">LAST 12 MONTHS</text>'

# ---- stat tiles ----
tiles = [("COMMITS", cc["totalCommitContributions"]), ("PULL REQUESTS", cc["totalPullRequestContributions"]), ("ACTIVE DAYS", active),
         ("CURRENT STREAK", streak), ("LONGEST STREAK", longest), ("BEST DAY", best)]
tw, th, g = 124, 112, 10
tx0 = 490; ty0 = cy - (2 * th + g) // 2 - 18
for i, (lab, val) in enumerate(tiles):
    x = tx0 + (i % 3) * (tw + g); y = ty0 + (i // 3) * (th + g)
    b += f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" fill="{PANEL}" stroke="{DIM}" stroke-width="2"/>'
    b += f'<text x="{x+20}" y="{y+64}" font-family="{F}" font-weight="800" font-size="40" fill="{GOLD if i < 3 else PAPER}">{val}</text>'
    b += f'<text x="{x+20}" y="{y+90}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="0.8">{lab}</text>'
bd = datetime.strptime(best_date, "%Y-%m-%d").strftime("%d %b %Y").upper()
yy = ty0 + 2 * th + g + 26
b += f'<text x="{tx0}" y="{yy}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">PEAK: {best} CONTRIBUTIONS ON {bd}</text>'
b += f'<text x="{tx0}" y="{yy+20}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">OUTER RING: ONE RAY PER DAY, LONGER = MORE</text>'

# ---- daily skyline: one bar for each of the days ----
base_y, max_h = 614, 104
x0, x1 = 34, W - 34
bw = (x1 - x0) / N
b += f'<text x="34" y="478" font-family="{F}" font-weight="700" font-size="11" fill="{RED}" letter-spacing="3">DAILY CONTRIBUTIONS</text>'
b += f'<text x="{W-34}" y="478" text-anchor="end" font-family="{F}" font-weight="700" font-size="10" fill="{GREY}" letter-spacing="1.5">ONE BAR PER DAY  /  TALLER = MORE COMMITS (SQUARE-ROOT SCALE)</text>'
b += f'<defs><linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient></defs>'
for k in (0, .5, 1):
    gy = base_y - max_h * k
    b += f'<line x1="{x0}" y1="{gy:.0f}" x2="{x1}" y2="{gy:.0f}" stroke="{DIM}" stroke-width="1" stroke-dasharray="3 5"/>'
for i, (date, c) in enumerate(days):
    x = x0 + i * bw
    hh = max(1.2, max_h * (c / mx) ** 0.5) if c else 1.2
    fill = DIM if not c else "url(#bar)"
    anim = ""
    b += f'<rect x="{x:.2f}" y="{base_y-hh:.1f}" width="{max(bw-0.5,0.8):.2f}" height="{hh:.1f}" fill="{fill}">{anim}</rect>'
    if c / mx > .7:
        b += f'<rect x="{x:.2f}" y="{base_y-hh-2:.1f}" width="{max(bw-0.5,0.8):.2f}" height="2" fill="{PAPER}"/>'
b += f'<line x1="{x0}" y1="{base_y}" x2="{x1}" y2="{base_y}" stroke="{PAPER}" stroke-width="2"/>'
# 7-day moving average
ma = []
for i in range(N):
    seg = counts[max(0, i - 6): i + 1]
    ma.append(sum(seg) / len(seg))
pts = " ".join(f"{x0 + i*bw + bw/2:.1f},{base_y - max_h * (v / mx) ** 0.5:.1f}" for i, v in enumerate(ma))
b += f'<polyline points="{pts}" fill="none" stroke="{PAPER}" stroke-width="1.4" stroke-linejoin="round" opacity=".85" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" from="1" to="0" dur="3s"/></polyline>'
# peak marker
pi = counts.index(mx); px = x0 + pi * bw + bw / 2
b += f'<line x1="{px:.1f}" y1="{base_y-max_h-8:.0f}" x2="{px:.1f}" y2="{base_y-max_h:.0f}" stroke="{PAPER}" stroke-width="1"/>'
b += f'<text x="{px:.1f}" y="{base_y-max_h-12:.0f}" text-anchor="middle" font-family="{F}" font-weight="800" font-size="11" fill="{GOLD}">{mx}</text>'
# month ticks
for i, (date, _) in enumerate(days):
    if date[8:] == "01":
        x = x0 + i * bw
        nm = datetime.strptime(date, "%Y-%m-%d").strftime("%b").upper()
        b += f'<line x1="{x:.1f}" y1="{base_y}" x2="{x:.1f}" y2="{base_y+5}" stroke="{PAPER}" stroke-width="1"/>'
        b += f'<text x="{x+3:.1f}" y="{base_y+16}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">{nm}</text>'
b += f'<text x="34" y="{base_y+36}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">LAST 12 MONTHS  /  {active} ACTIVE DAYS  /  WHITE LINE = 7-DAY AVERAGE</text>'

# ---- every day, one square (GitHub-style grid) ----
nz = sorted(c for c in counts if c)
def qn(f): return nz[min(len(nz) - 1, int(len(nz) * f))] if nz else 1
t1, t2, t3 = qn(.25), qn(.5), qn(.8)
def level(c): return 0 if not c else 1 if c <= t1 else 2 if c <= t2 else 3 if c <= t3 else 4
RAMP = [DIM, RAMP1, RED, GOLD, PAPER]
gx0, gy0, gp, gs = 68, 726, 14.6, 11.6
b += f'<text x="34" y="690" font-family="{F}" font-weight="700" font-size="11" fill="{RED}" letter-spacing="3">EVERY DAY</text>'
b += f'<text x="{W-34}" y="690" text-anchor="end" font-family="{F}" font-weight="700" font-size="10" fill="{GREY}" letter-spacing="1.5">ONE SQUARE PER DAY  /  BRIGHTER = MORE COMMITS</text>'
for r_, lab in ((1, "MON"), (3, "WED"), (5, "FRI")):
    b += f'<text x="34" y="{gy0 + r_*gp + 9:.0f}" font-family="{F}" font-weight="700" font-size="8.5" fill="{GREY}" letter-spacing="1">{lab}</text>'
lw = -9
for wi, wk_ in enumerate(cal["weeks"]):
    ds = wk_["contributionDays"]
    if ds[0]["date"][8:] <= "07" and wi - lw >= 3:
        lw = wi
        nm = datetime.strptime(ds[0]["date"], "%Y-%m-%d").strftime("%b").upper()
        b += f'<text x="{gx0 + wi*gp:.0f}" y="{gy0 - 8}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">{nm}</text>'
    for d in ds:
        c = d["contributionCount"]; lv = level(c)
        x = gx0 + wi * gp; y = gy0 + d["weekday"] * gp
        b += f'<rect x="{x:.1f}" y="{y:.1f}" width="{gs}" height="{gs}" rx="2.5" fill="{RAMP[lv]}"/>'
last = cal["weeks"][-1]["contributionDays"][-1]
lx_, ly_ = gx0 + (len(cal["weeks"]) - 1) * gp, gy0 + last["weekday"] * gp
b += f'<rect x="{lx_-2:.1f}" y="{ly_-2:.1f}" width="{gs+4}" height="{gs+4}" rx="4" fill="none" stroke="{RED}" stroke-width="1.5"><animate attributeName="opacity" values="1;0;1" dur="1.6s" repeatCount="indefinite"/></rect>'
lgx = W - 34 - 150; lgy = gy0 + 7 * gp + 14
b += f'<text x="{lgx}" y="{lgy+9}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">LESS</text>'
for k in range(5):
    b += f'<rect x="{lgx+36+k*16}" y="{lgy}" width="{gs}" height="{gs}" rx="2.5" fill="{RAMP[k]}"/>'
b += f'<text x="{lgx+36+5*16+4}" y="{lgy+9}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">MORE</text>'

# ---- overall languages bar ----
LC = {"TypeScript":"#3178C6","JavaScript":"#F7DF1E","Python":"#3776AB","HTML":"#E34F26","CSS":"#8A63D2","Jupyter Notebook":"#DA5B0B","Kotlin":"#A97BFF","Swift":"#F05138","SCSS":"#C6538C","Shell":"#89E051","Dockerfile":"#4B6C7A","Java":"#B07219","C++":"#F34B7D","C":"#aaaaaa","Dart":"#00B4AB","PLpgSQL":"#336790"}
lb = LANG.get("bytes", {}); ltot = sum(lb.values())
ly = 892
if ltot:
    ranked = sorted(lb.items(), key=lambda x: -x[1])
    shown = [(k, v) for k, v in ranked if v / ltot >= .015][:8]
    other = ltot - sum(v for _, v in shown)
    if other / ltot >= .015: shown.append(("Other", other))
    b += f'<text x="34" y="{ly}" font-family="{F}" font-weight="700" font-size="11" fill="{RED}" letter-spacing="3">OVERALL LANGUAGES</text>'
    note = f'ALL {LANG.get("repos", 0)} REPOS, PRIVATE INCLUDED' if LANG.get("private") else f'{LANG.get("repos", 0)} PUBLIC REPOS ONLY'
    note += "  /  LIVE"
    b += f'<text x="{W-34}" y="{ly}" text-anchor="end" font-family="{F}" font-weight="700" font-size="10" fill="{GREY}" letter-spacing="1.5">{note}</text>'
    bx = 34.0; bwid = W - 68
    for i, (k, v) in enumerate(shown):
        w_ = bwid * v / ltot; c = LC.get(k, GREY)
        b += f'<rect x="{bx:.1f}" y="{ly+14}" width="{max(w_-2,1):.1f}" height="16" fill="{c}"><animate attributeName="width" from="0" to="{max(w_-2,1):.1f}" dur=".9s" begin="{i*0.1:.1f}s"/></rect>'
        bx += w_
    lx, row = 34, 0
    for k, v in shown:
        txt = f"{k}  {100*v/ltot:.1f}%"
        wtxt = 18 + len(txt) * 6.4 + 18
        if lx + wtxt > W - 34: lx, row = 34, row + 1
        c = LC.get(k, GREY); yy = ly + 56 + row * 22
        b += f'<rect x="{lx}" y="{yy-9}" width="10" height="10" rx="2" fill="{c}"/><text x="{lx+16}" y="{yy}" font-family="{F}" font-weight="700" font-size="11" fill="{PAPER}">{esc(txt)}</text>'
        lx += wtxt

stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC").upper()
b += f'<text x="{W-34}" y="{H-16}" text-anchor="end" font-family="{F}" font-weight="600" font-size="9.5" fill="{GREY}" letter-spacing="1.5">SOURCE: GITHUB GRAPHQL API  /  UPDATED {stamp}</text>'


def header_group():
    return (f'<rect width="{W}" height="{HDR}" fill="{INK}"/><rect width="{W}" height="{HDR}" fill="url(#dots)"/>'
            f'<polygon points="0,0 120,0 96,{HDR} 0,{HDR}" fill="{RED}"/>'
            f'<text x="26" y="48" font-family="{F}" font-size="38" font-weight="800" fill="#0a0a0f">03</text>'
            f'<text x="146" y="34" font-family="{F}" font-size="26" font-weight="800" fill="{PAPER}" letter-spacing="2">GITHUB ACTIVITY</text>'
            f'<text x="147" y="56" font-family="{F}" font-size="12" font-weight="500" fill="{GREY}" letter-spacing="2">LIVE CONTRIBUTIONS FROM THE GITHUB API</text>'
            f'<line x1="146" y1="{HDR-1}" x2="{W}" y2="{HDR-1}" stroke="{RED}" stroke-width="2"/>')
FADE = ""
if THEME == "dark":
    fx, fy = 14 / W, 14 / H
    FADE = (f'<linearGradient id="gxg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset="{fx:.4f}" stop-color="#fff"/><stop offset="{1-fx:.4f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<linearGradient id="gyg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="{fy:.4f}" stop-color="#fff"/><stop offset="{1-fy:.4f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="mhg" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#gxg)"/></mask>'
            f'<mask id="mvg" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#gyg)"/></mask>')
    b = f'<g mask="url(#mvg)"><g mask="url(#mhg)">{b}</g></g>'
b = header_group() + f'<g transform="translate(0,{HDR})">{b}</g>'
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+HDR}" viewBox="0 0 {W} {H+HDR}" role="img" aria-label="Live GitHub contribution chart"><defs>{FONTCSS}{dots}{FADE}</defs>{b}</svg>'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print("wrote", os.path.normpath(OUT), "| total", cal["totalContributions"], "commits", cc["totalCommitContributions"], "PRs", cc["totalPullRequestContributions"], "issues", cc["totalIssueContributions"], "streak", streak, longest)
