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
OUT = os.path.join(HERE, "..", "assets", "github.svg")
INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#0a0a0f", "#13131c", "#f4f1ea", "#e63946", "#f4c542", "#8d8d9b", "#2a2a38"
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
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token()}", "User-Agent": "profile-readme", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if "errors" in d: raise SystemExit(d["errors"])
    return d["data"]["user"]["contributionsCollection"]

cc = fetch()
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

W, H = 900, 640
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
    anim = f'<animate attributeName="stroke-dashoffset" from="1" to="0" dur=".5s" begin="{i*0.004:.3f}s"/>' if c else ""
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
b += f'<text x="{cx}" y="{cy-22}" text-anchor="middle" font-family="{F}" font-weight="700" font-size="8.5" fill="{PAPER}" letter-spacing="2">LAST 365 DAYS</text>'

# ---- stat tiles ----
tiles = [("COMMITS", cc["totalCommitContributions"]), ("PULL REQUESTS", cc["totalPullRequestContributions"]), ("ISSUES", cc["totalIssueContributions"]),
         ("PR REVIEWS", cc["totalPullRequestReviewContributions"]), ("NEW REPOS", cc["totalRepositoryContributions"]), ("ACTIVE DAYS", active),
         ("CURRENT STREAK", streak), ("LONGEST STREAK", longest), ("BEST DAY", best)]
tx0, ty0, tw, th, g = 490, 34, 124, 92, 10
for i, (lab, val) in enumerate(tiles):
    x = tx0 + (i % 3) * (tw + g); y = ty0 + (i // 3) * (th + g)
    b += f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" fill="{PANEL}" stroke="{DIM}" stroke-width="2"/><rect x="{x}" y="{y}" width="6" height="{th}" fill="{RED if i < 6 else GOLD}"/>'
    b += f'<text x="{x+20}" y="{y+52}" font-family="{F}" font-weight="800" font-size="34" fill="{GOLD if i < 6 else PAPER}">{val}</text>'
    b += f'<text x="{x+20}" y="{y+75}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="0.8">{lab}</text>'
bd = datetime.strptime(best_date, "%Y-%m-%d").strftime("%d %b %Y").upper()
b += f'<text x="{tx0}" y="{ty0+3*(th+g)+16}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">PEAK: {best} CONTRIBUTIONS ON {bd}</text>'
b += f'<text x="{tx0}" y="{ty0+3*(th+g)+36}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">RAYS = DAYS  /  LONGER = MORE ACTIVITY</text>'

# ---- seismograph of weekly totals ----
sy0, sh = 470, 130
base = sy0 + sh / 2
wk = [sum(w) for w in weeks]
wmax = max(wk) or 1
x0, x1 = 34, W - 34
step = (x1 - x0) / (len(wk) - 1)
pts = []
for i, v in enumerate(wk):
    x = x0 + i * step
    amp = (v / wmax) * (sh / 2 - 12)
    pts.append((x, base - amp)); pts.append((x + step / 2, base + amp * 0.75))
path = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
b += f'<text x="34" y="{sy0-8}" font-family="{F}" font-weight="700" font-size="11" fill="{RED}" letter-spacing="3">WEEKLY PULSE</text>'
b += f'<text x="{W-34}" y="{sy0-8}" text-anchor="end" font-family="{F}" font-weight="700" font-size="10" fill="{GREY}" letter-spacing="1.5">PEAK WEEK: {wmax}</text>'
b += f'<rect x="{x0}" y="{sy0}" width="{x1-x0}" height="{sh}" fill="{PANEL}" stroke="{DIM}" stroke-width="2"/>'
for k in range(1, 6):
    b += f'<line x1="{x0}" y1="{sy0+k*sh/6:.0f}" x2="{x1}" y2="{sy0+k*sh/6:.0f}" stroke="{DIM}" stroke-width="1" opacity=".6"/>'
b += f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="{RED}" stroke-width="1.5" opacity=".6"/>'
b += f'<path d="{path}" fill="none" stroke="{GOLD}" stroke-width="2" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" from="1" to="0" dur="3s"/></path>'
b += f'<rect x="{x0}" y="{sy0}" width="3" height="{sh}" fill="{RED}" opacity=".9"><animate attributeName="x" from="{x0}" to="{x1-3}" dur="7s" repeatCount="indefinite"/></rect>'

stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC").upper()
b += f'<text x="{W-34}" y="{H-14}" text-anchor="end" font-family="{F}" font-weight="600" font-size="9.5" fill="{GREY}" letter-spacing="1.5">SOURCE: GITHUB GRAPHQL API  /  UPDATED {stamp}</text>'

svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live GitHub contribution chart"><defs>{FONTCSS}{dots}</defs>{b}</svg>'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print("wrote", os.path.normpath(OUT), "| total", cal["totalContributions"], "commits", cc["totalCommitContributions"], "PRs", cc["totalPullRequestContributions"], "issues", cc["totalIssueContributions"], "streak", streak, longest)
