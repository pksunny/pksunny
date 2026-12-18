#!/usr/bin/env python3
"""Validate every generated asset and the README contract, with no network."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image, ImageChops, ImageFont, ImageStat
import json
import os
import re

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "generated"
SVG = "{http://www.w3.org/2000/svg}"
FONTS = Path(os.environ.get("PROFILE_FONT_DIR", "/usr/share/fonts/truetype/dejavu"))

def check_text_bounds(tree, filename):
    # Measure with conservative DejaVu equivalents to catch accidental clipping.
    # This is an extent check, not a substitute for visual browser inspection.
    width, height = int(tree.get("width")), int(tree.get("height"))
    for node in tree.iter(SVG + "text"):
        x, y, size = float(node.get("x")), float(node.get("y")), int(node.get("font-size"))
        face = ("DejaVuSansMono.ttf" if node.get("font-family") == "monospace" else
                "DejaVuSans-Bold.ttf" if node.get("font-weight") == "800" else "DejaVuSans.ttf")
        length = ImageFont.truetype(FONTS / face, size).getlength(node.text or "")
        left,right = (x-length,x) if node.get("text-anchor") == "end" else (x,x+length)
        assert left >= 5 and right <= width-5 and y+size*.24 <= height-3, f"{filename}: clipped text {node.text!r}"


class GridParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.assets = set()
        self.links = Counter()
        self.anchors = set()
        self.images = []
        self.destinations = []
        self.active_href = None
        self.stack = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        assert tag in {"p", "a", "picture", "source", "img", "details", "summary"}, f"Unexpected tag {tag}"
        if tag in {"p", "a", "picture", "details", "summary"}:
            self.stack.append(tag)
        if tag == "a":
            if "href" in attrs:
                self.active_href = attrs["href"]
                self.links[attrs["href"]] += 1
            else:
                assert re.fullmatch(r"profile-[a-z0-9-]+",attrs["name"]) and attrs["name"] not in self.anchors
                self.anchors.add(attrs["name"])
        if tag in {"source", "img"}:
            assert self.stack[-1:] == ["picture"], tag
            relative = attrs["srcset" if tag=="source" else "src"]
            assert relative.startswith("./generated/"), relative
            filename = relative.split("/")[-1]
            assert filename and (D/filename).is_file(), filename
            self.assets.add(filename)
        if tag == "img":
            assert attrs.get("alt") and len(attrs["alt"]) > 8, attrs
            assert attrs.get("width") in {"48%", "100%"}, attrs
            self.images.append(attrs["src"])
            self.destinations.append((attrs["src"], self.active_href))

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag, tag
        if tag == "a": self.active_href = None

    def handle_data(self, data):
        assert not data.strip(), f"Visible text escaped grid: {data!r}"

parser=GridParser()
parser.feed((ROOT/"README.md").read_text())
assert not parser.stack
assert len(parser.images) >= 50, len(parser.images)
assert len(parser.assets) == len(parser.images)*4+4, "Each image needs dark/light and motion/still assets"
assert parser.assets == {p.name for p in D.iterdir() if p.is_file()}, "Missing or orphan generated assets"
cfg=json.loads((ROOT/"profile.json").read_text())
preserved={cfg["portfolio"],cfg["linkedin"],cfg["whatsapp"],"mailto:"+cfg["email"],*cfg["socials"].values()}
preserved.update(p[k] for p in cfg["projects"] for k in ("android","ios") if p.get(k) and (k != "android" or p.get("androidAvailable", True)))
preserved.update(c["url"] for c in cfg["credentials"] if c.get("url"))
assert preserved.issubset(parser.links), sorted(preserved-set(parser.links))
for url in parser.links:
    assert url=="./PROFILE_TEXT.md" or url.startswith(("https://", "mailto:")) or (url.startswith("#user-content-") and url.removeprefix("#user-content-") in parser.anchors), url
for slug,key,name in (("play","android","Live Play Store Apps"),("apple","ios","Live App Store Apps")):
    assert parser.links[f"#user-content-profile-{slug}-apps"] == 1
    expected=[app for app in cfg["projects"] if app.get(key) and (key!="android" or app.get("androidAvailable",True))]
    for app in expected:
        assert parser.links[app[key]]>=1, f"Missing store tile for {app[key]}"
    asset=(D/f"proof-{slug}-dark.svg").read_text()
    assert f">{len(expected)}</text>" in asset and name in asset
for path in [ROOT/"README.md",ROOT/"PROFILE_TEXT.md",ROOT/"profile.json",*D.glob("*.svg")]:
    forbidden=r"(?i)(?:\b50\s*MB|\b1\s*MB|\bCV[-\s]reported|according to my CV|based on supplied materials|reported installs|candidate-reported|pending confirmation|my info repo|this portfolio showcases|passionate developer|coding enthusiast|tech enthusiast)"
    assert not re.search(forbidden,path.read_text()), path
assert (ROOT/"PROFILE_TEXT.md").is_file(), "Missing accessible text profile"
assert "hero-mhh-vnext-dark.gif" in parser.images[0], "Missing desktop Retina hero"
assert sum("hero-mhh-mobile" in f for f in parser.assets)==4, "Missing responsive hero fallbacks"
for slug,key in (("play","android"),("apple","ios")):
    expected=[p[key] for p in cfg["projects"] if p.get(key) and (key!="android" or p.get("androidAvailable",True))]
    assert len(set(expected))==len(expected), f"Duplicate production store listing: {slug}"
    links=[u for src,u in parser.destinations if re.search(rf"/app-{slug}-[0-9]+-dark\.svg$",src)]
    assert sorted(links)==sorted(expected), f"Missing, duplicated, or wrongly linked catalog tile: {slug}"
assert all(a.get("iosName") for a in cfg["projects"] if a.get("ios")), "Use an explicit Apple storefront title"

for filename in parser.assets:
    p=D/filename
    if p.suffix==".svg":
        tree=ET.parse(p).getroot()
        assert tree.tag==SVG+"svg", filename
        assert tree.find(SVG+"title") is not None, filename
        tags={node.tag.removeprefix(SVG) for node in tree.iter()}
        assert not tags.intersection({"script","foreignObject","image","iframe"}), filename
        assert bool(tags.intersection({"animate","animateTransform"})) != filename.endswith("-still.svg"), filename
        assert p.stat().st_size < 40_000, filename
        check_text_bounds(tree, filename)
    elif p.suffix==".gif":
        with Image.open(p) as im, Image.open(p.with_suffix(".png")) as png:
            assert im.size == png.size == (1900,838), filename
            assert 20 < im.n_frames < 60 and p.stat().st_size < 550_000, filename
            assert "loop" not in im.info, filename
            delta = ImageChops.difference(im.convert("RGB"), png.convert("RGB"))
            assert sum(ImageStat.Stat(delta).mean) < 5, "First frame differs unexpectedly from visible fallback"
            im.seek(im.n_frames // 2)
            assert ImageChops.difference(im.convert("RGB"),png.convert("RGB")).getbbox(), "No visible animation"
            im.seek(im.n_frames - 1)
            delta = ImageChops.difference(im.convert("RGB"), png.convert("RGB"))
            assert sum(ImageStat.Stat(delta).mean) < 5, "Final portrait doesn't return to static state"
for theme in ("dark","light"):
    img=Image.open(D/f"hero-mhh-vnext-{theme}.png").convert("RGB")
    portrait=img.crop((68,175,568,675))
    assert len(portrait.getcolors(500)) >= 5, "Missing portrait grid tones"
print(f"Validated {len(parser.images)} tiles; {len(parser.assets)} assets, {sum(parser.links.values())} clickable images, all configured destinations, and both animated portraits.")
