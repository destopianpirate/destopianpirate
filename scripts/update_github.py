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
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""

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

W, H = 900, 676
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
b += f'<text x="{cx}" y="{cy-22}" text-anchor="middle" font-family="{F}" font-weight="700" font-size="8.5" fill="{PAPER}" letter-spacing="2">LAST 12 MONTHS</text>'

# ---- stat tiles ----
tiles = [("COMMITS", cc["totalCommitContributions"]), ("PULL REQUESTS", cc["totalPullRequestContributions"]), ("ACTIVE DAYS", active),
         ("CURRENT STREAK", streak), ("LONGEST STREAK", longest), ("BEST DAY", best)]
tw, th, g = 124, 112, 10
tx0 = 490; ty0 = cy - (2 * th + g) // 2 - 18
for i, (lab, val) in enumerate(tiles):
    x = tx0 + (i % 3) * (tw + g); y = ty0 + (i // 3) * (th + g)
    b += f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" fill="{PANEL}" stroke="{DIM}" stroke-width="2"/><rect x="{x}" y="{y}" width="6" height="{th}" fill="{RED if i < 3 else GOLD}"/>'
    b += f'<text x="{x+20}" y="{y+64}" font-family="{F}" font-weight="800" font-size="40" fill="{GOLD if i < 3 else PAPER}">{val}</text>'
    b += f'<text x="{x+20}" y="{y+90}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="0.8">{lab}</text>'
bd = datetime.strptime(best_date, "%Y-%m-%d").strftime("%d %b %Y").upper()
yy = ty0 + 2 * th + g + 26
b += f'<text x="{tx0}" y="{yy}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">PEAK: {best} CONTRIBUTIONS ON {bd}</text>'
b += f'<text x="{tx0}" y="{yy+20}" font-family="{F}" font-weight="700" font-size="10.5" fill="{GREY}" letter-spacing="1.5">OUTER RING: ONE RAY PER DAY, LONGER = MORE</text>'

# ---- diamond calendar: every one of the 365 days ----
nz = sorted(c for c in counts if c)
def q(f): return nz[min(len(nz) - 1, int(len(nz) * f))] if nz else 1
t1, t2, t3 = q(.25), q(.5), q(.8)
def level(c): return 0 if not c else 1 if c <= t1 else 2 if c <= t2 else 3 if c <= t3 else 4
cx0, cy0, p = 66, 520, 14.6
b += f'<text x="34" y="478" font-family="{F}" font-weight="700" font-size="11" fill="{RED}" letter-spacing="3">EVERY DAY, ONE DIAMOND</text>'
b += f'<text x="{W-34}" y="478" text-anchor="end" font-family="{F}" font-weight="700" font-size="10" fill="{GREY}" letter-spacing="1.5">BIGGER AND BRIGHTER = MORE COMMITS</text>'
for r, lab in ((1, "MON"), (3, "WED"), (5, "FRI")):
    b += f'<text x="34" y="{cy0 + r*p + 3:.0f}" font-family="{F}" font-weight="700" font-size="8.5" fill="{GREY}" letter-spacing="1">{lab}</text>'
last_m = None; last_wi = -9
for wi, wkdays in enumerate(cal["weeks"]):
    first = wkdays["contributionDays"][0]
    m = first["date"][5:7]
    if m != last_m and first["date"][8:] <= "14" or (wi == 0):
        if m != last_m and wi - last_wi >= 3:
            last_wi = wi
            nm = datetime.strptime(first["date"], "%Y-%m-%d").strftime("%b").upper()
            b += f'<text x="{cx0 + wi*p - 6:.0f}" y="{cy0 - 14}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">{nm}</text>'
        last_m = m
    for d in wkdays["contributionDays"]:
        c = d["contributionCount"]; lv = level(c)
        x = cx0 + wi * p; y = cy0 + d["weekday"] * p
        delay = f"{wi * 0.035:.2f}s"
        fade = f'<animate attributeName="opacity" from="0" to="1" dur=".4s" begin="{delay}"/>'
        if lv == 0:
            b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.3" fill="{DIM}">{fade}</circle>'
            continue
        h = [0, 3.0, 4.4, 5.8, 7.2][lv]
        col = [DIM, RED, RED, GOLD, PAPER][lv]
        op = [1, .55, 1, 1, 1][lv]
        b += f'<polygon points="{x:.1f},{y-h:.1f} {x+h:.1f},{y:.1f} {x:.1f},{y+h:.1f} {x-h:.1f},{y:.1f}" fill="{col}" opacity="{op}">{fade}</polygon>'
        if lv == 4:
            b += (f'<polygon points="{x:.1f},{y-h-3:.1f} {x+h+3:.1f},{y:.1f} {x:.1f},{y+h+3:.1f} {x-h-3:.1f},{y:.1f}" fill="none" stroke="{GOLD}" stroke-width="1">'
                  f'<animate attributeName="opacity" values=".9;0;.9" dur="3s" begin="{(wi % 8) * 0.35:.2f}s" repeatCount="indefinite"/></polygon>')
# today marker
td = cal["weeks"][-1]["contributionDays"][-1]
tx_, ty_ = cx0 + (len(cal["weeks"]) - 1) * p, cy0 + td["weekday"] * p
b += f'<rect x="{tx_-9:.1f}" y="{ty_-9:.1f}" width="18" height="18" fill="none" stroke="{RED}" stroke-width="1.5"><animate attributeName="opacity" values="1;0;1" dur="1.6s" repeatCount="indefinite"/></rect>'
# legend
lx = W - 34 - 150
b += f'<text x="{lx}" y="{cy0 + 7*p + 18:.0f}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">LESS</text>'
for k in range(5):
    x = lx + 40 + k * 17; y = cy0 + 7 * p + 15
    if k == 0: b += f'<circle cx="{x}" cy="{y}" r="1.6" fill="{DIM}"/>'
    else:
        h = [0, 3.0, 4.4, 5.8, 7.2][k]; col = [DIM, RED, RED, GOLD, PAPER][k]
        b += f'<polygon points="{x},{y-h} {x+h},{y} {x},{y+h} {x-h},{y}" fill="{col}" opacity="{[1,.55,1,1,1][k]}"/>'
b += f'<text x="{lx + 40 + 5*17 + 2}" y="{cy0 + 7*p + 18:.0f}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">MORE</text>'
b += f'<text x="34" y="{cy0 + 7*p + 18:.0f}" font-family="{F}" font-weight="700" font-size="9" fill="{GREY}" letter-spacing="1">LAST 12 MONTHS  /  {active} ACTIVE DAYS</text>'

stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC").upper()
b += f'<text x="{W-34}" y="{H-16}" text-anchor="end" font-family="{F}" font-weight="600" font-size="9.5" fill="{GREY}" letter-spacing="1.5">SOURCE: GITHUB GRAPHQL API  /  UPDATED {stamp}</text>'

svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live GitHub contribution chart"><defs>{FONTCSS}{dots}</defs>{b}</svg>'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print("wrote", os.path.normpath(OUT), "| total", cal["totalContributions"], "commits", cc["totalCommitContributions"], "PRs", cc["totalPullRequestContributions"], "issues", cc["totalIssueContributions"], "streak", streak, longest)
