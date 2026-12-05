"""Fetch public data from the GitHub REST API and render assets/github.svg.

Uses only the standard library. Reads GITHUB_TOKEN (or `gh auth token`) when
available to raise the rate limit; only public data is ever shown.
"""
import html, json, os, subprocess, sys, urllib.request
from collections import Counter
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "destopianpirate")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "github.svg")
INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#0a0a0f", "#13131c", "#f4f1ea", "#e63946", "#f4c542", "#8d8d9b", "#2a2a38"
SANS = BODY = MONO = "'Plus Jakarta Sans','Segoe UI',Helvetica,Arial,sans-serif"
import base64
_font = base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PlusJakartaSans-subset.woff2"), "rb").read()).decode()
FONTCSS = f"<style>@font-face{{font-family:'Plus Jakarta Sans';src:url(data:font/woff2;base64,{_font}) format('woff2');font-weight:200 800;font-style:normal}}</style>"
esc = html.escape

def token():
    t = os.environ.get("GITHUB_TOKEN")
    if t: return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip() or None
    except Exception:
        return None

TOKEN = token()
def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    if TOKEN: req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def ago(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = (datetime.now(timezone.utc) - d).total_seconds()
    for n, u in ((86400*365, "y"), (86400*30, "mo"), (86400, "d"), (3600, "h"), (60, "m")):
        if s >= n: return f"{int(s//n)}{u} ago"
    return "just now"

def clip(t, n):
    t = " ".join((t or "").split())
    return t if len(t) <= n else t[:n-1] + "..."

user = api(f"/users/{USER}")
repos = [r for r in api(f"/users/{USER}/repos?per_page=100&sort=pushed") if not r["fork"]]
stars = sum(r["stargazers_count"] for r in repos)
langs = Counter(r["language"] for r in repos if r["language"]).most_common(5)
latest = []
for r in sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[:5]:
    try:
        c = api(f"/repos/{USER}/{r['name']}/commits?per_page=1")[0]
        msg = c["commit"]["message"].split("\n")[0]
    except Exception:
        msg = "updated"
    latest.append((r["name"], msg, r["pushed_at"]))

W, H = 900, 400
dots = f'<pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="2" cy="2" r="1.1" fill="{PAPER}" opacity=".16"/></pattern>'
b = f'<rect width="{W}" height="{H}" fill="{PANEL}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>'
b += f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="none" stroke="{PAPER}" stroke-width="3"/>'

tiles = [("PUBLIC REPOS", user["public_repos"]), ("FOLLOWERS", user["followers"]), ("FOLLOWING", user["following"]), ("STARS EARNED", stars)]
for i, (lab, val) in enumerate(tiles):
    x = 28 + (i % 2) * 150; y = 30 + (i // 2) * 96
    b += f'<rect x="{x}" y="{y}" width="140" height="86" fill="{INK}" stroke="{DIM}" stroke-width="2"/><rect x="{x}" y="{y}" width="6" height="86" fill="{RED}"/>'
    b += f'<text x="{x+20}" y="{y+50}" font-family="{SANS}" font-weight="800" font-size="34" fill="{GOLD}">{val}</text>'
    b += f'<text x="{x+20}" y="{y+70}" font-family="{MONO}" font-size="10" fill="{GREY}" letter-spacing="1">{lab}</text>'

b += f'<text x="28" y="240" font-family="{MONO}" font-size="12" font-weight="bold" fill="{RED}" letter-spacing="3">TOP LANGUAGES</text>'
top = langs[0][1] if langs else 1
for i, (lang, n) in enumerate(langs):
    y = 262 + i * 24
    w = 150 * n / top
    b += f'<text x="28" y="{y+10}" font-family="{MONO}" font-size="11" fill="{PAPER}">{esc(lang)}</text>'
    b += f'<rect x="128" y="{y}" width="150" height="10" fill="{DIM}"/><rect x="128" y="{y}" width="{w:.0f}" height="10" fill="{RED}"><animate attributeName="width" from="0" to="{w:.0f}" dur="1s" begin="{i*0.12:.2f}s"/></rect>'
    b += f'<text x="288" y="{y+10}" font-family="{MONO}" font-size="11" fill="{GOLD}">{n}</text>'

b += f'<line x1="330" y1="30" x2="330" y2="{H-30}" stroke="{DIM}" stroke-width="2" stroke-dasharray="6 6"/>'
b += f'<text x="360" y="44" font-family="{MONO}" font-size="12" font-weight="bold" fill="{RED}" letter-spacing="3">LATEST PUSHES</text>'
for i, (name, msg, when) in enumerate(latest):
    y = 62 + i * 58
    b += f'<rect x="360" y="{y}" width="510" height="48" fill="{INK}" stroke="{DIM}" stroke-width="2"/><rect x="360" y="{y}" width="6" height="48" fill="{GOLD}"/>'
    b += f'<text x="380" y="{y+20}" font-family="{SANS}" font-weight="800" font-size="14" fill="{PAPER}">{esc(clip(name, 30).upper())}</text>'
    b += f'<text x="380" y="{y+38}" font-family="{BODY}" font-size="12" fill="{GREY}">{esc(clip(msg, 62))}</text>'
    b += f'<text x="858" y="{y+20}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{GOLD}">{ago(when)}</text>'
stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC").upper()
b += f'<text x="{W-30}" y="{H-18}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{GREY}" letter-spacing="1">DATA: api.github.com  |  UPDATED {stamp}</text>'

svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live GitHub data"><defs>{FONTCSS}{dots}</defs>{b}</svg>'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print("wrote", os.path.normpath(OUT), "| repos", user["public_repos"], "stars", stars, "langs", langs)
