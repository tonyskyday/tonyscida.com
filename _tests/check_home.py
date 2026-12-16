#!/usr/bin/env python3
"""Checks for the built homepage. Usage: python3 _tests/check_home.py _site/index.html [--only name,name]

Stdlib only. Prints each failing check and exits 1 if any fail.
"""
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
        "path", "circle", "rect", "stop", "line", "polyline", "polygon", "ellipse"}


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children, self.text_parts = [], []

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def text(self):
        return " ".join(" ".join([*self.text_parts, *(c.text() for c in self.children)]).split())

    def iter(self):
        for c in self.children:
            yield c
            yield from c.iter()

    def find_all(self, tag=None, cls=None, **attrs):
        out = []
        for n in self.iter():
            if tag and n.tag != tag:
                continue
            if cls and cls not in n.classes:
                continue
            if any(n.attrs.get(k) != v for k, v in attrs.items()):
                continue
            out.append(n)
        return out

    def find(self, tag=None, cls=None, **attrs):
        found = self.find_all(tag, cls, **attrs)
        return found[0] if found else None


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", [])
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.text_parts.append(data)


def parse(html):
    b = TreeBuilder()
    b.feed(html)
    return b.root


def read_yaml_scalar(path, key):
    m = re.search(rf'^{key}:\s*"(.*)"\s*$', (ROOT / path).read_text(), re.M)
    return m.group(1).replace('\\"', '"') if m else None


def performance_dates():
    return re.findall(r"^- date:\s*(\d{4}-\d{2}-\d{2})", (ROOT / "_data/performances.yml").read_text(), re.M)


CHECKS = {}


def check(fn):
    CHECKS[fn.__name__] = fn
    return fn


# ---------- Task 1: structure ----------

@check
def profile_present(doc, html):
    asides = doc.find_all("aside", cls="profile")
    assert len(asides) == 1, f"expected one aside.profile, got {len(asides)}"
    p = asides[0]
    h1 = p.find("h1")
    assert h1 and h1.text() == "Tony Scida", "h1 Tony Scida missing"
    assert "Musician · Communicator" in p.text(), "tagline missing"
    assert any(i.attrs.get("src") == "/img/headshot.jpg" for i in p.find_all("img")), "headshot missing"
    assert any(a.attrs.get("href") == "#contact" and "Send me a message" in a.text() for a in p.find_all("a")), \
        "Send me a message link missing"


@check
def social_row(doc, html):
    links = {a.attrs.get("aria-label"): a for a in doc.find_all("a", cls="social-link")}
    for name in ("Instagram", "LinkedIn", "Micro.blog", "GitHub"):
        assert name in links, f"social link {name} missing"
    assert "Blog" not in links, "Blog should not be in the social row"

    def svg_paths(a):
        return [n.attrs.get("d") for n in a.iter() if n.tag == "path"]
    assert svg_paths(links["Micro.blog"]) != svg_paths(links["GitHub"]), "Micro.blog icon is GitHub's"


def _card(doc, mod):
    c = doc.find(cls=f"card--{mod}")
    assert c is not None, f".card--{mod} missing"
    return c


def _card_href(doc, mod):
    c = _card(doc, mod)
    return c.attrs.get("href") if c.tag == "a" else (c.find("a").attrs.get("href") if c.find("a") else None)


@check
def lessons_link(doc, html):
    assert _card_href(doc, "lessons") == "/?subject=lessons#contact", _card_href(doc, "lessons")


@check
def event_link(doc, html):
    assert _card_href(doc, "event") == "/?subject=event#contact", _card_href(doc, "event")


@check
def fanfare_link(doc, html):
    c = _card(doc, "fanfare")
    a = c if c.tag == "a" else c.find("a")
    assert a.attrs.get("href") == "https://yourfanfare.com", a.attrs.get("href")
    assert a.attrs.get("target") == "_blank"
    assert "noopener" in (a.attrs.get("rel") or "")
    assert c.find("linearGradient".lower(), id="fanfare-gradient") or 'id="fanfare-gradient"' in html, \
        "Fanfare logo svg missing"


@check
def blog_card(doc, html):
    c = _card(doc, "blog")
    title, url = read_yaml_scalar("_data/blog.yml", "title"), read_yaml_scalar("_data/blog.yml", "url")
    assert _card_href(doc, "blog") == url, f"blog href {_card_href(doc, 'blog')} != {url}"
    assert title in c.text(), f"blog title {title!r} missing"


@check
def photos_card(doc, html):
    c = _card(doc, "photos")
    imgs = c.find_all("img")
    assert len(imgs) == 4, f"expected 4 photos, got {len(imgs)}"
    assert imgs[0].attrs.get("src", "").endswith("James-River-Aug-2025-11.jpg"), imgs[0].attrs.get("src")
    for i in imgs:
        assert (i.attrs.get("alt") or "").strip(), f"photo without alt: {i.attrs.get('src')}"
        assert i.attrs.get("loading") == "lazy", f"photo not lazy: {i.attrs.get('src')}"
    assert "https://glass.photo/tonyskyday" in [a.attrs.get("href") for a in [c, *c.find_all("a")]], "Glass link missing"
    for i in imgs:
        assert i.parent.tag == "a" and i.parent.attrs.get("href") == "https://glass.photo/tonyskyday", \
            f"photo not linked to Glass: {i.attrs.get('src')}"


def _hex_lum(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    def ch(v):
        v = int(v, 16) / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(h[i:i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    la, lb = sorted((_hex_lum(a), _hex_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@check
def form_field_contrast(doc, html):
    css = (ROOT / "_site/css/main.css").read_text()
    m = re.search(r"\.form-input,\s*\.form-select,\s*\.form-textarea\s*\{[^}]*?border:\s*1px solid (#[0-9a-fA-F]{3,6})", css)
    assert m, "form field border rule not found"
    ratio = _contrast(m.group(1), "#1a2420")
    assert ratio >= 3, f"field border contrast {ratio:.2f}:1 < 3:1"


@check
def about_links(doc, html):
    a = doc.find(cls="about")
    assert a is not None, ".about missing"
    hrefs = " ".join(x.attrs.get("href", "") for x in a.find_all("a"))
    assert "richmondphilharmonic.org" in hrefs and "hodgespart.com" in hrefs, hrefs


@check
def contact_form(doc, html):
    sec = doc.find("section", id="contact")
    assert sec is not None, "section#contact missing"
    form = sec.find("form")
    assert form and form.attrs.get("action", "").endswith("/f/mykwgeyo"), "form action wrong"
    assert (form.attrs.get("method") or "").upper() == "POST"
    for name in ("name", "email", "interest", "message"):
        field = next((n for n in form.iter() if n.attrs.get("name") == name), None)
        assert field is not None and "required" in field.attrs, f"required field {name} missing"
    opts = [o.attrs.get("value") for o in form.find_all("option")]
    for v in ("lessons", "event", "scale-shuffle", "other"):
        assert v in opts, f"option {v} missing"


@check
def no_scale_shuffle_link(doc, html):
    bad = [n.attrs["href"] for n in doc.iter() if "scale-shuffle" in (n.attrs.get("href") or "")]
    assert not bad, f"scale-shuffle links: {bad}"


@check
def no_favicon_ico(doc, html):
    assert "favicon.ico" not in html


# ---------- Task 2: performances ----------

def _perf_items(doc):
    return doc.find_all(cls="perf-item")


@check
def perf_items_have_dates(doc, html):
    dates = [i.attrs.get("data-date", "") for i in _perf_items(doc)]
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) for d in dates), dates
    assert dates == sorted(dates), f"not ascending: {dates}"


@check
def perf_all_rendered_without_js(doc, html):
    today = BUILD_DATE.isoformat()
    expected = 0 if HIDE_PERF else len([d for d in performance_dates() if d >= today])
    items = _perf_items(doc)
    assert len(items) == expected, f"expected {expected} upcoming items, got {len(items)}"
    assert not any("hidden" in i.attrs for i in items), "an item is hidden in markup"


@check
def perf_fallback_present(doc, html):
    c = _card(doc, "perf")
    assert c.find(cls="perf-fallback") is not None, ".perf-fallback missing"
    assert "Hear me play" in c.text()


@check
def perf_fallback_when_empty(doc, html):
    if not HIDE_PERF:
        return  # only meaningful against the hide_perf build
    c = _card(doc, "perf")
    assert not _perf_items(doc), "items rendered despite hide_performances"
    assert c.find(cls="perf-fallback") is not None


BUILD_DATE = date.today()
HIDE_PERF = False


def main(argv):
    global HIDE_PERF
    path = Path(argv[1])
    only = None
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    HIDE_PERF = "--hide-perf" in argv
    html = path.read_text()
    doc = parse(html)
    failed = 0
    for name, fn in CHECKS.items():
        if only and name not in only:
            continue
        try:
            fn(doc, html)
            print(f"PASS {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    print(f"{len(CHECKS) if not only else len(only) - 0} checks, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
