"""Generate the themed SVG cards for the GitHub profile README.

Usage:
  npm i @fontsource/inter            # only used to measure text for line wrapping
  pip install fonttools brotli
  python scripts/cards/build.py assets node_modules/@fontsource

Cards use the viewer's system fonts (SF Pro / Segoe UI, SF Mono / Consolas), the same
stacks as the header, so nothing is embedded except the FausCrew app icon.
"""
import base64, os, sys
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, FS = sys.argv[1], sys.argv[2]

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

_m = {}
def _metrics(w):
    w = 600 if w >= 600 else (500 if w >= 500 else 400)
    if w not in _m:
        out = []
        for r in ("latin", "latin-ext"):
            f = TTFont(os.path.join(FS, f"inter/files/inter-{r}-{w}-normal.woff2"))
            out.append((f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm))
        _m[w] = out
    return _m[w]

def measure(text, w=400, size=16, mono=False):
    if mono:
        return len(text) * size * 0.6
    total = 0
    for ch in text:
        for cmap, hmtx, upm in _metrics(w):
            g = cmap.get(ord(ch))
            if g:
                total += hmtx[g][0] / upm * size
                break
        else:
            total += 0.55 * size
    return total * 1.04  # headroom: SF Pro / Segoe run a little wider than Inter

def wrap(text, maxw, w=400, size=16):
    lines, cur = [], ""
    for word in text.split(" "):
        cand = (cur + " " + word).strip()
        if measure(cand, w, size) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur); cur = word
    return lines + [cur]

# Palette: Burgundy Wine #5B0F18 · Soft Cream #F8F1E7 · Deep Black #0B0B0B, with warm greys between them.
_INK = dict(fg="#0b0b0b", muted="#4b4540", faint="#8d847a", green="#5b0f18", a1="#5b0f18", a2="#7d1b27", tag="#5b0f18")
THEMES = {
    "white": dict(_INK, bg="#f8f1e7", border="#e2d3c3", grid="#0b0b0b", grid_o=0.04, chip="#5b0f18", chip_o=0.06,
                  glowc="#5b0f18", glow_o=0.16, shadec="#0b0b0b", shade_o=0.10, edge_o=0.10),
    "paper": dict(_INK, bg="#fcf8f2", border="#e6d8c8", grid="#0b0b0b", grid_o=0.04, chip="#5b0f18", chip_o=0.06,
                  glowc="#5b0f18", glow_o=0.14, shadec="#0b0b0b", shade_o=0.09, edge_o=0.09),
    "stone": dict(_INK, bg="#efe3d4", border="#dcc9b5", faint="#857b70", grid="#0b0b0b", grid_o=0.05, chip="#ffffff", chip_o=0.6,
                  glowc="#5b0f18", glow_o=0.12, shadec="#0b0b0b", shade_o=0.08, edge_o=0.07),
    "wine": dict(bg="#5b0f18", fg="#f8f1e7", muted="#e3cfc6", faint="#c09894", border="#7a2530", green="#f8f1e7",
                 a1="#f8f1e7", a2="#e8c9bd", tag="#f0d6c8", grid="#f8f1e7", grid_o=0.06, chip="#f8f1e7", chip_o=0.08,
                 glowc="#e7a3a0", glow_o=0.20, shadec="#0b0b0b", shade_o=0.55, edge_o=0.22),
    "black": dict(bg="#0b0b0b", fg="#f8f1e7", muted="#a8a097", faint="#6f6860", border="#262321", green="#c25a66",
                  a1="#c25a66", a2="#8f2a36", tag="#c25a66", grid="#f8f1e7", grid_o=0.04, chip="#f8f1e7", chip_o=0.06,
                  glowc="#9b2433", glow_o=0.45, shadec="#5b0f18", shade_o=0.35, edge_o=0.0),
}

class Card:
    def __init__(self, w, h, theme, label):
        self.w, self.h, self.t, self.label, self.body = w, h, THEMES[theme], label, []
        self.n = 0

    def text(self, x, y, segs, size=16, w=400, fill=None, mono=False, ls=0, anchor="start"):
        if isinstance(segs, str):
            segs = [(segs, {})]
        parts = []
        for s, o in segs:
            a = "".join(f' {k}="{v}"' for k, v in (("fill", o.get("fill")), ("font-weight", o.get("w"))) if v)
            parts.append(f"<tspan{a}>{escape(s)}</tspan>" if a else escape(s))
        self.body.append(f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" font-size="{size}" '
                         f'font-weight="{w}" letter-spacing="{ls}" fill="{fill or self.t["fg"]}" text-anchor="{anchor}">'
                         + "".join(parts) + "</text>")

    def para(self, x, y, text, maxw, size=18, lh=29, fill=None, w=400):
        lines = wrap(text, maxw, w, size)
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, size=size, w=w, fill=fill or self.t["muted"])
        return y + (len(lines) - 1) * lh

    def eyebrow(self, x, y, s, fill=None):
        num, _, rest = s.partition(" — ")
        if rest:  # "01 — About": the number carries the accent
            self.text(x, y, [(num, {"fill": self.t["tag"], "w": 600}), (" — " + rest.upper(), {})],
                      size=14.5, mono=True, ls=2.6, fill=fill or self.t["faint"])
        else:
            self.text(x, y, s.upper(), size=14.5, mono=True, ls=2.6, fill=fill or self.t["faint"])

    def tag(self, x, y, s):
        self.text(x, y, s.upper(), size=14, w=600, mono=True, ls=2, fill=self.t["tag"])

    def title(self, x, y, s, size=30):
        self.text(x, y, s, size=size, w=700, ls=-0.6 if size > 28 else -0.3)

    def chips(self, x, y, items, size=13.5):
        for it in items:
            tw = measure(it, size=size, mono=True)
            self.body.append(f'<rect x="{x}" y="{y - 20}" width="{tw + 24:.1f}" height="30" rx="15" fill="{self.t["chip"]}" '
                             f'fill-opacity="{self.t["chip_o"]}" stroke="{self.t["border"]}"/>')
            self.text(x + 12, y, it, size=size, mono=True, fill=self.t["muted"])
            x += tw + 24 + 8
        return x

    def vline(self, x, y1, y2):
        self.body.append(f'<rect x="{x:.1f}" y="{y1}" width="1" height="{y2 - y1}" fill="{self.t["border"]}"/>')

    def hline(self, x1, x2, y):
        self.body.append(f'<rect x="{x1}" y="{y:.1f}" width="{x2 - x1}" height="1" fill="{self.t["border"]}"/>')

    def raw(self, s): self.body.append(s)

    def inset(self, x, y, w, h, kind, rx=16):
        """A recessed panel in another tone; returns that tone's colours for the text inside."""
        t = THEMES[kind]
        self.n += 1
        g = f"in{self.n}"
        self.body.append(
            f'<radialGradient id="{g}a" cx="1" cy="1" r="0.95"><stop offset="0" stop-color="{t["glowc"]}" stop-opacity="{t["glow_o"]}"/>'
            f'<stop offset="1" stop-color="{t["glowc"]}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="{g}b" cx="0" cy="0" r="0.8"><stop offset="0" stop-color="{t["shadec"]}" stop-opacity="{t["shade_o"] * 0.6}"/>'
            f'<stop offset="1" stop-color="{t["shadec"]}" stop-opacity="0"/></radialGradient>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{t["bg"]}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{g}a)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{g}b)"/>'
            f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="{rx - 0.5}" fill="none" stroke="{t["border"]}"/>')
        return t

    def tree(self, x, y, cmd, rows, t, box=None):
        if box:  # centre the block vertically inside (top, height)
            block = 34 + (len(rows) - 1) * 26 + 14
            y = box[0] + (box[1] - block) / 2 + 12
        self.text(x, y, [("$ ", {"fill": t["a1"], "w": 700}), (cmd, {"fill": t["fg"]})], size=14, mono=True, fill=t["muted"])
        for i, s in enumerate(rows):
            self.text(x, y + 34 + i * 26, ("└─ " if i == len(rows) - 1 else "├─ ") + s, size=14, mono=True, fill=t["muted"])

    def save(self, name, glow=(0.85, 0.0)):
        t, w, h = self.t, self.w, self.h
        frame = f'''<defs>
  <linearGradient id="acc" x1="0" x2="1"><stop offset="0" stop-color="{t['a1']}"/><stop offset="1" stop-color="{t['a2']}"/></linearGradient>
  <linearGradient id="hair" x1="0" x2="1"><stop offset="0" stop-color="{t['a1']}" stop-opacity="0"/><stop offset="0.5" stop-color="{t['a1']}" stop-opacity="0.55"/><stop offset="1" stop-color="{t['a2']}" stop-opacity="0"/></linearGradient>
  <radialGradient id="glow" cx="{glow[0]}" cy="{glow[1]}" r="0.8" gradientTransform="translate({glow[0]} {glow[1]}) scale(0.55 1) translate({-glow[0]} {-glow[1]})"><stop offset="0" stop-color="{t['glowc']}" stop-opacity="{t['glow_o']}"/><stop offset="0.55" stop-color="{t['glowc']}" stop-opacity="{t['glow_o'] * 0.35:.3f}"/><stop offset="1" stop-color="{t['glowc']}" stop-opacity="0"/></radialGradient>
  <radialGradient id="shade" cx="{1 - glow[0]}" cy="{1 - glow[1]}" r="0.7" gradientTransform="translate({1 - glow[0]} {1 - glow[1]}) scale(0.5 1) translate({glow[0] - 1} {glow[1] - 1})"><stop offset="0" stop-color="{t['shadec']}" stop-opacity="{t['shade_o']}"/><stop offset="1" stop-color="{t['shadec']}" stop-opacity="0"/></radialGradient>
  <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="#0b0b0b" stop-opacity="{t['edge_o']}"/><stop offset="0.2" stop-color="#0b0b0b" stop-opacity="{t['edge_o'] * 0.25:.3f}"/><stop offset="0.38" stop-color="#0b0b0b" stop-opacity="0"/><stop offset="0.62" stop-color="#0b0b0b" stop-opacity="0"/><stop offset="0.8" stop-color="#0b0b0b" stop-opacity="{t['edge_o'] * 0.25:.3f}"/><stop offset="1" stop-color="#0b0b0b" stop-opacity="{t['edge_o']}"/></linearGradient>
  <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_o']}"/></pattern>
  <linearGradient id="gf" x1="0" x2="1"><stop offset="0.45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>
  <mask id="gm"><rect width="{w}" height="{h}" fill="url(#gf)"/></mask>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  <rect width="{w}" height="{h}" fill="url(#grid)" mask="url(#gm)"/>
  <rect width="{w}" height="{h}" fill="url(#glow)"/>
  <rect width="{w}" height="{h}" fill="url(#shade)"/>
  <rect width="{w}" height="{h}" fill="url(#edge)"/>
</g>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="21.5" fill="none" stroke="{t['border']}"/>
<rect x="60" y="0" width="{w - 120}" height="1" fill="url(#hair)"/>'''
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
               f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(self.label)}">\n<title>{escape(self.label)}</title>\n'
               + frame + "\n" + "\n".join(self.body) + "\n</svg>\n")
        open(os.path.join(OUT, name), "w").write(svg)

ICON = "data:image/png;base64," + base64.b64encode(open(os.path.join(HERE, "icon.png"), "rb").read()).decode()
CTA = lambda T, s: [(s, {"w": 600, "fill": T["fg"]}), ("  →", {"fill": T["a1"], "w": 600})]

# ---------- header: white, with a deep-black terminal inset ----------
T = THEMES["white"]
c = Card(1200, 340, "white", "Emre Can Mece — Software Engineer, İstanbul – Kocaeli")
c.eyebrow(64, 86, "Software Engineer  ·  İstanbul – Kocaeli")
c.text(62, 170, "Emre Can Mece", size=72, w=700, ls=-2)
c.raw(f'<rect x="64" y="196" width="72" height="4" rx="2" fill="{T["a1"]}"/>')
b = {"fill": T["fg"], "w": 600}
c.text(64, 244, [("Production APIs in ", {}), (".NET", b), (", real-time systems in ", {}), ("Go", b),
                 (", native apps in ", {}), ("Swift", b), (".", {})], size=25, fill=T["muted"])
c.raw(f'''<g transform="translate(64 286)">
  <circle cx="6" cy="-5" r="5" fill="{T['green']}"><animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/></circle>
  <circle cx="6" cy="-5" r="5" fill="none" stroke="{T['green']}"><animate attributeName="r" values="5;11" dur="2.4s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.6;0" dur="2.4s" repeatCount="indefinite"/></circle>
</g>''')
c.text(86, 286, [("backend developer at ", {}), ("Omnitive", {"fill": T["fg"]}), (" · logistics & retail systems on Azure", {})],
       size=16, mono=True, fill=T["muted"])
k = c.inset(862, 40, 298, 260, "black", rx=18)
c.tree(890, 0, "whoami --stack", ["C# · .NET Core", "Go · Swift · Python", "SQL Server · Cosmos DB",
                                  "Redis · Service Bus", "Azure · Azure DevOps", "Docker · Hangfire"], k, box=(40, 260))
c.save("header.svg", glow=(0.62, 0.0))

# ---------- experience: white, the six areas sit on a stone panel ----------
c = Card(1200, 600, "white", "Experience — Backend Developer at Omnitive, May 2024 to present. .NET Core microservices, "
         "customer integrations, SQL Server and Cosmos DB, Hangfire, Azure Service Bus, Redis, Azure DevOps.")
c.eyebrow(64, 80, "01 — Experience")
c.title(64, 140, "Backend Developer", size=42)
c.text(64, 180, [("Omnitive", {"fill": T["a1"], "w": 600}), ("  ·  İstanbul  ·  May 2024 – Present", {})], size=23, fill=T["muted"])
y = c.para(64, 236, "I build and run .NET Core services for logistics and retail customers on Azure: REST APIs, "
           "integrations, messaging, background processing and the production support that keeps them healthy.", 1072, size=26, lh=39)
items = [
    ("Services", "Secure, maintainable .NET Core microservices and REST APIs."),
    ("Integrations", "Customer-specific integrations over REST, SOAP and WCF."),
    ("Data", "Data models and query tuning in SQL Server and Azure Cosmos DB."),
    ("Async work", "Hangfire jobs, Azure Service Bus messaging, Redis caching."),
    ("Delivery", "Azure DevOps CI/CD pipelines and production incident resolution."),
    ("Teamwork", "Analysis to release with web and mobile teams in Scrum."),
]
colw = (1136 - 64) / 3
BODY, LH = 24, 35
lines = lambda t: len(wrap(t, colw - 56, 400, BODY))
rows_h = [max(lines(b) for _, b in items[r * 3:r * 3 + 3]) for r in range(2)]
top = y + 40
panel_h = 44 + sum(40 + n * LH for n in rows_h) + 18 * (len(rows_h) - 1) + 14
k = c.inset(40, top, 1120, panel_h, "stone", rx=18)
ry = top + 52
for r in range(2):
    for col in range(3):
        lab, body = items[r * 3 + col]
        x = 64 + col * colw + (28 if col else 0)
        c.tag(x, ry, lab)
        c.para(x, ry + 36, body, colw - 56, size=BODY, lh=LH, fill=k["muted"])
    ry += 40 + rows_h[r] * LH + 18
for col in (1, 2):
    c.body.append(f'<rect x="{64 + col * colw:.1f}" y="{top + 26}" width="1" height="{panel_h - 52}" fill="{k["border"]}"/>')
dy = top + panel_h + 50
c.text(64, dy, "DOMAIN", size=14, w=600, mono=True, ls=2, fill=T["faint"])
c.chips(168, dy + 1, ["Shipping", "Carrier integrations", "Inventory", "Billing", "Returns"])
c.h = dy + 40
c.save("experience.svg", glow=(0.0, 0.0))

# ---------- toolkit: the one full burgundy card ----------
T = THEMES["wine"]
c = Card(1200, 345, "wine", "Toolkit — Languages: .NET/C#, Go, Swift, Python. Cloud: Azure, Azure DevOps, CI/CD, Docker. "
         "Data: SQL Server, Cosmos DB, MongoDB, Redis, Service Bus, RabbitMQ. Architecture: microservices, REST, SOAP, WCF, Hangfire.")
c.eyebrow(64, 80, "02 — Toolkit")
cols = [("Languages", [".NET / C#", "Go", "Swift", "Python"]),
        ("Cloud & DevOps", ["Microsoft Azure", "Azure DevOps", "CI/CD", "Docker"]),
        ("Data & messaging", ["SQL Server · Cosmos DB", "MongoDB · Redis", "Azure Service Bus", "RabbitMQ"]),
        ("Architecture", ["Microservices", "Design patterns", "REST · SOAP · WCF", "Hangfire"])]
# uneven columns: the data column carries the longest values
weights = [0.8, 1.0, 1.25, 0.95]
edges = [64 + (1136 - 64) * sum(weights[:i]) / sum(weights) for i in range(4)]
for i, (lab, vals) in enumerate(cols):
    x = edges[i] + (28 if i else 0)
    if i:
        c.vline(edges[i], 114, 305)
    c.tag(x, 130, lab)
    for j, v in enumerate(vals):
        c.text(x, 178 + j * 38, v, size=23, fill=T["fg"] if j == 0 else T["muted"], w=500 if j == 0 else 400)
c.save("toolkit.svg", glow=(1.0, 1.0))

# ---------- background: white ----------
T = THEMES["white"]
c = Card(1200, 400, "white", "Background — Computer Engineering at Kocaeli University (2021–2025). NLP thesis with LLM APIs, "
         "academic RAG workflows, university .NET Core web apps. AIESEC and Kocaeli University Software Club.")
c.eyebrow(64, 80, "03 — Background")
c.title(64, 140, "Kocaeli University", size=34)
c.text(64, 176, [("BSc Computer Engineering", {"fill": T["a1"], "w": 600}), ("  ·  2021 – 2025", {})], size=22, fill=T["muted"])
rows = [("Thesis", "NLP product on LLM APIs: built datasets, trained a model and shipped it in the app."),
        ("Research", "Retrieval-augmented generation (RAG) workflows over verified academic data."),
        ("Faculty apps", ".NET Core full-stack web apps for faculty processes, analysis to release.")]
y = 236
for lab, body in rows:
    c.tag(64, y, lab)
    y = c.para(222, y, body, 600, size=24, lh=35) + 50
k = c.inset(862, 100, 298, y - 136, "paper", rx=16)
c.tag(892, 142, "Community")
for i, (org, lines_) in enumerate([("AIESEC", ["Business development", "Global Talent PM · 2022"]),
                                  ("Software Club", ["Algorithms team", "Kocaeli University · 2022"])]):
    by = 188 + i * 120
    c.text(892, by, org, size=23, w=600)
    for j, ln in enumerate(lines_):
        c.text(892, by + 32 + j * 30, ln, size=20, fill=T["muted"])
c.h = y + 4
c.save("background.svg", glow=(1.0, 0.0))

# ---------- selected work: paper, stats in the same black terminal as the header ----------
T = THEMES["paper"]
c = Card(1200, 330, "paper", "Selected work: FausCrew — chores, announcements and real-time multiplayer games for shared homes. Read the case study.")
c.eyebrow(64, 80, "04 — Selected work")
c.raw(f'<clipPath id="ic"><rect x="64" y="106" width="68" height="68" rx="16"/></clipPath>'
      f'<image x="64" y="106" width="68" height="68" href="{ICON}" xlink:href="{ICON}" clip-path="url(#ic)"/>')
c.title(152, 144, "FausCrew", size=36)
FAUS = "#e8702a"  # FausCrew's own orange, used only inside its card
c.text(153, 172, "Shared homes, played together.", size=21, fill=FAUS, w=500)
y = c.para(64, 228, "Chores with peer review, announcements and short arcade games played offline against "
           "bots or live with housemates. A Go backend with a 60 Hz server-authoritative loop and a "
           "SwiftUI app whose core is shared with Android.", 740, size=24, lh=35)
c.text(64, y + 56, CTA(T, "Read the case study"), size=21)
c.h = max(y + 100, 320)
k = dict(c.inset(862, 40, 298, c.h - 80, "black", rx=18), a1=FAUS)
c.tree(890, 0, "fauscrew --stats", ["60 Hz game loop", "33 written ADRs", "590+ Go tests (-race)",
                                     "~75k lines of Swift", "Swift core on Android"], k, box=(40, c.h - 80))
c.save("featured.svg", glow=(0.6, 0.0))

# ---------- small projects: white ----------
T = THEMES["white"]
projects = [
    ("timora", "Timora", "C# · ASP.NET Core · PostgreSQL",
     "Focus and process tracker with time-zone-aware reminders, Identity, background services and SMTP. Docker on Fly.io."),
    ("productapp", "ProductApp", ".NET 8 · Onion · CQRS",
     "Reference API applying Onion Architecture with CQRS and MediatR: the layering I use in day-to-day service work."),
]
# both cards share the taller height so the row stays even
desc_lines = max(len(wrap(d, 512, 400, 24)) for *_, d in projects)
ph = 158 + desc_lines * 36 + 78
for key, title, stack_, desc in projects:
    c = Card(600, ph, "white", f"{title} — {stack_}. {desc}")
    c.title(44, 76, title, size=34)
    c.text(44, 112, stack_, size=16, mono=True, fill=T["a2"])
    c.para(44, 166, desc, 512, size=24, lh=36)
    c.text(44, ph - 40, CTA(T, "View repository"), size=21)
    c.save(f"project-{key}.svg", glow=(1.0, 0.0))

# ---------- footer: deep black ----------
T = THEMES["black"]
c = Card(1200, 150, "black", "Let's build something reliable — emrecanmece.iworf.com")
c.text(64, 87, [("Let's build something ", {}), ("reliable.", {"fill": T["a1"]})], size=36, w=700, ls=-0.8)
c.text(1136, 82, CTA(T, "emrecanmece.iworf.com"), size=21, mono=True, anchor="end")
c.save("footer.svg", glow=(0.0, 1.0))

print("ok")
