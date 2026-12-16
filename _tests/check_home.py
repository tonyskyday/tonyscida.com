#!/usr/bin/env python3
"""Checks for the built homepage (stdlib only).

Usage: python3 _tests/check_home.py SITE/index.html [options]
  --only a,b         run only these checks (unknown names are an error)
  --hide-perf        the build used _tests/hide_perf.yml (no performances)
  --today YYYY-MM-DD the build's "today" (default: today in America/New_York, as in _config.yml)
  --data-dir DIR     the _data folder the build used (default: _data)
  --fixture          the build used _tests/pinned.yml; check the fixture's exact dates

Prints PASS / FAIL / SKIP / ERROR per check and a summary; exits 1 if any fail or error.
"""
import re
import sys
from datetime import date, datetime
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Void HTML tags, plus SVG children that the site's markup writes as <path ...></path> or self-closed;
# treating them as void keeps the tree from nesting following siblings inside them.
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


def read_yaml_scalar(name, key):
    m = re.search(rf'^{key}:\s*"(.*)"\s*$', (DATA_DIR / name).read_text(), re.M)
    return m.group(1).replace('\\"', '"') if m else None


DATE_LINE = re.compile(r"^\s*-?\s*date:\s*(.*?)\s*$", re.M)


def performance_dates():
    return [d.strip('"\'') for d in DATE_LINE.findall((DATA_DIR / "performances.yml").read_text())]


class Skip(Exception):
    """Raised by a check that does not apply to this build."""


CHECKS = {}


def check(fn):
    CHECKS[fn.__name__] = fn
    return fn


# ---------- Structure ----------

@check
def profile_present(doc, html):
    asides = doc.find_all("aside", cls="profile")
    assert len(asides) == 1, f"expected one aside.profile, got {len(asides)}"
    p = asides[0]
    h1 = p.find("h1")
    assert h1 and h1.text() == "Tony Scida", "h1 Tony Scida missing"
    assert "Musician · Communicator" in p.text(), "tagline missing"
    shot = next((i for i in p.find_all("img") if i.attrs.get("src") == "/img/headshot.jpg"), None)
    assert shot is not None, "headshot missing"
    assert shot.attrs.get("alt") == "", "headshot alt should be empty: the name heading right below already says it"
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
    title, url = read_yaml_scalar("blog.yml", "title"), read_yaml_scalar("blog.yml", "url")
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
    css = (SITE_DIR / "css/main.css").read_text()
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
def private_files_not_published(doc, html):
    leaked = [n for n in ("CLAUDE.md", "README.md", "Gemfile", "Gemfile.lock", "_docs", "_tests", ".github", "vendor")
              if (SITE_DIR / n).exists()]
    assert not leaked, f"published but shouldn't be: {leaked}"
    assert (SITE_DIR / "files/resources.json").is_file(), "files/resources.json must stay published"


@check
def no_favicon_ico(doc, html):
    assert "favicon.ico" not in html


# ---------- Performances ----------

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
        raise Skip("only meaningful against the hide_perf build")
    c = _card(doc, "perf")
    assert not _perf_items(doc), "items rendered despite hide_performances"
    assert c.find(cls="perf-fallback") is not None


@check
def perf_dates_valid(doc, html):
    text = (DATA_DIR / "performances.yml").read_text()
    entries = len(re.findall(r"^- ", text, re.M))
    dates = performance_dates()
    bad = [d for d in dates if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
    assert not bad, f"performance dates must be YYYY-MM-DD (unreadable dates are silently dropped): {bad}"
    assert entries == len(dates), f"{entries} performances but {len(dates)} date: lines — an entry has no date"


@check
def perf_state_classes(doc, html):
    c = _card(doc, "perf")
    n = len(_perf_items(doc))
    assert ("is-empty" in c.classes) == (n == 0), f"is-empty with {n} items: {c.classes}"
    assert ("is-full" in c.classes) == (n >= 3), f"is-full with {n} items: {c.classes}"


@check
def perf_fixture_dates(doc, html):
    if not FIXTURE:
        raise Skip("only meaningful against the pinned build")
    dates = [i.attrs.get("data-date") for i in _perf_items(doc)]
    assert dates == ["2026-04-01", "2026-04-12", "2026-04-18", "2026-05-03"], dates


# ---------- What js/home.js depends on ----------

@check
def home_script_loaded(doc, html):
    srcs = [(n.attrs.get("src") or "").split("?")[0] for n in doc.find_all("script")]
    assert "/js/home.js" in srcs, f"home.js not loaded: {srcs}"
    assert (SITE_DIR / "js/home.js").is_file(), "js/home.js missing from the build"


@check
def assets_versioned(doc, html):
    # The stylesheet and script keep the same address between deploys, and GitHub Pages
    # lets browsers reuse them for 10 minutes; a per-build ?v= makes each deploy fetch
    # its own copy instead of drawing new HTML with the old CSS.
    css = [n.attrs.get("href") or "" for n in doc.find_all("link")
           if (n.attrs.get("href") or "").startswith("/css/main.css")]
    js = [n.attrs.get("src") or "" for n in doc.find_all("script")
          if (n.attrs.get("src") or "").startswith("/js/home.js")]
    assert css and js, f"stylesheet or script missing: {css} {js}"
    versions = set()
    for url in css + js:
        m = re.fullmatch(r"/(?:css/main\.css|js/home\.js)\?v=(\d+)", url)
        assert m, f"not versioned: {url}"
        versions.add(m.group(1))
    assert len(versions) == 1, f"stylesheet and script versions differ: {versions}"


@check
def js_hooks_present(doc, html):
    assert doc.find("select", id="interest") is not None, "select#interest missing"
    assert doc.find("input", id="name") is not None, "input#name missing"
    assert doc.find(id="contact") is not None, "#contact missing"
    c = _card(doc, "perf")
    assert c.find(cls="perf-list") is not None, ".perf-list missing"
    more = c.find("button", cls="perf-more")
    assert more is not None and "hidden" in more.attrs, "button.perf-more[hidden] missing"


@check
def no_empty_hrefs(doc, html):
    bad = [n.text()[:40] or n.attrs.get("aria-label") for n in doc.find_all("a") if not (n.attrs.get("href") or "").strip()]
    assert not bad, f"links with no href: {bad}"


ROOT_DATA = ROOT / "_data"
DATA_DIR = ROOT_DATA
SITE_DIR = ROOT / "_site"
BUILD_DATE = datetime.now(ZoneInfo("America/New_York")).date()
HIDE_PERF = False
FIXTURE = False


def _arg(argv, flag):
    if flag not in argv:
        return None
    i = argv.index(flag)
    if i + 1 >= len(argv):
        sys.exit(f"{flag} needs a value")
    return argv[i + 1]


def main(argv):
    global HIDE_PERF, FIXTURE, BUILD_DATE, DATA_DIR, SITE_DIR
    path = Path(argv[1])
    SITE_DIR = path.parent
    only = set(_arg(argv, "--only").split(",")) if "--only" in argv else None
    if only and only - CHECKS.keys():
        print(f"unknown checks: {sorted(only - CHECKS.keys())}")
        return 2
    HIDE_PERF = "--hide-perf" in argv
    FIXTURE = "--fixture" in argv
    if "--today" in argv:
        BUILD_DATE = date.fromisoformat(_arg(argv, "--today"))
    if "--data-dir" in argv:
        DATA_DIR = (ROOT / _arg(argv, "--data-dir")).resolve()
    html = path.read_text()
    doc = parse(html)
    ran = failed = skipped = 0
    for name, fn in CHECKS.items():
        if only and name not in only:
            continue
        ran += 1
        try:
            fn(doc, html)
            print(f"PASS {name}")
        except Skip as e:
            skipped += 1
            print(f"SKIP {name}: {e}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
        except Exception as e:  # a broken check must not hide the rest
            failed += 1
            print(f"ERROR {name}: {type(e).__name__}: {e}")
    print(f"{ran} checks, {failed} failed, {skipped} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
