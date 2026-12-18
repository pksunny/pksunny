#!/usr/bin/env python3
"""Render a GitHub-native contribution grid. All visible copy is in local assets."""
from __future__ import annotations

import html
import json
from pathlib import Path
import sys
import os
import textwrap
import re
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "generated"
ASSETS = ROOT / "assets"
THEMES = {
    "dark": dict(bg="#091619", panel="#102529", line="#234044", ink="#ECFCF8",
                 muted="#ABCAC6", accent="#41E8CF", warm="#F0CF93",
                 levels=("#102A2D", "#184248", "#227C78", "#32AE9C", "#72FFE5")),
    "light": dict(bg="#EEF8F4", panel="#FCFFFD", line="#B7D5CD", ink="#102A29",
                  muted="#365B57", accent="#026D61", warm="#745117",
                  levels=("#DFEFE9", "#BAE2D5", "#7FC9B5", "#359F8B", "#076C60")),
}
FONT_DIR = Path(os.environ.get("PROFILE_FONT_DIR","/usr/share/fonts/truetype/dejavu"))
SANS = FONT_DIR / "DejaVuSans.ttf"
BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
MONO = FONT_DIR / "DejaVuSansMono.ttf"
W = 760
HERO_SCALE = 2.5
HERO_HEIGHT = 335
HERO_ASSET = "hero-mhh-vnext"  # Versioned path bypasses caches of the smaller hero.
SMALL = 368
MEDIUM = 620
FRAME = {"radius":14,"grid":20,"stroke":0.65,"inset":22,"gap":8}
HERO_MOBILE = "hero-mhh-mobile"
ESC = html.escape


def font(size: int, kind: str):
    family = {"bold": BOLD, "mono": MONO, "sans": SANS}[kind]
    return ImageFont.truetype(family, size)


def checked_href(url: str):
    if re.fullmatch(r"#(?:user-content-)?profile-[a-z0-9-]+", url):
        return url
    if url == "./PROFILE_TEXT.md":
        return url
    parsed = urlparse(url)
    if parsed.scheme == "mailto" and parsed.path and "@" in parsed.path:
        return ESC(url, quote=True)
    if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
        return ESC(url, quote=True)
    raise ValueError(f"Unsupported link: {url!r}")


def write(path: Path, content: bytes):
    if not path.exists() or path.read_bytes() != content:
        path.write_bytes(content)


def rect(x, y, w, h, color, radius=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}" {extra}/>'


def text(x, y, value, size, fill, kind="sans", extra=""):
    family = "monospace" if kind == "mono" else "Arial,Helvetica,sans-serif"
    weight = 800 if kind == "bold" else 400
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{ESC(str(value))}</text>'


def lines(x, y, value, width, size, fill, kind="sans", step=None):
    return "".join(text(x, y + (step or size + 5) * i, s, size, fill, kind)
                   for i, s in enumerate(textwrap.wrap(value, width, break_long_words=False,
                                                        break_on_hyphens=False)))


def motion(kind, w, h, t, idx):
    # Finite distinctly paced sequences. No global opacity fades or rapid flashes.
    y = h - 8
    delay = f"{.13 + (idx % 7) * .08:.2f}s"
    accent = t["accent"]
    if kind == "flow":
        travel=w-77
        return (f'<path d="M24 {h-17}h{w-48}" stroke="{t["line"]}" stroke-width="2"/>'
                f'<rect x="24" y="{h-20}" width="15" height="6" rx="2" fill="{accent}" opacity=".72">'
                f'<animateTransform attributeName="transform" type="translate" values="0 0;{travel} 0" dur="1.35s" begin="{delay}" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".22 .73 .38 1"/></rect>')
    if kind == "work":
        return "".join(
            f'<rect x="{15 + j * 10}" y="{y-7}" width="6" height="6" rx="1" fill="{accent}" opacity=".52"><animate attributeName="opacity" values=".52;1;.52" dur=".8s" begin="{.2 + (j * .10):.2f}s" fill="freeze"/></rect>'
            for j in range(8))
    if kind == "proof":
        length = w - 48
        return f'<path d="M24 {y}h{length}" stroke="{accent}" stroke-width="2" opacity=".68" stroke-dasharray="{length}" stroke-dashoffset="{length}"><animate attributeName="stroke-dashoffset" values="{length};0" dur="1.25s" begin="{delay}" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".22 .9 .26 1"/></path>'
    if kind == "activity":
        return f'<rect x="20" y="{y-3}" width="25" height="3" rx="1" fill="{accent}" opacity=".7"><animateTransform attributeName="transform" type="translate" values="0 0;{w-65} 0" dur="1.8s" begin="{delay}" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".3 .65 .3 1"/></rect>'
    return f'<rect x="14" y="{y-2}" width="16" height="2" rx="1" fill="{accent}" opacity=".75"><animate attributeName="width" values="16;{min(105, w-30)}" dur="1s" begin="{delay}" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".15 .65 .3 1"/></rect>'


def frame(w, h, t, caption, body, active="", idx=0):
    grid = '<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{{LINE}}" stroke-opacity=".48" stroke-width=".65"/></pattern>'.replace("{{LINE}}", t["line"])
    base = (rect(1, 1, w-2, h-2, t["bg"], FRAME["radius"], f'stroke="{t["line"]}"')
            + rect(2, 2, w-4, h-4, "url(#grid)", 13))
    ticks = "".join(rect(w - 66 + 9*i, 11, 5, 5, c, 1)
                    for i, c in enumerate(t["levels"])) if w >= 300 else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f'<title>{ESC(caption)}</title><defs>{grid}</defs>{base}{ticks}{body}'
            f'{motion(active,w,h,t,idx) if active else ""}</svg>')


def hero_image(pixels, theme, p, frame_index=None):
    assert len(pixels) == 1600 and all(isinstance(v, int) and 0 <= v <= 255 for v in pixels)
    t = THEMES[theme]
    h = HERO_HEIGHT
    def px(value):
        return round(value * HERO_SCALE)
    def coords(values):
        return tuple(px(v) for v in values)
    def scaled_font(size, kind):
        return font(px(size), kind)

    im = Image.new("RGB", coords((W, h)), t["bg"])
    draw = ImageDraw.Draw(im)

    def line(points, fill):
        draw.line(coords(points), fill=fill, width=max(1, px(0.55)))

    def box(bounds, fill):
        draw.rectangle(coords(bounds), fill=fill)

    def rounded(bounds, radius, outline, width=1, fill=None):
        draw.rounded_rectangle(coords(bounds), radius=px(radius), fill=fill,
                               outline=outline, width=max(1, px(width)))

    def label(point, value, fill, font):
        draw.text(coords(point), value, fill=fill, font=font)
    for x in range(17, W-13, 18):
        line((x, 2, x, h-3), fill=t["panel"])
    for y in range(17, h-13, 18):
        line((2, y, W-3, y), fill=t["panel"])
    rounded((1,1,W-2,h-2), radius=13, outline=t["line"], width=2)
    box((18, 49, W-19, 49), fill=t["line"])
    rounded((22,65,231,274), radius=10, fill=t["panel"], outline=t["line"], width=2)
    rounded((520,15,735,39), radius=8, fill=t["panel"], outline=t["line"])
    box((532,24,539,31), fill=t["accent"])
    label((549, 22), "AVAILABLE FOR WORK", fill=t["accent"], font=scaled_font(12,"mono"))
    label((23,20), "MHH / MOBILE ENGINEERING", fill=t["accent"], font=scaled_font(15,"mono"))
    label((259,69), p["role"].upper(), fill=t["accent"], font=scaled_font(19,"mono"))
    name_lines=(p["name"].split(" ",1)+[""])[:2]
    for start,line in zip((95,144),name_lines):
        size=47
        while size>24 and draw.textlength(line,font=scaled_font(size,"bold"))>px(470):
            size-=1
        label((256,start), line, fill=t["ink"], font=scaled_font(size,"bold"))
    label((259,209), p["heroSubtitle"], fill=t["ink"], font=scaled_font(21,"sans"))
    label((259,245), "PAKISTAN  /  REMOTE OR RELOCATION", fill=t["muted"], font=scaled_font(16,"mono"))
    label((259,275), "ARCHITECTURE  •  INTEGRATION  •  RELEASE", fill=t["accent"], font=scaled_font(16,"mono"))
    for i, val in enumerate(pixels):
        x, y = i % 40, i // 40
        level = min(4, val // 52)
        if frame_index is not None:
            # Smooth diagonal scanner advances over an already-visible portrait.
            phase = (x * .7 + y * .9) - (-7 + frame_index * 2.3)
            if 0 <= phase < 8 and level > 0:
                level = min(4, level + (2 if phase < 3 else 1))
            # Two spatially coherent faces of the scan settle into the authorized portrait.
            # The already-readable baseline remains present throughout.
            if 0 < frame_index < 13 and level > 1 and ((x // 8 + 2 * (y // 8)) % 9 == frame_index - 1):
                level = min(4,level + 1)
        box((27 + x*5,70 + y*5,30 + x*5,73 + y*5), fill=t["levels"][level])
    # Align both ends with the inner panel edges and leave a full footer gutter.
    for i in range(48):
        x = 22 + i * ((W - 44 - 7) / 47)
        color = t["accent"] if frame_index is not None and i <= frame_index*1.4 else t["line"]
        box((x, h-25, x+7, h-22), fill=color)
    return im


def generate_hero(cfg, pixels):
    for theme in THEMES:
        import io
        base = hero_image(pixels, theme, cfg)
        bio = io.BytesIO()
        base.save(bio, "PNG", optimize=True)
        write(OUT / f"{HERO_ASSET}-{theme}.png", bio.getvalue())
        frames = [base] + [hero_image(pixels, theme, cfg, i) for i in range(35)] + [base]
        motion_out = io.BytesIO()
        # No looping: the complete portrait is in frame 1 and the final frame.
        frames[0].save(motion_out, "GIF", save_all=True, append_images=frames[1:],
                       duration=[180]+[55]*35+[1000], optimize=True, disposal=1)
        write(OUT / f"{HERO_ASSET}-{theme}.gif", motion_out.getvalue())


def mobile_hero(deck,p,pixels):
    """Native vector at narrow widths; compact paths group 40×40 tiles by luminance."""
    caption = f'{p["name"]}: {p["role"]}. {p["heroSubtitle"]} {p["availability"]}'
    w,h=388,280
    for theme,t in THEMES.items():
        name=p["name"].split(" ",1)
        b=text(19,27,"MHH / MOBILE ENGINEERING",15,t["accent"],"mono")
        b+=text(19,56,p["role"],24,t["ink"],"bold")
        b+=rect(19,76,130,130,t["panel"],8)
        for level,color in enumerate(t["levels"]):
            sub=[]
            for i,value in enumerate(pixels):
                if min(4,value//52)==level:
                    x=24+(i%40)*3; y=81+(i//40)*3
                    sub.append(f"M{x} {y}h2v2h-2z")
            b+=f'<path d="{"".join(sub)}" fill="{color}"/>'
        b+=text(166,119,name[0],26,t["ink"],"bold")
        if len(name)>1:
            b+=text(166,150,name[1],25,t["ink"],"bold")
        b+=text(166,177,"ANDROID + iOS",15,t["accent"],"mono")
        b+=text(19,235,"Remote or relocation",19,t["ink"],"bold")
        b+=text(19,255,"Full-time roles and client projects.",16,t["muted"])
        # Accent tiles only; no essential text blinks or disappears.
        animated=""
        for i in range(14):
            x=19+i*25
            animated+=f'<rect x="{x}" y="266" width="8" height="4" rx="1" fill="{t["accent"]}" opacity=".28"><animate attributeName="opacity" values=".28;.65;.28" dur=".7s" begin="{.22+i*.075:.2f}s" fill="freeze"/></rect>'
        for still in (False,True):
            file=f"{HERO_MOBILE}-{theme}{'-still' if still else ''}.svg"
            deck.expected.add(file)
            write(OUT/file,frame(w,h,t,caption,b+("" if still else animated)).encode())
    return caption


class Deck:
    def __init__(self):
        self.markup = ['<!-- Generated by scripts/generate.py. Edit profile.json and the generator. -->']
        self.expected = {f"{HERO_ASSET}-{theme}.{fmt}" for theme in THEMES for fmt in ("png", "gif")}
        self.i = 0
        self.motion_index = 0

    def pic(self, name, alt, width, link=None, hero=False):
        def asset(theme, still=False):
            suffix = ("png" if still else "gif") if hero else "svg"
            return f"./generated/{name}-{theme}{'-still' if still and not hero else ''}.{suffix}"

        alt = ESC(alt, quote=True)
        mobile_sources=()
        if hero:
            def m(t,still=False):
                return f"./generated/{HERO_MOBILE}-{t}{'-still' if still else ''}.svg"
            mobile_sources=(
                f'<source media="(max-width: 600px) and (prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="{m("light",True)}">',
                f'<source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="{m("dark",True)}">',
                f'<source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="{m("light")}">',
                f'<source media="(max-width: 600px)" srcset="{m("dark")}">',
            )
        sources = mobile_sources + (
            f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="{asset("light",True)}">',
            f'<source media="(prefers-reduced-motion: reduce)" srcset="{asset("dark",True)}">',
            f'<source media="(prefers-color-scheme: light)" srcset="{asset("light")}">',
        )
        image = f'<picture>{"".join(sources)}<img alt="{alt}" width="{width}" src="{asset("dark")}"></picture>'
        return f'<a href="{checked_href(link)}">{image}</a>' if link else image

    def card(self, name, w, h, alt, body, kind, width="100%", link=None):
        self.i += 1
        self.motion_index += 1
        for theme, t in THEMES.items():
            for suffix, active in (("", kind), ("-still", "")):
                filename = f"{name}-{theme}{suffix}.svg"
                self.expected.add(filename)
                write(OUT / filename, frame(w,h,t,alt,body(t),active,self.motion_index).encode())
        return self.pic(name, alt, width, link)

    def row(self, *cards):
        self.markup.append('<p align="center">\n  ' + '\n  '.join(cards) + '\n</p>')

    def details_start(self, summary):
        self.markup.append("<details>\n<summary>"+summary+"</summary>")

    def details_end(self):
        self.markup.append("</details>")

    def anchor(self, name):
        checked_href("#"+name)
        self.markup.append(f'<a name="{name}"></a>')

    def title(self, slug, code, title, blurb):
        return self.card(slug, W, 117, f"{title}. {blurb}", lambda t:
                         text(24,28,code,16,t["accent"],"mono")
                         + text(24,66,title,34,t["ink"],"bold")
                         + text(25,94,blurb,19,t["muted"]), "trace")

    def link(self, slug, label, detail, url):
        return self.card(slug, SMALL, 80, f"{label}: {detail}", lambda t:
                         rect(15,16,38,38,t["panel"],7)
                         + text(24,43,"↗",23,t["accent"],"bold")
                         + text(64,34,label,26,t["ink"],"bold")
                         + text(64,54,detail,15,t["muted"],"mono"), "trace",
                         width="48%", link=url)


def store_proof(deck, slug, count, label):
    return deck.card(f"proof-{slug}", SMALL, 129,
                     f"{count} {label}. See the live listings.", lambda t:
                     text(20,49,count,43,t["accent"],"bold")
                     + text(20,83,label,25,t["ink"],"bold")
                     + text(20,107,"VIEW LIVE LISTINGS ↗",14,t["muted"],"mono"),
                     "proof","48%",f"#user-content-profile-{slug}-apps")


def app_card(deck, item, store, sequence):
    apple = store == "App Store"
    name = item.get("iosName",item["name"]) if apple else item["name"]
    url = item["ios" if apple else "android"]
    category, desc = item["category"], item["description"]
    downloads = None if apple else item.get("googlePlayTier")
    details = f" · {downloads} DOWNLOADS" if downloads else ""
    slug=f"app-{'apple' if apple else 'play'}-{sequence:02d}"
    def body(t):
        return (text(21,31,f"{sequence:02d} / {category.upper()}",17,t["accent"],"mono")
                + "".join(rect(544+(i%4)*12,17+(i//4)*12,8,8,t["levels"][(i+sequence)%5],2)
                           for i in range(8))
                + text(21,69,name,29,t["ink"],"bold")
                + lines(21,103,desc,56,20,t["muted"],step=22)
                + text(596,153,store.upper()+" ↗"+details,15,t["accent"],"mono",'text-anchor="end"'))
    alt=f"{name}. {desc} Open on {store}."
    if downloads:
        alt += f" {downloads} reported downloads."
    return deck.card(slug, MEDIUM,171,alt,body,"work",link=url)


def compact_card(deck, name, title, tag, detail, motion_kind="trace", url=None):
    def body(t):
        return (text(22,27,tag,16,t["accent"],"mono")
                +text(22,58,title,27,t["ink"],"bold")
                +lines(22,86,detail,51,21,t["muted"],step=24))
    alt=f"{title}. {detail}"
    return deck.card(name,MEDIUM,142,alt,body,motion_kind,link=url)


def story_card(deck, i, c):
    def body(t):
        out=text(22,26,c["kicker"],16,t["accent"],"mono")+text(22,63,c["title"],30,t["ink"],"bold")
        out+=lines(22,96,c["context"],53,20,t["muted"],step=22)
        out+=lines(22,150,c["approach"],51,20,t["ink"],step=23)
        out+=lines(22,228,c["detail"],52,18,t["muted"],step=21)
        for j, label in enumerate(c["flow"]):
            x=23+j*196
            out+=rect(x,289,181,33,t["panel"],5)+text(x+11,311,label,17,t["accent"],"mono")
        return out
    alt=f'{c["title"]}. {c["context"]} {c["approach"]} {c["detail"]}'
    return deck.card(f"case-{i:02d}",MEDIUM,348,alt,body,"flow")


def build(p, stats, pixels):
    d=Deck()
    home=f'https://github.com/{p["username"]}'
    d.row(d.pic(HERO_ASSET,mobile_hero(d,p,pixels),"100%",hero=True))
    d.row(d.link("top-portfolio","Portfolio","WORK + CASE STUDIES",p["portfolio"]),
          d.link("top-linkedin","Hire / collaborate","LINKEDIN",p["linkedin"]))
    d.row(d.link("top-text","Text profile","READ THE ACCESSIBLE VERSION","./PROFILE_TEXT.md"),
          d.link("top-email","Email","CONTACT ME","mailto:"+p["email"]))
    ordered=sorted(p["projects"],key=lambda item:not item["name"].startswith("Notes:"))
    play_apps=[item for item in ordered if item.get("android") and item.get("androidAvailable",True)]
    apple_apps=[item for item in ordered if item.get("ios")]
    d.row(d.title("proof-intro","01 / LIVE PORTFOLIO","Published mobile work",
                  "Explore the apps on the platform you use."))
    d.row(store_proof(d,"play",len(play_apps),"Live Play Store Apps"),
          store_proof(d,"apple",len(apple_apps),"Live App Store Apps"))
    d.row(d.title("capability-intro","02 / ENGINEERING","What I work on",
                  "Flutter features, app architecture, API integration and releases."))
    for i,c in enumerate(p["capabilities"],1):
        d.row(compact_card(d,f"capability-{i:02d}",c["title"],c["tag"],c["detail"],"work"))
    d.row(d.title("selected-intro","03 / PRODUCTION","Start with these apps",
                  "See the listing, try the product and compare platforms."))
    for i,item in enumerate(play_apps[:3],1):
        d.row(compact_card(d,f"selected-{i:02d}",item["name"],"GOOGLE PLAY ↗",item["description"],"work",item["android"]))
    d.row(d.title("case-intro","04 / ENGINEERING EXAMPLES","Look at the work",
                  "Public apps, Flutter examples and this profile’s source."))
    for i,case in enumerate(p["caseStudies"],1):
        d.row(story_card(d,i,case))
        d.row(*(d.link(f"case-{i:02d}-link-{j:02d}",item["label"],"OPEN SOURCE ↗" if i>1 else "VIEW LISTING ↗",item["url"])
                for j,item in enumerate(case["links"],1)))
    d.row(d.title("lifecycle-intro","05 / DELIVERY","How I build a feature",
                  "Start with the workflow, then follow it through release."))
    for i,stage in enumerate(p["lifecycle"],1):
        d.row(compact_card(d,f"stage-{i:02d}",stage["title"],f"STAGE {i:02d}",stage["detail"],"flow"))
    def career(t):
        b=text(24,29,"06 / EXPERIENCE",16,t["accent"],"mono")+text(24,65,"My mobile engineering roles",32,t["ink"],"bold")
        for i,item in enumerate(p["experience"]):
            y=99 + i*103
            b+=rect(19,y,582,94,t["panel"],8)
            b+=text(38,y+26,item["role"],25,t["ink"],"bold")
            b+=text(38,y+47,item["company"],19,t["accent"])
            b+=lines(34,y+66,item["detail"],51,19,t["muted"],step=21)
            b+=text(589,y+25,item["period"],13,t["muted"],"mono",'text-anchor="end"')
        b+=text(25,438,"BS Computer Science",24,t["ink"],"bold")
        b+=text(25,462,"PMAS Arid Agriculture University, Rawalpindi",17,t["muted"])
        b+=text(591,438,"2018–2022 / CGPA 3.46",14,t["accent"],"mono",'text-anchor="end"')
        return b
    d.row(d.card("career",MEDIUM,486,"Career: "+'; '.join(f"{e['role']} at {e['company']}, {e['period']}. {e['detail']}" for e in p["experience"])+". BS Computer Science at PMAS Arid Agriculture University, 2018 to 2022, CGPA 3.46.",career,"trace"))
    d.row(d.title("more-intro","07 / PUBLIC WORK","Repositories worth opening",
                  "Look at the Flutter examples and the profile implementation."))
    for i,repo in enumerate(p["selectedRepositories"],1):
        d.row(compact_card(d,f"repo-{i:02d}",repo["title"],"PUBLIC REPOSITORY ↗",
                           repo["detail"],"work",repo["url"]))
    d.row(d.link("web-work","Ceilings UK","OPEN PRODUCTION SITE","https://uniquesuspendedceilings.co.uk/"))
    d.anchor("profile-apple-apps")
    d.row(d.title("app-apple-intro","08 / APP DIRECTORY","App Store releases",
                  "Open each iOS listing directly in the App Store."))
    for i,item in enumerate(apple_apps,1):
        d.row(app_card(d,item,"App Store",i))
    d.anchor("profile-play-apps")
    d.row(d.title("app-play-intro","08 / APP DIRECTORY","Google Play releases",
                  "Open each Android listing directly in Google Play."))
    for i,item in enumerate(play_apps,1):
        d.row(app_card(d,item,"Google Play",i))
    d.row(compact_card(d,"ecosystem","Technical ecosystem","TOOLS I USE",
                       "Flutter and Dart, BLoC or Riverpod, Firebase and REST, SQLite or Hive, and release CI/CD.","work"))
    d.details_start(d.title("credentials-intro","09 / CONTINUOUS LEARNING","Professional qualifications",
                  "Open for course titles, issuers and verification links."))
    for i,c in enumerate(p["credentials"],1):
        def cert(t,i=i,c=c):
            title=c["name"]
            return (text(21,26,f"{i:02d} / {c['issuer'].upper()}",16,t["accent"],"mono")
                   +lines(21,61,title,34,25,t["ink"],"bold",26)
                   + text(21,116,c["date"] or c.get("type","Course completion"),15,t["muted"],"mono")
                   + text(596,116,"VERIFY ↗" if c.get("url") else "NO PUBLIC LINK",15,t["accent"],"mono",'text-anchor="end"'))
        alt=f'{c["name"]}. {c["issuer"]}. {c["date"]}. '+("Verify credential." if c.get("url") else "No public verification link.")
        d.row(d.card(f"credential-{i:02d}",MEDIUM,135,alt,cert,"work",link=c.get("url")))
    d.details_end()

    def telemetry(t):
        b=text(24,30,"10 / GITHUB ACTIVITY",16,t["accent"],"mono")+text(24,67,"A year of work, one square at a time.",33,t["ink"],"bold")
        for i,(key,val) in enumerate((("PUBLIC REPOS",stats.get("repos")),("STARS",stats.get("stars")),("FOLLOWERS",stats.get("followers")),("CONTRIBUTIONS",stats.get("total")),("CURRENT STREAK",stats.get("currentStreak")),("LONGEST STREAK",stats.get("longest")))):
            x=24+(i%3)*238; y=87+(i//3)*60
            b+=rect(x,y,225,52,t["panel"],6)
            b+=text(x+12,y+22,val if val is not None else "—",25,t["accent"],"bold")
            b+=text(x+12,y+43,key,13,t["muted"],"mono")
        days=stats.get("days",[])
        if days:
            from datetime import date, timedelta
            vals={d["date"]:d["count"] for d in days}
            end=date.fromisoformat(days[-1]["date"])
            start=end-timedelta(days=((end.weekday()+1)%7)+364)
            # One compact path per tone, not hundreds of SVG DOM nodes.
            for level, color in enumerate(t["levels"]):
                cells=[]
                for i in range(371):
                    v=vals.get((start+timedelta(days=i)).isoformat(),0)
                    l=0 if v==0 else 1 if v<3 else 2 if v<6 else 3 if v<10 else 4
                    if l==level:
                        x,y=24+(i//7)*13.5,223+(i%7)*11
                        cells.append(f"M{x:g} {y}h9v8h-9z")
                b+=f'<path fill="{color}" d="{"".join(cells)}"/>'
            stamp=(stats.get("calendarUpdated") or stats.get("updated") or "")[:10]
            b+=text(24,321,f'{("LAST GOOD SNAPSHOT" if stats.get("calendarStale") else "CALENDAR REFRESH")} / {stamp} UTC',16,t["muted"],"mono")
        else:
            b+=text(24,260,"Contribution calendar not available.",24,t["muted"],"bold")
        return b
    d.row(d.card("activity",W,345,
                 f'GitHub activity. Public repositories {stats.get("repos","unavailable")}; stars {stats.get("stars","unavailable")}; followers {stats.get("followers","unavailable")}; contributions {stats.get("total","unavailable")}; current streak {stats.get("currentStreak","unavailable")}; longest streak {stats.get("longest","unavailable")}. Click for GitHub contribution history.',
                 telemetry,"activity",link=home))
    d.row(d.link("repos","Repositories","BROWSE MY CODE",home+"?tab=repositories"),
          d.link("contributions","Contribution history","OPEN FULL GITHUB HISTORY",home))
    d.row(d.title("contact-intro","11 / CONTACT",p["contactHeadline"],p["contactDetail"]))
    links=[("Portfolio","EXPLORE THE WORK",p["portfolio"]),("LinkedIn","HIRING + COLLABORATION",p["linkedin"]),
           ("Email","SEND A PROJECT BRIEF","mailto:"+p["email"]),("WhatsApp","START A CONVERSATION",p["whatsapp"])]
    links += [(k,"OPEN PROFILE",v) for k,v in sorted(p["socials"].items(), key=lambda pair:pair[0] not in {"Upwork","Freelancer"})]
    cards=[d.link(f"contact-{i:02d}",name,detail,url) for i,(name,detail,url) in enumerate(links,1)]
    for i in range(0,len(cards),2): d.row(*cards[i:i+2])
    write_text_profile(p, play_apps, apple_apps)
    write(ROOT/"README.md",("\n\n".join(d.markup)+"\n").encode())
    # Remove legacy cards only when they live in this generated-output directory.
    for path in OUT.iterdir():
        if path.is_file() and path.suffix in {".gif",".png",".svg"} and path.name not in d.expected:
            path.unlink()
    return d


def write_text_profile(p,play,apple):
    out=[f'# {p["name"]}',f'{p["role"]} in {p["location"]}. {p["heroSubtitle"]}',
         p["availability"],
         f'[Portfolio]({p["portfolio"]}) · [LinkedIn]({p["linkedin"]}) · [Email](mailto:{p["email"]}) · [WhatsApp]({p["whatsapp"]})',
         "## Engineering capabilities"]
    out.extend(f'- **{c["title"]}:** {c["detail"]}' for c in p["capabilities"])
    out.append("## Engineering examples")
    for c in p["caseStudies"]:
        out.extend([f'### {c["title"]}',c["context"]+" "+c["approach"]+" "+c["detail"]])
        out.extend(f'- [{l["label"]}]({l["url"]})' for l in c["links"])
    out.append("## Experience")
    out.extend(f'- **{e["role"]}**, {e["company"]} ({e["period"]}). {e["detail"]}' for e in p["experience"])
    out.extend(["BS Computer Science, PMAS Arid Agriculture University, 2018–2022.",
                "## Public repositories"])
    out.extend(f'- [{r["title"]}]({r["url"]}): {r["detail"]}' for r in p["selectedRepositories"])
    out.append(f"## Google Play ({len(play)} live listings)")
    out.extend(f'- [{a["name"]}]({a["android"]}): {a["description"]}' for a in play)
    out.append(f"## App Store ({len(apple)} live listings)")
    out.extend(f'- [{a.get("iosName",a["name"])}]({a["ios"]}): {a["description"]}' for a in apple)
    out.append("## Qualifications")
    for c in p["credentials"]:
        title=f'[{c["name"]}]({c["url"]})' if c.get("url") else c["name"]
        out.append(f'- {title} · {c["issuer"]}'+(f' · {c["date"]}' if c.get("date") else ""))
    write(ROOT/"PROFILE_TEXT.md",("\n\n".join(out)+"\n").encode())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    p=json.loads((ROOT/"profile.json").read_text())
    pixels=json.loads((ASSETS/"portrait-grid.json").read_text())
    stats=json.loads((ASSETS/"github-data.json").read_text())
    if "--skip-hero" not in sys.argv:
        generate_hero(p,pixels)
    deck=build(p,stats,pixels)
    print(f"Generated {deck.i} grid tiles plus hero, {len(deck.expected)} dark/light and motion assets.")
