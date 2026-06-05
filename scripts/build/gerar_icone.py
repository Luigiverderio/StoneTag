"""
StoneTag – Gerador de Ícone
Filosofia: Lithic Memory — seção transversal de testemunho de sondagem
Rode com: python scripts/build/gerar_icone.py
Requer: pip install pillow
"""
import math, os, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE   = 1024
CX, CY = SIZE // 2, SIZE // 2
OUT    = Path(__file__).resolve().parents[2] / "assets" / "logo" / "stonetag_icon.png"

# ─── helpers ──────────────────────────────────────────────────────────────────

def layer():
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))

def circle_mask(r=None):
    if r is None:
        r = SIZE // 2 - 2
    m = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(m).ellipse([CX - r, CY - r, CX + r, CY + r], fill=255)
    return m

def merge(base, top):
    return Image.alpha_composite(base, top)

def arc_pts(cx, cy, r, a_start, a_end, steps=120):
    pts = []
    for i in range(steps + 1):
        a = math.radians(a_start + (a_end - a_start) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def bezier_cubic(p0, p1, p2, p3, steps=80):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3*p0[0] + 3*u**2*t*p1[0] + 3*u*t**2*p2[0] + t**3*p3[0]
        y = u**3*p0[1] + 3*u**2*t*p1[1] + 3*u*t**2*p2[1] + t**3*p3[1]
        pts.append((x, y))
    return pts

def find_font(sizes):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/trebucbd.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None

# ─── canvas ───────────────────────────────────────────────────────────────────
img  = layer()
mask = circle_mask()

# ── 1. BACKGROUND ──────────────────────────────────────────────────────────────
bg = layer()
d  = ImageDraw.Draw(bg)
r  = SIZE // 2 - 2
# Deep radial: brighter center, very dark edge
for i in range(r, 0, -2):
    t   = i / r
    val = int(18 + 14 * (1 - t)**1.4)
    warm = int(3 + 4 * (1 - t)**2)
    d.ellipse([CX-i, CY-i, CX+i, CY+i], fill=(val+warm, val, val-2, 255))
bg.putalpha(mask)
img = merge(img, bg)

# ── 2. GRAIN ───────────────────────────────────────────────────────────────────
import random; rng = random.Random(42)
grain = layer()
gd    = ImageDraw.Draw(grain)
for _ in range(22000):
    x = rng.randint(0, SIZE-1); y = rng.randint(0, SIZE-1)
    gd.point((x, y), fill=(255, 255, 255, rng.randint(2, 11)))
grain.putalpha(mask)
img = merge(img, grain)

# ── 3. SEDIMENTARY STRATA ──────────────────────────────────────────────────────
strata_def = [
    (0.195, 0.022, (190,150, 75, 30),  5),
    (0.310, 0.016, (130,155,175, 22),  4),
    (0.415, 0.028, (205,175, 90, 36),  7),
    (0.535, 0.014, ( 85,110,130, 24),  3),
    (0.650, 0.020, (165,130, 65, 20),  5),
    (0.755, 0.013, ( 75, 98,118, 16),  3),
]
stl = layer()
sd  = ImageDraw.Draw(stl)
for (yf, hf, col, blur) in strata_def:
    yc = int(yf * SIZE); h = max(6, int(hf * SIZE))
    for dy in range(-h//2, h//2+1):
        alpha = int(col[3] * max(0, 1 - abs(dy) / (h/2+1)) * 0.9)
        sd.line([(90, yc+dy), (SIZE-90, yc+dy)], fill=(col[0],col[1],col[2],alpha), width=1)
stl = stl.filter(ImageFilter.GaussianBlur(radius=2.5))
stl.putalpha(mask)
img = merge(img, stl)

# ── 4. TICK MARKS ──────────────────────────────────────────────────────────────
tl = layer(); td = ImageDraw.Draw(tl)
ring_r    = int(SIZE * 0.360)
tick_out  = ring_r + int(SIZE * 0.028)
for i in range(72):
    deg = i * 5
    angle = math.radians(deg - 90)
    major = (i % 9 == 0); mid = (i % 3 == 0)
    t_in  = ring_r - (int(SIZE*0.044) if major else (int(SIZE*0.024) if mid else int(SIZE*0.013)))
    alpha = 210 if major else (120 if mid else 48)
    wt    = 3   if major else (2   if mid else 1)
    x1 = CX + int(tick_out * math.cos(angle))
    y1 = CY + int(tick_out * math.sin(angle))
    x2 = CX + int(t_in     * math.cos(angle))
    y2 = CY + int(t_in     * math.sin(angle))
    td.line([(x1,y1),(x2,y2)], fill=(212,184,106,alpha), width=wt)
tl.putalpha(mask); img = merge(img, tl)

# ── 5. MAIN RING ───────────────────────────────────────────────────────────────
rl = layer(); rd = ImageDraw.Draw(rl)
rw = int(SIZE * 0.024)
# Draw ring with subtle gradient by layering arcs
pts_ring = arc_pts(CX, CY, ring_r, 0, 360, 360)
for i in range(len(pts_ring)-1):
    a  = math.radians(i)
    t  = (math.sin(a*2 + 0.4) + 1) / 2
    r0 = int(195 + 30*t); g0 = int(170 + 18*t); b0 = int(90 + 15*t)
    rd.line([pts_ring[i], pts_ring[i+1]], fill=(r0,g0,b0,220), width=rw)
# Second thinner ring
pts_mid = arc_pts(CX, CY, int(SIZE*0.285), 0, 360, 360)
for i in range(len(pts_mid)-1):
    rd.line([pts_mid[i], pts_mid[i+1]], fill=(185,155,82,90), width=4)
rl.putalpha(mask); img = merge(img, rl)

# ── 6. INNER CORE ──────────────────────────────────────────────────────────────
core_r = int(SIZE * 0.198)
cl = layer(); cd = ImageDraw.Draw(cl)
for i in range(core_r, 0, -2):
    t   = i / core_r
    val = int(30 + 24*t); w = int(8 + 5*t)
    cd.ellipse([CX-i, CY-i, CX+i, CY+i], fill=(val+w, val, val-3, 255))
# Rim
cd.ellipse([CX-core_r, CY-core_r, CX+core_r, CY+core_r],
           outline=(120,100,55,120), width=3)
cl.putalpha(mask); img = merge(img, cl)

# ── 7. FRACTURE VEINS ─────────────────────────────────────────────────────────
fvl = layer(); fvd = ImageDraw.Draw(fvl)
veins = [
    # angle_deg, col, width, opacity
    ( 38, (228,212,160), 2, 190),
    ( 38, (240,228,180), 1,  70),
    (142, (180,205,225), 2, 155),
    (142, (200,220,240), 1,  55),
    ( 85, (200,188,140), 1, 100),
]
vlen = int(SIZE * 0.155)
for (ang, col, w, alpha) in veins:
    rad = math.radians(ang)
    x1 = CX - int(vlen * math.cos(rad)); y1 = CY - int(vlen * math.sin(rad))
    x2 = CX + int(vlen * math.cos(rad)); y2 = CY + int(vlen * math.sin(rad))
    fvd.line([(x1,y1),(x2,y2)], fill=(col[0],col[1],col[2],alpha), width=w)
fvl = fvl.filter(ImageFilter.GaussianBlur(radius=0.6))
fvl.putalpha(mask); img = merge(img, fvl)

# ── 8. "S" MONOGRAM — dual Bézier ────────────────────────────────────────────
sl = layer()
sd = ImageDraw.Draw(sl)

# The S: two cubic Bézier halves meeting at vertical center
# Top half  — curves clockwise from top-right to mid-left
# Anchors carefully chosen for a clean typographic S proportion
top_half = bezier_cubic(
    (CX + 74, CY - 82),   # start: right side, near top
    (CX + 74, CY - 145),  # ctrl1: pull upward-right (top curve)
    (CX - 72, CY - 145),  # ctrl2: top-left extreme
    (CX - 72, CY - 2),    # end:   mid-left
)
# Bottom half — mirror
bot_half = bezier_cubic(
    (CX + 72, CY + 2),    # start: mid-right
    (CX + 72, CY + 145),  # ctrl1: bot-right extreme
    (CX - 74, CY + 145),  # ctrl2: pull down-left
    (CX - 74, CY + 82),   # end:   bottom-left
)

stroke_w = 50
for pts, col, alpha in [
    (top_half, (212,178, 92), 240),
    (bot_half, (212,178, 92), 240),
]:
    if len(pts) > 1:
        sd.line(pts, fill=(*col, alpha), width=stroke_w, joint="curve")

# Highlight pass (thinner, bright)
for pts in [top_half, bot_half]:
    if len(pts) > 1:
        sd.line(pts, fill=(255,245,200,40), width=14, joint="curve")

sl = sl.filter(ImageFilter.GaussianBlur(radius=1.2))
sl.putalpha(mask); img = merge(img, sl)

# ── 9. ARCED TEXT ─────────────────────────────────────────────────────────────
font_path = find_font([58])
def draw_arced_text(text, base_img, cx, cy, arc_r, a_start, a_end,
                    font_path, font_sz, col, kern=0, rotate_chars=True):
    n = len(text)
    angles = [math.radians(a_start + i*(a_end-a_start)/(n-1)) for i in range(n)]
    try:
        font = ImageFont.truetype(font_path, font_sz)
    except:
        font = ImageFont.load_default()
    for ch, angle in zip(text, angles):
        tx = cx + int(arc_r * math.cos(angle))
        ty = cy + int(arc_r * math.sin(angle))
        tmp = Image.new("RGBA", (font_sz*2, font_sz*2), (0,0,0,0))
        ImageDraw.Draw(tmp).text((font_sz//2, font_sz//4), ch, font=font, fill=col)
        deg = math.degrees(angle) + 90
        rot = tmp.rotate(-deg, expand=True, resample=Image.BICUBIC)
        px, py = tx - rot.width//2, ty - rot.height//2
        if 0 <= px < SIZE and 0 <= py < SIZE:
            base_img.paste(rot, (px, py), rot)

if font_path:
    # "STONETAG" arced across top
    draw_arced_text("STONETAG", img, CX, CY,
                    arc_r=ring_r + int(SIZE*0.068),
                    a_start=-135, a_end=-45,
                    font_path=font_path, font_sz=56,
                    col=(210,182,100,220))
    # Thin label bottom
    try:
        font_thin = ImageFont.truetype(
            "C:/Windows/Fonts/arial.ttf" if Path("C:/Windows/Fonts/arial.ttf").exists() else font_path, 22)
    except:
        font_thin = ImageFont.load_default()
    draw_arced_text("GEO · SYSTEM", img, CX, CY,
                    arc_r=ring_r + int(SIZE*0.060),
                    a_start=40, a_end=140,
                    font_path=font_path if Path(font_path).exists() else None,
                    font_sz=26,
                    col=(155,130,68,150))

# ── 10. DEPTH NOTCHES ─────────────────────────────────────────────────────────
nl = layer(); nd = ImageDraw.Draw(nl)
left_x  = CX - ring_r - int(SIZE*0.082)
right_x = CX + ring_r + int(SIZE*0.082)
notch_depths = [0.30, 0.38, 0.47, 0.55, 0.63, 0.70]
for d_frac in notch_depths:
    y = int(d_frac * SIZE)
    nd.line([(left_x, y), (left_x + int(SIZE*0.038), y)],  fill=(195,165,90,80), width=1)
    nd.line([(right_x, y),(right_x - int(SIZE*0.038), y)], fill=(195,165,90,80), width=1)
nl.putalpha(mask); img = merge(img, nl)

# ── 11. CARDINAL DOTS ─────────────────────────────────────────────────────────
dot_r_pos = ring_r + int(SIZE * 0.018)
dots_l = layer(); dots_d = ImageDraw.Draw(dots_l)
for angle_deg in [0, 90, 180, 270]:
    a = math.radians(angle_deg - 90)
    dx = CX + int(dot_r_pos * math.cos(a))
    dy = CY + int(dot_r_pos * math.sin(a))
    dots_d.ellipse([dx-5, dy-5, dx+5, dy+5], fill=(210,182,100,200))
dots_l.putalpha(mask); img = merge(img, dots_l)

# ── 12. VIGNETTE ──────────────────────────────────────────────────────────────
vl = layer(); vd = ImageDraw.Draw(vl)
vr = SIZE // 2 - 2
for i in range(60):
    t = i / 60
    ri = vr - i * 5
    if ri <= 0: break
    alpha = int(90 * t**2.2)
    vd.ellipse([CX-ri, CY-ri, CX+ri, CY+ri], outline=(0,0,0,alpha), width=6)
vl.putalpha(mask); img = merge(img, vl)

# ── 13. OUTER BORDER ──────────────────────────────────────────────────────────
bl = layer(); bd = ImageDraw.Draw(bl)
pts_outer = arc_pts(CX, CY, vr - 2, 0, 360, 360)
for i in range(len(pts_outer)-1):
    bd.line([pts_outer[i], pts_outer[i+1]], fill=(100,82,42,130), width=2)
bl.putalpha(mask); img = merge(img, bl)

# ── FINAL CLIP & SAVE ──────────────────────────────────────────────────────────
img.putalpha(mask)
img.save(str(OUT), "PNG", optimize=True)
print(f"✓ Ícone salvo: {OUT}  ({SIZE}×{SIZE} px)")
