"""Regenerate the project card images with live language bars.

Usage: python build_cards.py <repo-root> [dark|light]
"""
import re, os, io, base64, subprocess, random, textwrap, html, sys, json

OUT = sys.argv[1]
os.makedirs(OUT + "/assets", exist_ok=True)

THEME = sys.argv[2] if len(sys.argv) > 2 else "dark"
INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#0a0a0f", "#13131c", "#f4f1ea", "#e63946", "#f4c542", "#8d8d9b", "#2a2a38"
DK, CR = "#0a0a0f", "#f4f1ea"   # fixed ink / cream, for text drawn on coloured shapes
if THEME == "light":
    INK, PANEL, PAPER, RED, GOLD, GREY, DIM = "#f6f3ec", "#ebe6da", "#14141c", "#e63946", "#c98a00", "#5d5d6c", "#d6d0c2"
SUF = "-light" if THEME == "light" else ""
FONT = "'Plus Jakarta Sans','Segoe UI',Helvetica,Arial,sans-serif"
SANS = BODY = MONO = FONT
_b64 = base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PlusJakartaSans-subset.woff2"), "rb").read()).decode()
FONTCSS = f"<style>@font-face{{font-family:'Plus Jakarta Sans';src:url(data:font/woff2;base64,{_b64}) format('woff2');font-weight:200 800;font-style:normal}}</style>"
esc = html.escape

# ---------- icons ----------
_cache = {}
def icon_path(slug):
    if slug in _cache: return _cache[slug]
    try:
        s = subprocess.run(["curl", "-s", "-m", "20", f"https://cdn.simpleicons.org/{slug}"], capture_output=True, text=True).stdout
        m = re.search(r'<path d="([^"]+)"', s)
        d = m.group(1) if m else None
    except Exception:
        d = None
    if not d:
        s2 = subprocess.run(["curl","-s","-m","20",f"https://cdn.jsdelivr.net/npm/simple-icons@11.14.0/icons/{slug}.svg"],capture_output=True,text=True).stdout
        m = re.search(r'<path d="([^"]+)"', s2); d = m.group(1) if m else None
    if not d: print("MISSING ICON", slug)
    _cache[slug] = d
    return d

def icon(slug, color, x, y, size):
    d = icon_path(slug)
    if not d: return ""
    col = PAPER if color.upper() in ("#000000", "#000020", "#003B57") else color
    return f'<path transform="translate({x},{y}) scale({size/24:.4f})" fill="{col}" d="{d}"/>'

def fade_defs(mid, w, h, inset=14):
    fx = inset / w; fy = inset / h
    return (f'<linearGradient id="gx{mid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset="{fx:.4f}" stop-color="#fff"/><stop offset="{1-fx:.4f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<linearGradient id="gy{mid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="{fy:.4f}" stop-color="#fff"/><stop offset="{1-fy:.4f}" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="mh{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#gx{mid})"/></mask>'
            f'<mask id="mv{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#gy{mid})"/></mask>')

def fade_wrap(mid, content):
    return f'<g mask="url(#mv{mid})"><g mask="url(#mh{mid})">{content}</g></g>'

def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<defs>{FONTCSS}{defs}</defs>{body}</svg>')

def save(name, s):
    open(f"{OUT}/assets/{name[:-4]}{SUF}.svg", "w", encoding="utf-8").write(s)

dots = f'<pattern id="dots" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="2" cy="2" r="1.1" fill="{PAPER}" opacity=".16"/></pattern>'

# ---------- HERO ----------

# ---------------------------------------------------------------------------
# Live per-project language totals.
#   PROFILE_TOKEN  read-only token that can see your private repos (Actions secret)
#   PROJECT_REPOS  JSON secret: {"Card name": ["repo", ...]}  (private repo names
#                  live ONLY in this secret, never in the code or the images)
# Only language byte totals ever reach the SVGs.  Nothing here prints repo names.
# ---------------------------------------------------------------------------
import urllib.request
USER = os.environ.get("GH_USER", "destopianpirate")
def _langs(repo, tok):
    req = urllib.request.Request(f"https://api.github.com/repos/{USER}/{repo}/languages",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)
def fetch_live():
    tok = os.environ.get("PROFILE_TOKEN")
    mapping = os.environ.get("PROJECT_REPOS")
    if not tok or not mapping:
        return None
    cache = os.environ.get("LANG_CACHE")
    if cache and os.path.exists(cache):
        return json.load(open(cache))
    out = {}
    for card, repos in json.loads(mapping).items():
        tot = {}
        for r in repos:
            try:
                for k, v in _langs(r, tok).items(): tot[k] = tot.get(k, 0) + v
            except Exception:
                pass
        out[card] = tot
    if cache: json.dump(out, open(cache, "w"))
    return out
LIVE_LANGS = fetch_live()
if LIVE_LANGS is None:
    print("No PROFILE_TOKEN / PROJECT_REPOS: leaving the existing project cards untouched.")
    raise SystemExit(0)

quests = [
 ("JICQuiz", "LIVE", "USED BY 5 SCHOOLS", "Mobile-first quiz platform for teachers and students with server-enforced timers, CSV import and export, QR sharing and an English and Hindi UI.", [("nextdotjs","#000000"),("typescript","#3178C6"),("supabase","#3ECF8E"),("postgresql","#8FB4FF")], "Next.js / Supabase / TypeScript"),
 ("AcadX", "LIVE", "USED BY 200+ STUDENTS", "Glassmorphic academic portal for IITGN students: timetables, grades, daily mess menu and an integrated Gemini AI study companion.", [("react","#61DAFB"),("vite","#646CFF"),("framer","#0055FF"),("google","#4285F4")], "React / Vite / Gemini"),
 ("OcAWR", "BUILDING", "", "Octrops Agentic Web Runtime: a Playwright-driven Edge browser inside a web app with a local-first AI sidebar, vision, ad blocking and voice.", [("javascript","#F7DF1E"),("playwright","#2EAD33"),("microsoftedge","#0078D7"),("nodedotjs","#5FA04E")], "Playwright / Gemma 4 / Whisper"),
 ("Churn Predictor", "LIVE", "", "Subscription churn predictor that spots at-risk listeners early from engagement patterns, with live FastAPI inference and retention simulations.", [("python","#3776AB"),("fastapi","#009688"),("jupyter","#F37626"),("react","#61DAFB")], "LightGBM / FastAPI / Python"),
 ("Cura", "BUILDING", "", "CURA, Care Unified for Rural Areas: a web platform built to bring care services together for rural communities.", [("typescript","#3178C6"),("react","#61DAFB"),("nextdotjs","#000000")], "TypeScript / Web"),
 ("Octrops Code", "LIVE", "", "Privacy-first AI coding assistant for VS Code with a multi-provider gateway to 17+ LLMs and zero telemetry.", [("typescript","#3178C6"),("nodedotjs","#5FA04E"),("google","#4285F4"),("openai","#000000")], "TypeScript / Node.js / Gemini"),
 ("QS IITGN", "LIVE", "", "Interactive home of the Quizzing Society: daily trivia engine, timeline of events and an offline-ready PWA.", [("html5","#E34F26"),("javascript","#F7DF1E"),("greensock","#88CE02")], "JavaScript / GSAP"),
 ("AssignmentAI", "LIVE", "", "Vision-capable helper that reads handwritten and digital assignments and explains solutions step by step.", [("react","#61DAFB"),("google","#4285F4"),("python","#3776AB"),("vite","#646CFF")], "React / Gemini / Python"),
 ("FamShield", "APP", "", "Cross-platform family safety app with live location, geo-fencing and low-latency remote commands.", [("react","#61DAFB"),("expo","#000020"),("firebase","#FFCA28"),("typescript","#3178C6")], "React Native / Firebase"),
 ("RoadGuard AI", "EDGE AI", "", "Edge vision system that detects road defects with YOLOv8 and maps each one to GPS coordinates.", [("python","#3776AB"),("pytorch","#EE4C2C"),("googlemaps","#4285F4")], "YOLOv8 / Python / Maps API"),
]
def quest(i, q):
    W, H = 440, 258
    name, status, metric, desc, logos, stackline = q
    extra = (f'<radialGradient id="wash" cx="0.05" cy="1" r="1.1"><stop offset="0" stop-color="{RED}" stop-opacity=".55"/><stop offset=".5" stop-color="{RED}" stop-opacity=".12"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>')
    extra += f'<linearGradient id="nf" gradientUnits="userSpaceOnUse" x1="{W}" y1="0" x2="{W-340}" y2="0"><stop offset="0" stop-color="{RED}" stop-opacity=".42"/><stop offset=".75" stop-color="{RED}" stop-opacity=".07"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
    bg = (f'<rect width="{W}" height="{H}" fill="{INK}"/><rect width="{W}" height="{H}" fill="url(#wash)"/>'
          f'<text x="{W-8}" y="{H-34}" text-anchor="end" font-family="{SANS}" font-size="{190 if i < 9 else 160}" font-weight="800" fill="url(#nf)" letter-spacing="-6">{i+1:02d}</text>')
    LC = {"TypeScript":"#3178C6","JavaScript":"#F7DF1E","Python":"#3776AB","HTML":"#E34F26","CSS":"#8A63D2","Jupyter Notebook":"#DA5B0B","Kotlin":"#A97BFF","Swift":"#F05138","SCSS":"#C6538C","Shell":"#89E051","Dockerfile":"#4B6C7A"}
    LD = LIVE_LANGS.get(name, {})
    if not LD:
        print('no language data for a card; keeping its existing image')
        return
    tot = sum(LD.values()) or 1
    items = sorted(LD.items(), key=lambda x: -x[1])
    top = [(k, v) for k, v in items if v / tot >= .02][:5]
    rest = tot - sum(v for _, v in top)
    segs = ""; lab = ""; x = 30.0; lx = 30
    for k, v in top + ([("Other", rest)] if rest / tot >= .02 else []):
        wseg = (W - 60) * v / tot; c = LC.get(k, "#8d8d9b")
        segs += f'<rect x="{x:.1f}" y="214" width="{max(wseg-1.5,1):.1f}" height="7" fill="{c}"><animate attributeName="width" from="0" to="{max(wseg-1.5,1):.1f}" dur=".8s"/></rect>'
        txt = f"{k} {100*v/tot:.0f}%"
        lab += f'<circle cx="{lx+4}" cy="238" r="4" fill="{c}"/><text x="{lx+13}" y="242" font-family="{MONO}" font-size="10" font-weight="600" fill="{PAPER}" opacity=".85">{esc(txt)}</text>'
        lx += 13 + len(txt) * 6.1 + 12
        x += wseg
    LINK = {"JICQuiz":"jicquiz.vercel.app","AcadX":"iitgn.vercel.app","Churn Predictor":"es335.vercel.app","Octrops Code":"octrops.vercel.app","QS IITGN":"qsiitgn.vercel.app","AssignmentAI":"asignmentai.vercel.app"}
    link_svg = ""
    if name in LINK:
        link_svg = (f'<polygon points="140,25 148,29.5 140,34" fill="{GOLD}"/>'
                    f'<text x="154" y="34" font-family="{MONO}" font-size="11" font-weight="800" fill="{PAPER}" letter-spacing="2">VISIT</text>'
                    f'<line x1="154" y1="38" x2="{154+5*9.2:.0f}" y2="38" stroke="{GOLD}" stroke-width="1.5"/>')
    langs_svg = f'<text x="30" y="207" font-family="{MONO}" font-size="9.5" font-weight="800" fill="{GREY}" letter-spacing="2">LANGUAGES</text>{segs}{lab}' if LD else ""
    wrapped = textwrap.wrap(desc, 52)[:3]
    d = "".join(f'<text x="30" y="{98+k*18}" font-family="{BODY}" font-size="12.5" fill="{PAPER}" opacity=".85">{esc(l)}</text>' for k, l in enumerate(wrapped))
    ic = "".join(icon(s, c, 30 + k*34, 160, 22) for k, (s, c) in enumerate(logos))
    body = f'''
{bg}
<rect x="3" y="3" width="{W-6}" height="{H-6}" fill="none" stroke="{PAPER}" stroke-width="3"/>
<text x="30" y="34" font-family="{MONO}" font-size="11" font-weight="bold" fill="{RED}" letter-spacing="3">PROJECT {i+1:02d}</text>
<text x="30" y="68" font-family="{SANS}" font-size="24" font-weight="900" fill="{PAPER}">{esc(name.upper())}</text>
{d}
<line x1="30" y1="148" x2="{W-30}" y2="148" stroke="{DIM}" stroke-width="2"/>
{ic}
{langs_svg}
{link_svg}
<text x="{W-30}" y="{164 if metric else 178}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{GREY}">{esc(stackline)}</text>
{f'<text x="{W-30}" y="184" text-anchor="end" font-family="{MONO}" font-size="12" font-weight="bold" fill="{GOLD}" letter-spacing="1">{esc(metric)}</text>' if metric else ''}
<g transform="translate({W-30-max(72,len(status)*11+12)},18) rotate(6 36 12)"><rect width="{max(72,len(status)*11+12)}" height="24" fill="none" stroke="{GOLD}" stroke-width="2.5"/>
<text x="{max(72,len(status)*11+12)/2}" y="17" text-anchor="middle" font-family="{MONO}" font-size="12" font-weight="bold" fill="{GOLD}" letter-spacing="2">{status}
</text><animate attributeName="opacity" values="1;.55;1" dur="3.4s" repeatCount="indefinite"/></g>
'''
    if THEME == "dark":
        body = fade_wrap("q", body); extra += fade_defs("q", W, H)
    save(f"quest-{i+1:02d}.svg", svg(W, H, body, dots + extra))
for i, q in enumerate(quests): quest(i, q)
print("cards updated:", THEME)
