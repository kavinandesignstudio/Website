"""Email signatures + email profile pictures for the Kavinan Design Studio team.

Run from the website folder:   python tools/make_signatures.py
Needs:                          pip install pillow numpy

Makes
  assets/email/                       hosted on the website (images every signature points at)
      avatar-<slug>.png               round photo used inside the signature
      logo.png, banner.gif/.png       studio logo + the "dynamic" campaign banner
      index.html                      team page: preview + one-click "Copy signature"
  D:/KDS/Email Signatures/
      Profile Pictures/<Name>.png     1080x1080 profile picture for Gmail / Zoho / Outlook / WhatsApp
      Signatures/<Name>.html          the signature on its own (for Zoho "Insert HTML" / Outlook)
      index.html                      same team page, offline copy

The banner is "dynamic": every signature loads banner.gif from the website, so replacing that one
file (re-run this script with a new BANNER list) updates the banner in every email the team has
ever sent that is opened afterwards (mail apps may cache images for a while).

To change a person's email or mobile, edit PEOPLE below (or content/team.json) and re-run.
"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

WEB = Path(__file__).resolve().parents[1]          # D:/KDS/website/Website
KDS = WEB.parents[1]                               # D:/KDS
OUT_HOSTED = WEB / "assets" / "email"
OUT_LOCAL = KDS / "Email Signatures"
SITE = json.loads((WEB / "content" / "site.json").read_text(encoding="utf-8"))
TEAM = json.loads((WEB / "content" / "team.json").read_text(encoding="utf-8"))

URL = SITE["url"].rstrip("/")
HOSTED = f"{URL}/assets/email"
UTM = "utm_source=email&utm_medium=signature&utm_campaign=team_signature"

# ---------------------------------------------------------------- brand
FOREST = (15, 74, 57)        # #0f4a39  band green
FOREST_DEEP = (12, 34, 27)   # #0c221b
ORANGE = (242, 97, 34)       # #F26122  logo orange
ORANGE_STRONG = "#C44A14"
INK = "#12241e"
MUTED = "#5c6863"
FONT = "C:/Windows/Fonts/GOTHIC.TTF"
FONT_B = "C:/Windows/Fonts/GOTHICB.TTF"
FONT_UI = "C:/Windows/Fonts/segoeui.ttf"
FONT_UI_B = "C:/Windows/Fonts/segoeuib.ttf"

# ---------------------------------------------------------------- people
# photo: file in D:/KDS/Team.  face: (centre-x, centre-y, face-width) as fractions of the photo,
# used to crop every portrait to the same head size.  email / mobile: leave "" to use the studio's.
PEOPLE = {
    "Ar. SRK":                    dict(slug="srk",      photo="Ar. SRK (Sivaramakrishnan S K).jpg", face=(.535, .335, .345), email="ar.srk@kavinandesignstudio.com", mobile="+91 900 343 4422"),
    "Ar. Ridhima Vinay":          dict(slug="ridhima",  photo="Ar. Ridhima Vinay.png",              face=(.47, .245, .145)),
    "Ar. Bharath Munusamy":       dict(slug="bharath",  photo="Ar. Bharath Munusamy.jpg",           face=(.50, .235, .165)),
    "Ar. Mohanapriya":            dict(slug="mohana",   photo="Ar. Mohanapriya.png",                face=(.50, .235, .38)),
    "Ar. Nivetha N":              dict(slug="nivetha",  photo="Ar. Nivetha N.png",                  face=(.555, .265, .37)),
    "Er. Venkata Krishna Prasad": dict(slug="venkata",  photo="Er. Venkata Krishna Prasad.png",     face=(.515, .30, .36)),
    "Miss. Shivaranjani Kannan":  dict(slug="shiva",    photo="Miss. Shivaranjani Kannan.jpeg",     face=(.60, .175, .245)),
    "Er. Kannan Sethuraman":      dict(slug="kannan",   photo="Er. Kannan Sethuraman.jpeg",         face=(.51, .265, .31)),
    "Mrs. Kavitha Kannan":        dict(slug="kavitha",  photo="Mrs. Kavitha Kannan.JPG",            face=(.49, .335, .27)),
}
STUDIO_EMAIL = SITE["emails"][-1]     # kavinandesignstudio@gmail.com — used until a personal address is added
STUDIO_PHONE = SITE["phones"][0]

# Banner slides: (render, sketch, caption).  Swap these to change the banner for the whole team.
BANNER = [
    ("strata-yercaud/str2_5", "Strata · Yercaud"),
    ("prabu-residence-kumbakonam/pr_2", "Mr. Prabu Residence · Kumbakonam"),
]
BANNER_LINK = f"{URL}/projects.html?{UTM}"


def font(path, size):
    return ImageFont.truetype(path, size)


# ================================================================ profile pictures
def portrait_square(person: dict, size: int, head: float = 0.30) -> Image.Image:
    """Square crop centred on the face so that the face is `head` x the frame width."""
    im = ImageOps.exif_transpose(Image.open(KDS / "Team" / person["photo"])).convert("RGB")
    cx, cy, fw = person["face"]
    side = fw * im.width / head
    # put the face a little above centre (portrait convention)
    left = cx * im.width - side / 2
    top = cy * im.height - side * 0.40
    L, T, S = round(left), round(top), round(side)
    pl, pt = max(0, -L), max(0, -T)
    pr, pb = max(0, L + S - im.width), max(0, T + S - im.height)
    if pl or pt or pr or pb:
        # the crop runs off the photo: continue the edge pixels outward, blurred, and feather
        # the seam so no hard line shows
        a = np.pad(np.asarray(im), ((pt, pb), (pl, pr), (0, 0)), mode="edge")
        padded = Image.fromarray(a)
        blur = padded.filter(ImageFilter.GaussianBlur(side / 14))
        m = Image.new("L", padded.size, 0)
        f = int(side * .05)
        ImageDraw.Draw(m).rectangle((pl + (f if pl else 0), pt + (f if pt else 0),
                                     padded.width - pr - 1 - (f if pr else 0), padded.height - pb - 1 - (f if pb else 0)), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(f / 2))
        im = Image.composite(padded, blur, m)
        L, T = L + pl, T + pt
    canvas = im.crop((L, T, L + S, T + S))
    return canvas.resize((size, size), Image.LANCZOS)


def grade(img: Image.Image) -> Image.Image:
    """One consistent look for photos shot in very different places: a soft pool of light on the
    face, the surroundings eased into the studio's forest green, a touch of warmth."""
    w, h = img.size
    a = np.asarray(img).astype(np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w]
    # elliptical falloff centred on head-and-shoulders
    d = np.sqrt(((xx - w * .5) / (w * .52)) ** 2 + ((yy - h * .46) / (h * .62)) ** 2)
    k = np.clip((d - .55) / .55, 0, 1) ** 1.6                    # 0 = untouched, 1 = brand colour
    lum = a @ np.array([.299, .587, .114], dtype=np.float32)
    green = np.array(FOREST, np.float32) / 255
    tinted = green[None, None, :] * (0.55 + 0.9 * lum[..., None])   # keep texture of the background
    out = a * (1 - k[..., None] * .82) + tinted * (k[..., None] * .82)
    out[..., 0] *= 1.02                                             # gentle warmth
    out[..., 2] *= 0.985
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def symbol_badge(d: int) -> Image.Image:
    """White disc with the studio mark, used as a small badge on profile pictures."""
    sym = Image.open(WEB / "assets" / "img" / "brand" / "symbol.png").convert("RGBA")
    ss = 4
    disc = Image.new("RGBA", (d * ss, d * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(disc)
    dr.ellipse((0, 0, d * ss - 1, d * ss - 1), fill=(255, 255, 255, 255))
    disc = disc.resize((d, d), Image.LANCZOS)
    sym.thumbnail((int(d * .56), int(d * .62)), Image.LANCZOS)
    disc.alpha_composite(sym, ((d - sym.width) // 2 + int(d * .02), (d - sym.height) // 2))
    return disc


def ring(size: int, ss: int = 3) -> Image.Image:
    """The brand ring: a fine white hairline with an orange sweep, drawn inside the circle so it
    survives the round crop every mail app applies."""
    S = size * ss
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    m = int(S * .035)
    dr.ellipse((m, m, S - m, S - m), outline=(255, 255, 255, 150), width=max(2, int(S * .004)))
    w = int(S * .016)
    dr.arc((m, m, S - m, S - m), start=105, end=215, fill=ORANGE + (255,), width=w)
    # rounded ends of the orange sweep
    r = (S - 2 * m) / 2
    for ang in (105, 215):
        x = S / 2 + (r - w / 2) * math.cos(math.radians(ang))
        y = S / 2 + (r - w / 2) * math.sin(math.radians(ang))
        dr.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=ORANGE + (255,))
    return lay.resize((size, size), Image.LANCZOS)


def profile_picture(person: dict, size: int = 1080) -> Image.Image:
    img = grade(portrait_square(person, size)).convert("RGBA")
    img.alpha_composite(ring(size))
    b = symbol_badge(int(size * .17))
    # badge sits on the circle at 45° (bottom-right) so a round crop keeps it whole
    r = size * .5 - size * .035
    cx = size / 2 + r * math.cos(math.radians(45)) * .86
    cy = size / 2 + r * math.sin(math.radians(45)) * .86
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((cx - b.width / 2 + 4, cy - b.height / 2 + 8, cx + b.width / 2 + 4, cy + b.height / 2 + 8), fill=(0, 0, 0, 90))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(size * .01)))
    img.alpha_composite(b, (round(cx - b.width / 2), round(cy - b.height / 2)))
    return img.convert("RGB")


def round_avatar(pp: Image.Image, size: int) -> Image.Image:
    ss = 4
    mask = Image.new("L", (size * ss, size * ss), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * ss - 1, size * ss - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    a = pp.resize((size, size), Image.LANCZOS).convert("RGBA")
    a.putalpha(mask)
    return a


# ================================================================ banner
BW, BH = 1200, 300            # displayed at 600 x 150


def fit(img: Image.Image, w: int, h: int) -> Image.Image:
    return ImageOps.fit(img, (w, h), Image.LANCZOS, centering=(.5, .55))


def banner_panel(w: int, h: int) -> Image.Image:
    p = Image.new("RGB", (w, h), FOREST)
    dr = ImageDraw.Draw(p)
    # faint drafting grid
    for x in range(0, w, 24):
        dr.line((x, 0, x, h), fill=(22, 84, 66))
    for y in range(0, h, 24):
        dr.line((0, y, w, y), fill=(22, 84, 66))
    logo = Image.open(KDS / "_Portfolio" / "assets" / "logo_w.png").convert("RGBA")
    logo.thumbnail((int(w * .62), 66), Image.LANCZOS)
    pad = 34
    p.paste(logo, (pad, 26), logo)
    f1 = font(FONT_B, 29)
    f3 = font(FONT_B, 16)
    y = 26 + logo.height + 18
    dr.text((pad, y), "Designed with care,", font=f1, fill="white")
    dr.text((pad, y + 34), "built with clarity.", font=f1, fill="white")
    y += 80
    dr.text((pad, y), "ARCHITECTURE  ·  INTERIORS  ·  LANDSCAPE  ·  PMC  ·  DESIGN + BUILD", font=font(FONT, 11), fill=(190, 214, 205))
    # CTA pill
    label = "See our projects  →"
    tw = dr.textlength(label, font=f3)
    dr.rounded_rectangle((pad, h - 54, pad + tw + 32, h - 22), radius=16, fill=ORANGE)
    dr.text((pad + 16, h - 48), label, font=f3, fill="white")
    return p


def banner_frames():
    """Sketch-to-render story: a divider sweeps across each project, then the next project fades in.
    Frame 1 is a complete, finished banner (Outlook for Windows only shows the first frame)."""
    iw, pw = 720, BW - 720
    panel = banner_panel(pw, BH)
    shots = []
    for key, caption in BANNER:
        r = fit(Image.open(WEB / "assets" / "img" / f"{key}-1280.webp").convert("RGB"), iw, BH)
        s = fit(Image.open(WEB / "assets" / "img" / f"{key}-sketch-1280.webp").convert("RGB"), iw, BH)
        shots.append((r, s, caption))
    cap_font = font(FONT_B, 15)

    def compose(img, caption, divider=None, tag=None):
        f = Image.new("RGB", (BW, BH))
        f.paste(img, (0, 0))
        dr = ImageDraw.Draw(f, "RGBA")
        if divider is not None:
            dr.rectangle((divider - 2, 0, divider + 2, BH), fill=ORANGE + (255,))
            dr.ellipse((divider - 13, BH / 2 - 13, divider + 13, BH / 2 + 13), fill=ORANGE + (255,))
        tw = dr.textlength(caption.upper(), font=cap_font)
        dr.rounded_rectangle((18, BH - 48, 18 + tw + 28, BH - 16), radius=16, fill=(12, 34, 27, 200))
        dr.text((32, BH - 42), caption.upper(), font=cap_font, fill="white")
        if tag:
            t = font(FONT_B, 13)
            tw = dr.textlength(tag, font=t)
            dr.rounded_rectangle((iw - tw - 44, 16, iw - 16, 44), radius=14, fill=(255, 255, 255, 225))
            dr.text((iw - tw - 30, 21), tag, font=t, fill=FOREST)
        f.paste(panel, (iw, 0))
        return f

    frames, durs = [], []
    ease = lambda t: t * t * (3 - 2 * t)
    for i, (r, s, cap) in enumerate(shots):
        frames.append(compose(r, cap, tag="RENDER")); durs.append(2200)
        n = 6
        for k in range(1, n + 1):          # sketch wipes in from the left
            x = int(iw * ease(k / n))
            img = r.copy(); img.paste(s.crop((0, 0, x, BH)), (0, 0))
            frames.append(compose(img, cap, divider=x)); durs.append(90)
        frames.append(compose(s, cap, tag="SKETCH")); durs.append(1400)
        for k in range(1, n + 1):          # render wipes back
            x = int(iw * ease(k / n))
            img = s.copy(); img.paste(r.crop((0, 0, x, BH)), (0, 0))
            frames.append(compose(img, cap, divider=x)); durs.append(90)
        nr, _, ncap = shots[(i + 1) % len(shots)]
        for k in range(1, 4):              # cross-fade to the next project
            img = Image.blend(r, nr, k / 4)
            frames.append(compose(img, cap if k < 3 else ncap)); durs.append(110)
    return frames, durs


def save_gif(frames, durs, path: Path, width: int):
    small = [f.resize((width, round(width * BH / BW)), Image.LANCZOS) for f in frames]
    # one shared palette keeps colours steady between frames and the file small
    pal = small[0].quantize(colors=255, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for f in small]
    q[0].save(path, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)


# ================================================================ signature HTML
def e(s):
    return html.escape(s, quote=True)


def tel(s):
    return "tel:" + s.replace(" ", "")


def signature_html(name: str, m: dict, base: str) -> str:
    """Table layout + inline styles only: what Gmail, Zoho Mail, Outlook and Apple Mail all render."""
    email = m.get("email") or STUDIO_EMAIL
    phone = m.get("mobile") or STUDIO_PHONE
    wa = SITE.get("whatsapp", "")
    offices = " &nbsp;·&nbsp; ".join(e(o["city"]) for o in SITE["offices"])
    ff = "'Century Gothic',CenturyGothic,'Segoe UI',Arial,sans-serif"
    fb = "'Segoe UI',Arial,Helvetica,sans-serif"
    lab = f"font:700 10px/1 {fb};letter-spacing:1.4px;color:{ORANGE_STRONG};padding:0 10px 0 0;vertical-align:middle;white-space:nowrap"
    val = f"font:400 13px/20px {fb};color:{INK};vertical-align:middle"
    a = f"color:{INK};text-decoration:none"
    rows = [
        ("CALL", f'<a href="{tel(phone)}" style="{a}">{e(phone)}</a>'),
        ("EMAIL", f'<a href="mailto:{e(email)}" style="{a}">{e(email)}</a>'),
        ("WEB", f'<a href="{URL}/?{UTM}" style="{a}">www.kavinandesignstudio.com</a>'),
        ("STUDIO", f'<span style="color:{INK}">{offices}</span>'),
    ]
    row_html = "".join(f'<tr><td style="{lab}">{k}</td><td style="{val}">{v}</td></tr>' for k, v in rows)
    socials = [(k, v) for k, v in SITE.get("social", {}).items() if v]
    links = []
    if wa:
        links.append(f'<a href="https://wa.me/{wa}" style="color:{FOREST_HEX};text-decoration:none;font-weight:700">WhatsApp</a>')
    links += [f'<a href="{e(v)}" style="color:{FOREST_HEX};text-decoration:none;font-weight:700">{e(k.title())}</a>' for k, v in socials]
    links.append(f'<a href="{URL}/platform.html?{UTM}" style="color:{FOREST_HEX};text-decoration:none;font-weight:700">AI Project Platform <span style="color:{ORANGE_STRONG}">· soon</span></a>')
    link_line = ' <span style="color:#c9d2ce">&nbsp;|&nbsp;</span> '.join(links)
    full = TEAM_BY_NAME.get(name, {}).get("full_name")
    alt = e(full or name)
    return f"""<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse;max-width:600px;font-family:{fb};color:{INK}">
<tr><td style="padding:0 0 14px 0">
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse">
<tr>
<td width="104" style="width:104px;padding:0 18px 0 0;vertical-align:top"><a href="{URL}/team.html?{UTM}"><img src="{base}/avatar-{m['slug']}.png" width="104" height="104" alt="{alt}" style="display:block;width:104px;height:104px;border:0;border-radius:52px"></a></td>
<td style="border-left:2px solid #F26122;padding:2px 0 2px 18px;vertical-align:top">
<div style="font:700 19px/24px {ff};color:{FOREST_HEX};letter-spacing:.2px">{e(name)}</div>
<div style="font:700 10.5px/16px {fb};color:{ORANGE_STRONG};letter-spacing:1.6px;text-transform:uppercase;padding:2px 0 0">{e(m['role'])}</div>
<div style="font:400 13px/18px {ff};color:{MUTED};padding:1px 0 10px">Kavinan Design Studio</div>
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse">{row_html}</table>
</td>
</tr>
</table>
</td></tr>
<tr><td style="padding:0 0 10px 0"><a href="{BANNER_LINK}"><img src="{base}/banner.gif" width="600" height="150" alt="Kavinan Design Studio — Architecture, Interiors, Landscape, PMC, Design + Build. See our projects." style="display:block;width:100%;max-width:600px;height:auto;border:0;border-radius:6px"></a></td></tr>
<tr><td style="padding:0 0 8px 0">
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse;width:100%"><tr>
<td style="vertical-align:middle;font:400 12px/18px {fb};color:{MUTED}">{link_line}</td>
</tr></table>
</td></tr>
<tr><td style="border-top:1px solid #e1e6e3;padding:8px 0 0;font:400 10px/15px {fb};color:#8a9590">This email and any attachments are confidential and meant only for the intended recipient. Drawings and designs shared are the intellectual property of Kavinan Design Studio. Please consider the environment before printing.</td></tr>
</table>"""


FOREST_HEX = "#0f4a39"
TEAM_BY_NAME = {t["name"]: t for t in TEAM}


def gallery(people: list[tuple[str, dict]], img_base: str, title_note: str) -> str:
    cards = []
    for name, m in people:
        preview = signature_html(name, m, img_base)
        install = signature_html(name, m, HOSTED)
        cards.append(f"""
<section class="card" id="{m['slug']}">
  <header>
    <img class="pp" src="{img_base}/avatar-{m['slug']}.png" alt="">
    <div><h2>{e(name)}</h2><p>{e(m['role'])}</p></div>
    <div class="btns">
      <button data-copy="{m['slug']}">Copy signature</button>
      <button class="ghost" data-code="{m['slug']}">Copy HTML</button>
      <a class="ghost" href="{img_base}/profile-{m['slug']}.png" download="{e(name)} - profile picture.png">Profile picture</a>
    </div>
  </header>
  <div class="sig">{preview}</div>
  <div class="install" id="i-{m['slug']}">{install}</div>
  <textarea hidden id="c-{m['slug']}">{e(install)}</textarea>
</section>""")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>Team Email Signatures · Kavinan Design Studio</title>
<style>
:root{{--bg:#f7f5f0;--ink:#12241e;--muted:#5c6863;--card:#fff;--line:#e1e6e3;--accent:#C44A14;--forest:#0f4a39}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 'Segoe UI',system-ui,Arial,sans-serif}}
.top{{background:var(--forest);color:#fff;padding:40px 16px 34px}}.wrap{{max-width:860px;margin:0 auto;padding:0 16px}}
.top img{{height:46px}}.top h1{{font:700 30px/1.2 'Century Gothic','Segoe UI',sans-serif;margin:18px 0 6px}}.top p{{margin:0;opacity:.85;max-width:620px}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:24px 0 8px}}
.steps div{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;font-size:13.5px}}
.steps b{{display:block;color:var(--accent);font-size:12px;letter-spacing:1.2px;text-transform:uppercase;margin-bottom:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:16px;margin:18px 0;overflow:hidden}}
.card header{{display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding:16px 20px;border-bottom:1px solid var(--line)}}
.pp{{width:48px;height:48px;border-radius:50%}}.card h2{{font:700 17px/1.2 'Century Gothic','Segoe UI',sans-serif;margin:0}}.card header p{{margin:2px 0 0;color:var(--muted);font-size:13px}}
.btns{{margin-left:auto;display:flex;flex-wrap:wrap;gap:8px}}
button,.btns a{{font:600 13px/1 'Segoe UI',sans-serif;border:0;border-radius:999px;padding:10px 16px;cursor:pointer;background:var(--accent);color:#fff;text-decoration:none}}
.ghost{{background:transparent!important;color:var(--forest)!important;box-shadow:inset 0 0 0 1.5px var(--forest)}}
button.ok{{background:var(--forest)}}.sig{{padding:24px 20px;overflow-x:auto}}
.install{{position:absolute;left:-99999px;top:0}}
.note{{color:var(--muted);font-size:13px;margin:26px 0 50px}}
@media (max-width:640px){{.btns{{margin-left:0;width:100%}}}}
</style></head><body>
<div class="top"><div class="wrap">
<img src="{img_base}/logo-white.png" alt="Kavinan Design Studio">
<h1>Team email signatures</h1>
<p>One standard signature for everyone at Kavinan Design Studio, with your own photo, role and contact details. Find your name, press <b>Copy signature</b> and paste it into your mail app.</p>
</div></div>
<div class="wrap">
<div class="steps">
<div><b>Gmail</b>Settings ⚙ → See all settings → General → Signature → Create new → paste (Ctrl+V) → Save changes at the bottom.</div>
<div><b>Zoho Mail</b>Settings → Signature → Add new → paste (Ctrl+V). Or switch to “Insert HTML” and use <i>Copy HTML</i>. Save and set as default.</div>
<div><b>Outlook</b>Settings → Mail → Compose and reply (or File → Options → Mail → Signatures) → New → paste → Save.</div>
<div><b>Phone apps</b>Gmail &amp; Zoho mobile apps only take plain text. Set the signature on the web — it is used when you send from a computer.</div>
</div>
{''.join(cards)}
<p class="note">{title_note}</p>
</div>
<script>
function flash(b,t){{const o=b.textContent;b.textContent=t;b.classList.add('ok');setTimeout(()=>{{b.textContent=o;b.classList.remove('ok')}},1800)}}
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{{
  const el=document.getElementById('i-'+b.dataset.copy);
  try{{await navigator.clipboard.write([new ClipboardItem({{'text/html':new Blob([el.innerHTML],{{type:'text/html'}}),'text/plain':new Blob([el.innerText],{{type:'text/plain'}})}})]);flash(b,'Copied ✓');return}}catch(e){{}}
  const r=document.createRange();r.selectNodeContents(el);const s=getSelection();s.removeAllRanges();s.addRange(r);
  document.execCommand('copy');s.removeAllRanges();flash(b,'Copied ✓')}});
document.querySelectorAll('[data-code]').forEach(b=>b.onclick=async()=>{{
  const t=document.getElementById('c-'+b.dataset.code).value;
  try{{await navigator.clipboard.writeText(t)}}catch(e){{const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}}
  flash(b,'HTML copied ✓')}});
</script></body></html>"""


# ================================================================ main
def main():
    OUT_HOSTED.mkdir(parents=True, exist_ok=True)
    (OUT_LOCAL / "Profile Pictures").mkdir(parents=True, exist_ok=True)
    (OUT_LOCAL / "Signatures").mkdir(parents=True, exist_ok=True)
    (OUT_LOCAL / "assets").mkdir(parents=True, exist_ok=True)

    people = []
    for t in TEAM:
        m = dict(PEOPLE[t["name"]])
        m["role"] = t["role"]
        m.setdefault("email", t.get("email", ""))
        people.append((t["name"], m))

    for name, m in people:
        pp = profile_picture(m)
        pp.save(OUT_LOCAL / "Profile Pictures" / f"{name} - Profile Picture.png", optimize=True)
        pp.resize((512, 512), Image.LANCZOS).save(OUT_HOSTED / f"profile-{m['slug']}.png", optimize=True)
        round_avatar(pp, 208).save(OUT_HOSTED / f"avatar-{m['slug']}.png", optimize=True)
        print("profile", name)

    logo = Image.open(KDS / "_Portfolio" / "assets" / "logo.png").convert("RGBA")
    logo.thumbnail((300, 94), Image.LANCZOS)
    canvas = Image.new("RGBA", (300, 94), (0, 0, 0, 0))
    canvas.alpha_composite(logo, ((300 - logo.width) // 2, (94 - logo.height) // 2))
    canvas.save(OUT_HOSTED / "logo.png", optimize=True)
    lw = Image.open(KDS / "_Portfolio" / "assets" / "logo_w.png").convert("RGBA")
    lw.thumbnail((360, 112), Image.LANCZOS)
    lw.save(OUT_HOSTED / "logo-white.png", optimize=True)

    frames, durs = banner_frames()
    frames[0].save(OUT_HOSTED / "banner.png", optimize=True)
    save_gif(frames, durs, OUT_HOSTED / "banner.gif", 760)
    print("banner", len(frames), "frames,", round((OUT_HOSTED / "banner.gif").stat().st_size / 1024), "KB")

    for name, m in people:
        sig = signature_html(name, m, HOSTED)
        (OUT_LOCAL / "Signatures" / f"{name}.html").write_text(
            f'<!doctype html><meta charset="utf-8"><title>{e(name)} · email signature</title><body style="margin:24px">{sig}</body>',
            encoding="utf-8")

    note = ("Images in the signatures load from www.kavinandesignstudio.com/assets/email/. "
            "Replace banner.gif there to change the banner in everyone’s signature at once.")
    (OUT_HOSTED / "index.html").write_text(gallery(people, ".", note), encoding="utf-8")
    # offline copy: same page, images from a local folder
    import shutil
    for f in OUT_HOSTED.iterdir():
        if f.suffix in (".png", ".gif"):
            shutil.copy2(f, OUT_LOCAL / "assets" / f.name)
    (OUT_LOCAL / "index.html").write_text(gallery(people, "assets", note), encoding="utf-8")
    print("done:", OUT_LOCAL)


if __name__ == "__main__":
    main()
