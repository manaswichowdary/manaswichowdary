"""Builds the profile dashboard SVG from live GitHub numbers.

Usage: python scripts/build_dashboard.py stats.json /path/to/@fontsource out.svg
"""
import base64, json, os, random, sys

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("FONTS_DIR") or (sys.argv[2] if len(sys.argv) > 2 else "")
os.environ["FONTS_DIR"] = FONTS
sys.path.insert(0, HERE)
from measure import tw  # noqa: E402

FONT_FILES = {
    "SG": "tinos/files/tinos-latin-700-normal.woff2",
    "SGM": "tinos/files/tinos-latin-400-normal.woff2",
    "Mono": "tinos/files/tinos-latin-400-normal.woff2",
}


def font_css(*names):
    def b64(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return "".join(
        f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{b64(os.path.join(FONTS, FONT_FILES[n]))}) format('woff2')}}"
        for n in names)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w, h, body, css, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{esc(title)}"><title>{esc(title)}</title><style>{css}</style>{body}</svg>')



BG, PANEL, PANEL2, LINE = "#0b0d17", "#11142a", "#171b36", "#2a2f55"
TEXT, MUTED = "#ffffff", "#ffffff"
PURPLE, VIOLET, PINK, CYAN, GREEN, AMBER = "#a78bfa", "#7c3aed", "#f472b6", "#22d3ee", "#34d399", "#fbbf24"
BASE_CSS = """
.tw{animation:tw 2.8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}
.bob{animation:bob 3.4s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.glow{filter:drop-shadow(0 0 6px rgba(167,139,250,.55))}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}
"""

def panel(x, y, w, h, r=22, fill=PANEL, stroke=LINE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'



CUT = Image.open(os.path.join(HERE, "data", "cut.png")).convert("RGBA")

def portrait_crop():
    # head and shoulders
    return CUT.crop((235, 432, 485, 690))


def halftone(x0, y0, w, h, step=5.2):
    im = portrait_crop()
    im = im.resize((int(w), int(w * im.height / im.width)), Image.LANCZOS)
    alpha = im.split()[3]
    g = ImageOps.grayscale(im.convert("RGB"))
    gray = Image.blend(g, ImageOps.equalize(g, mask=alpha.point(lambda v: 255 if v > 128 else 0)), 0.6)
    gw, gh = im.size
    out = []
    rows = int(min(h, gh) / step)
    cols = int(gw / step)
    for r in range(rows):
        band = r % 10
        row = []
        for c in range(cols):
            px, py = int(c * step + step / 2), int(r * step + step / 2)
            a = alpha.getpixel((px, py)) / 255
            if a < 0.5:
                continue
            t = py / gh
            L = (gray.getpixel((px, py)) / 255) ** 1.7 * (1 - 0.35 * max(0.0, t - 0.62) / 0.38)
            L = 0.12 + 0.88 * L
            rad = step * 0.5 * (0.26 + 0.74 * (L ** 1.1))
            # purple at top, pink in the middle, lavender highlights
            if L > 0.8:
                col = "#e9d5ff"
            elif t < 0.6:
                col = PURPLE if L > 0.4 else VIOLET
            else:
                col = PINK if L > 0.5 else "#a855f7"
            row.append(f'<circle cx="{x0 + px:.1f}" cy="{y0 + py:.1f}" r="{rad:.2f}" fill="{col}"/>')
        if row:
            out.append(f'<g class="sh" style="animation-delay:{band * 0.18:.2f}s">{"".join(row)}</g>')
    return "".join(out), gh

T_TITLE, T_SUB, T_BODY, T_SMALL = 36, 26, 24, 22

LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178c6", "Java": "#b07219", "JavaScript": "#f1e05a",
    "PHP": "#4F5D95", "CSS": "#663399", "HTML": "#e34c26", "PLpgSQL": "#336790", "Go": "#00ADD8",
    "Rust": "#dea584", "C": "#555555", "C++": "#f34b7d", "C#": "#178600", "Swift": "#F05138",
    "Kotlin": "#A97BFF", "Ruby": "#701516", "Dart": "#00B4AB", "Vue": "#41b883", "SCSS": "#c6538c",
    "Svelte": "#ff3e00", "Scala": "#c22d40", "R": "#198CE7", "SQL": "#e38c00", "Lua": "#000080",
}
FALLBACK_COLORS = ["#a78bfa", "#22d3ee", "#f472b6", "#34d399", "#fbbf24", "#60a5fa"]


def lang_color(name):
    if name in LANG_COLORS:
        return LANG_COLORS[name]
    return FALLBACK_COLORS[sum(map(ord, name)) % len(FALLBACK_COLORS)]


STATS = {}


def dashboard():
    from measure import tw
    W, H = 1200, 720
    PH = H - 48
    p = [f'<defs><clipPath id="pc"><rect x="24" y="24" width="440" height="{PH}" rx="18"/></clipPath>'
         f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="{PANEL}" stop-opacity="0"/>'
         f'<stop offset=".72" stop-color="{PANEL}" stop-opacity=".97"/></linearGradient>'
         f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>'
         f'<stop offset=".5" stop-color="{CYAN}" stop-opacity=".35"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient></defs>',
         panel(1, 1, W - 2, H - 2, 26, BG)]
    # --- portrait panel
    pp = [f'<rect x="24" y="24" width="440" height="{PH}" fill="{PANEL}"/>']
    rng = random.Random(2)
    noise = []
    for r in range(0, PH, 9):
        for c in range(0, 440, 9):
            if rng.random() < 0.12:
                noise.append(f'<rect x="{24 + c}" y="{24 + r}" width="{3 + rng.random() * 9:.0f}" height="1.6" fill="{VIOLET}" opacity="{0.15 + rng.random() * .35:.2f}"/>')
    pp.append(f'<g class="flick">{"".join(noise)}</g>')
    dots, gh = halftone(34, 34, 420, 520)
    pp.append(f'<g class="glow">{dots}</g>')
    pp.append(f'<rect class="scanbar" x="24" y="0" width="440" height="90" fill="url(#scan)"/>')
    pp.append(f'<rect x="24" y="24" width="440" height="{PH}" fill="url(#fade)"/>')
    pp.append(f'<text x="48" y="522" font-family="SG" font-size="{T_TITLE}" fill="{TEXT}">Manaswi Makkena</text>'
              f'<text x="48" y="558" font-family="Mono" font-size="{T_SMALL}" fill="{MUTED}">@manaswichowdary</text>'
              f'<text x="48" y="596" font-family="SGM" font-size="{T_BODY}" fill="#ffffff">Building full stack apps, AI agents</text>'
              f'<text x="48" y="628" font-family="SGM" font-size="{T_BODY}" fill="#ffffff">and developer tools.</text>')
    x = 48
    for label, col in [("Full stack", PURPLE), ("AI agents", CYAN), ("Python", GREEN)]:
        w = tw(label, T_SMALL) + 32
        pp.append(f'<rect x="{x:.1f}" y="644" width="{w:.1f}" height="38" rx="10" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".7"/>'
                  f'<text x="{x + w / 2:.1f}" y="670" font-family="SGM" font-size="{T_SMALL}" text-anchor="middle" fill="#ffffff">{label}</text>')
        x += w + 10
    p.append(f'<g clip-path="url(#pc)">{"".join(pp)}</g>')
    p.append(f'<rect x="24" y="24" width="440" height="{PH}" rx="18" fill="none" stroke="{LINE}" stroke-width="1.5"/>')

    # --- stat tiles
    tiles = [(str(STATS["repo_count"]), "Public repos", PURPLE, "repo"), ("3", "Internships", CYAN, "brief"),
             ("2nd Place", "DevHacks 2026", AMBER, "star"), ("Dec '26", "Graduation, ASU", GREEN, "cap")]
    for i, (num, label, col, icon) in enumerate(tiles):
        tx, ty = 488 + (i % 2) * 350, 24 + (i // 2) * 124
        p.append(panel(tx, ty, 338, 112, 16, PANEL2))
        p.append(f'<rect x="{tx + 18}" y="{ty + 28}" width="56" height="56" rx="15" fill="{col}" fill-opacity=".16"/>')
        p.append(icon_svg(icon, tx + 46, ty + 56, col))
        p.append(f'<text x="{tx + 92}" y="{ty + 54}" font-family="SG" font-size="{T_TITLE}" fill="{TEXT}" class="count">{num}</text>'
                 f'<text x="{tx + 92}" y="{ty + 88}" font-family="SGM" font-size="{T_BODY}" fill="{MUTED}">{label}</text>')
    # --- experience timeline
    gx, gy = 488, 272
    p.append(panel(gx, gy, 688, 236, 16, PANEL2))
    p.append(f'<text x="{gx + 22}" y="{gy + 40}" font-family="SG" font-size="{T_SUB}" fill="{TEXT}">Experience</text>')
    jobs = [("Mach-AI", "Intern, AI features for DealPilot", CYAN, True),
            ("Endless Moments", "Software Engineer Intern", PURPLE, False),
            ("Neuramod", "Software Developer Intern", PINK, False),
            ("ASU", "Undergraduate TA, CSE 360", GREEN, False)]
    lx = gx + 34
    y0, step = gy + 76, 44
    p.append(f'<line x1="{lx}" y1="{y0}" x2="{lx}" y2="{y0 + 3 * step}" stroke="{LINE}" stroke-width="2"/>')
    p.append(f'<line class="tl" x1="{lx}" y1="{y0}" x2="{lx}" y2="{y0 + 3 * step}" stroke="{PURPLE}" stroke-width="2" pathLength="100"/>')
    rx_ = lx + 22 + max(tw(j[0], T_BODY, True) for j in jobs) + 32
    for k, (org, role, col, now) in enumerate(jobs):
        y = y0 + k * step
        p.append(f'<g class="job" style="animation-delay:{k * .25:.2f}s">'
                 f'<circle cx="{lx}" cy="{y}" r="8" fill="{BG}" stroke="{col}" stroke-width="2.6"/>'
                 f'<circle cx="{lx}" cy="{y}" r="3.4" fill="{col}"/>'
                 f'<text x="{lx + 22}" y="{y + 8}" font-family="SG" font-size="{T_BODY}" fill="{TEXT}">{esc(org)}</text>'
                 f'<text x="{rx_:.0f}" y="{y + 8}" font-family="SGM" font-size="{T_BODY}" fill="#ffffff">{esc(role)}</text></g>')
        if now:
            p.append(f'<circle class="ping" cx="{lx}" cy="{y}" r="8" fill="none" stroke="{col}" stroke-width="2"/>')
    # --- top languages (real bytes across my repos)
    ly = 520
    p.append(panel(gx, ly, 688, 176, 16, PANEL2))
    p.append(f'<text x="{gx + 22}" y="{ly + 40}" font-family="SG" font-size="{T_SUB}" fill="{TEXT}">Languages across my repos</text>')
    LANGS = STATS["languages"]
    tot = sum(LANGS.values())
    bx, bw = gx + 22, 644
    x = bx
    p.append(f'<clipPath id="barc"><rect x="{bx}" y="{ly + 58}" width="{bw}" height="16" rx="8"/></clipPath><g clip-path="url(#barc)"><g class="grow">')
    for name, v in LANGS.items():
        w = bw * v / tot
        p.append(f'<rect x="{x:.1f}" y="{ly + 58}" width="{w + .5:.1f}" height="16" fill="{lang_color(name)}"/>')
        x += w
    p.append("</g></g>")
    items = [(n, f"{n} {v * 100 / tot:.0f}%") for n, v in LANGS.items()]
    def lw(i):
        return tw(items[i][1], T_SMALL) if i < len(items) else 0
    cols = [max(lw(c), lw(c + 4)) + 21 for c in range(4)]
    gap = (bw - sum(cols)) / 3
    for i, (name, label) in enumerate(items):
        c, yy = i % 4, ly + (114 if i < 4 else 152)
        x = bx + sum(cols[:c]) + gap * c
        p.append(f'<circle cx="{x + 7:.1f}" cy="{yy - 7}" r="7" fill="{lang_color(name)}"/>'
                 f'<text x="{x + 21:.1f}" y="{yy}" font-family="SGM" font-size="{T_SMALL}" fill="#ffffff">{label}</text>')
    css = font_css("SG", "SGM", "Mono") + BASE_CSS + """
.sh{animation:sh 3.2s ease-in-out infinite}@keyframes sh{0%,100%{opacity:.78}50%{opacity:1}}
.scanbar{animation:scan 4.5s linear infinite}@keyframes scan{from{transform:translateY(-90px)}to{transform:translateY(740px)}}
.flick{animation:flick 6s steps(1) infinite}@keyframes flick{0%,100%{opacity:1}48%{opacity:.6}50%{opacity:1}52%{opacity:.7}}
.tl{stroke-dasharray:100;animation:tl 2.4s ease-out both}@keyframes tl{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}
.job{animation:job .8s ease-out both}@keyframes job{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}
.ping{animation:ping 2s ease-out infinite;transform-box:fill-box;transform-origin:center}@keyframes ping{from{transform:scale(1);opacity:1}to{transform:scale(2.4);opacity:0}}
.grow{animation:grow 2.2s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:left center}@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
"""
    return svg(W, H, "".join(p), css, f"Manaswi Makkena: {STATS['repo_count']} public repos, 3 internships, 2nd place at DevHacks 2026, graduating December 2026")


def icon_svg(kind, cx, cy, col):
    s = f'fill="none" stroke="{col}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "repo":
        return f'<g transform="translate({cx - 12},{cy - 12})" {s}><path d="M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z"/><path d="M5 18a2 2 0 0 1 2-2h12"/></g>'
    if kind == "brief":
        return f'<g transform="translate({cx - 12},{cy - 12})" {s}><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/></g>'
    if kind == "star":
        return f'<g transform="translate({cx - 12},{cy - 12})"><path d="M12 2l3 6.6 7 .8-5.3 4.8 1.5 7L12 17.6 5.8 21.2l1.5-7L2 9.4l7-.8z" fill="{col}"/></g>'
    return f'<g transform="translate({cx - 12},{cy - 12})" {s}><path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/></g>'



if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        STATS.update(json.load(f))
    with open(sys.argv[3], "w") as f:
        f.write(dashboard())
    print("wrote", sys.argv[3], STATS["repo_count"], "repos,", len(STATS["languages"]), "languages")
