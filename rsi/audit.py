"""RSI audit: static checks for one portfolio page. Usage: python rsi/audit.py v4/index.html [--links] [--json]

Each check is a function registered with @check(id, weight). It yields human-readable
findings; no findings means the check passes. Score = 100 - sum(weight of failed checks).
The "Sharpen" step of an RSI cycle adds a new @check here.
"""
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

CHECKS = []
VOID = {"meta", "link", "img", "input", "br", "hr", "source", "area", "base", "col", "embed", "track", "wbr"}


def check(cid, weight):
    def deco(fn):
        CHECKS.append((cid, weight, fn))
        return fn
    return deco


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = pathlib.Path(path)
        self.html = self.path.read_text(encoding="utf-8")
        self.tags = []          # (tag, attrs dict, line)
        self.text = {}          # index of tag -> text directly inside it
        self._stack = []
        self.css = ""
        self.js = ""
        self.jsonld = []
        self._raw = None
        self.feed(self.html)

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        self.tags.append((tag, a, self.getpos()[0]))
        idx = len(self.tags) - 1
        if tag not in VOID:
            self._stack.append(idx)
        if tag == "style":
            self._raw = "css"
        elif tag == "script":
            self._raw = "jsonld" if a.get("type") == "application/ld+json" else "js"

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self._raw = None
        for i in range(len(self._stack) - 1, -1, -1):
            if self.tags[self._stack[i]][0] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        if self._raw == "css":
            self.css += data
        elif self._raw == "js":
            self.js += data
        elif self._raw == "jsonld":
            self.jsonld.append(data)
        elif data.strip():
            for idx in self._stack:
                self.text[idx] = self.text.get(idx, "") + data

    def all(self, tag):
        return [(i, a, ln) for i, (t, a, ln) in enumerate(self.tags) if t == tag]

    def meta(self, key):
        for _, a, _ in self.all("meta"):
            if a.get("name") == key or a.get("property") == key:
                return a.get("content", "")
        return None

    def local(self, ref):
        ref = urllib.parse.unquote(ref.split("#")[0].split("?")[0])
        target = (self.path.parent / ref).resolve()
        return target / "index.html" if target.is_dir() else target


def is_external(ref):
    return bool(re.match(r"^(https?:)?//|^(mailto|tel|data|javascript):", ref))


# ---------------- document & metadata ----------------
@check("lang", 3)
def _(p):
    if not p.all("html") or not p.all("html")[0][1].get("lang"):
        yield "<html> has no lang attribute"


@check("title", 3)
def _(p):
    m = re.search(r"<title>(.*?)</title>", p.html, re.S)
    n = len(m.group(1).strip()) if m else 0
    if not 10 <= n <= 65:
        yield f"title length is {n}, want 10-65 characters"


@check("meta-description", 4)
def _(p):
    d = p.meta("description")
    if d is None:
        yield "no meta description"
    elif not 70 <= len(d) <= 165:
        yield f"meta description is {len(d)} characters, want 70-165"
    v = re.search(r"(?:^|/)(v\d+)/", p.path.as_posix())
    stale = re.search(r"[Vv]ersion (\d+)", d or "")
    if v and stale and "v" + stale.group(1) != v.group(1):
        yield f"meta description says 'Version {stale.group(1)}' but the page is {v.group(1)}"


@check("social-cards", 4)
def _(p):
    for key in ("og:title", "og:description", "og:image", "og:type", "og:url", "twitter:card"):
        if not p.meta(key):
            yield f"missing {key}"
    img = p.meta("og:image")
    if img and not img.startswith("https://"):
        yield "og:image must be an absolute https URL"


@check("canonical", 2)
def _(p):
    if not any(a.get("rel") == "canonical" for _, a, _ in p.all("link")):
        yield "no <link rel=canonical>"


@check("structured-data", 3)
def _(p):
    ok = False
    for block in p.jsonld:
        try:
            data = json.loads(block)
        except ValueError:
            yield "JSON-LD block does not parse"
            continue
        if data.get("@type") == "Person" and data.get("name"):
            ok = True
    if not ok:
        yield "no schema.org Person JSON-LD"


@check("theme-color", 1)
def _(p):
    if not p.meta("theme-color"):
        yield "no theme-color meta"


# ---------------- structure & accessibility ----------------
@check("single-h1", 3)
def _(p):
    n = len(p.all("h1"))
    if n != 1:
        yield f"{n} <h1> elements, want exactly 1"


@check("heading-order", 3)
def _(p):
    prev = 0
    for tag, _, ln in p.tags:
        if re.fullmatch(r"h[1-6]", tag):
            lvl = int(tag[1])
            if prev and lvl > prev + 1:
                yield f"line {ln}: <{tag}> follows <h{prev}> (skipped a level)"
            prev = lvl


@check("landmarks", 3)
def _(p):
    for tag in ("main", "nav", "footer"):
        if not p.all(tag):
            yield f"no <{tag}> landmark"


@check("skip-link", 2)
def _(p):
    ids = {a.get("id") for _, a, _ in p.tags}
    for tag, a, _ in p.tags:
        if tag == "a":
            href = a.get("href", "")
            if not (href.startswith("#") and href[1:] in ids and "skip" in a.get("class", "")):
                yield "first link is not a skip link to the main content"
            return


@check("img-alt", 4)
def _(p):
    for _, a, ln in p.all("img"):
        if "alt" not in a:
            yield f"line {ln}: <img> without alt"


@check("img-dimensions", 3)
def _(p):
    for _, a, ln in p.all("img"):
        if not (a.get("width") and a.get("height")):
            yield f"line {ln}: <img> without width/height (layout shift)"


@check("accessible-names", 4)
def _(p):
    for i, (tag, a, ln) in enumerate(p.tags):
        if tag in ("a", "button") and not p.text.get(i, "").strip() and not a.get("aria-label") and not a.get("title"):
            yield f"line {ln}: <{tag}> has no text and no aria-label"
        if tag in ("input", "textarea", "select") and a.get("type") != "hidden":
            labelled = a.get("aria-label") or any(l.get("for") == a.get("id") for _, l, _ in p.all("label") if a.get("id"))
            if not labelled:
                yield f"line {ln}: <{tag}> has no label"


@check("duplicate-ids", 4)
def _(p):
    seen = {}
    for _, a, ln in p.tags:
        if a.get("id"):
            if a["id"] in seen:
                yield f"line {ln}: id '{a['id']}' already used on line {seen[a['id']]}"
            seen[a["id"]] = ln


@check("reduced-motion", 3)
def _(p):
    if "prefers-reduced-motion" not in p.css:
        yield "CSS never checks prefers-reduced-motion"
    if re.search(r"requestAnimationFrame|autoplay", p.js + p.html) and "prefers-reduced-motion" not in p.js:
        yield "scripted motion never checks prefers-reduced-motion"


@check("focus-styles", 3)
def _(p):
    if ":focus-visible" not in p.css:
        yield "no :focus-visible styles"
    if re.search(r"outline:\s*(none|0)", p.css) and len(re.findall(r":focus-visible", p.css)) < 2:
        yield "outline is removed but only one :focus-visible rule replaces it"


def _luminance(hex_colour):
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


@check("palette-contrast", 5)
def _(p):
    """Text tokens must reach 4.5:1 on the page and card backgrounds (found by the rendered pass, cycle 2)."""
    tokens = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{3,6})\s*;", p.css))
    text = [t for t in ("ink", "ink-strong", "muted", "text", "text-muted", "orange-ink") if t in tokens]
    grounds = [t for t in ("bg", "card", "primary") if t in tokens]
    for t in text:
        for g in grounds:
            a, b = _luminance(tokens[t]), _luminance(tokens[g])
            ratio = (max(a, b) + 0.05) / (min(a, b) + 0.05)
            if ratio < 4.5:
                yield f"--{t} {tokens[t]} on --{g} {tokens[g]} is {ratio:.2f}:1, want 4.5:1"


# ---------------- links & assets ----------------
@check("link-safety", 4)
def _(p):
    for _, a, ln in p.all("a"):
        if a.get("target") == "_blank" and "noopener" not in a.get("rel", ""):
            yield f"line {ln}: target=_blank without rel=noopener"


@check("anchors-resolve", 4)
def _(p):
    ids = {a.get("id") for _, a, _ in p.tags}
    for _, a, ln in p.all("a"):
        href = a.get("href", "")
        if href.startswith("#") and len(href) > 1 and href[1:] not in ids:
            yield f"line {ln}: {href} points at no element"


@check("local-files-exist", 5)
def _(p):
    for tag, a, ln in p.tags:
        for attr in ("src", "href", "poster"):
            ref = a.get(attr, "")
            if ref and not ref.startswith("#") and not is_external(ref) and not p.local(ref).exists():
                yield f"line {ln}: {attr}={ref} does not exist"


@check("asset-weight", 3)
def _(p):
    limits = {"img": 200_000, "video": 1_500_000, "source": 1_500_000, "link": 60_000}
    for tag, a, ln in p.tags:
        if tag == "link" and "icon" not in a.get("rel", ""):
            continue
        for attr in ("src", "href", "poster"):
            ref = a.get(attr, "")
            if ref and tag in limits and not is_external(ref) and not ref.startswith("#"):
                f = p.local(ref)
                cap = 200_000 if attr == "poster" else limits[tag]
                if f.exists() and f.stat().st_size > cap:
                    yield f"line {ln}: {ref} is {f.stat().st_size // 1000} KB (limit {cap // 1000} KB)"


@check("video-attrs", 3)
def _(p):
    for _, a, ln in p.all("video"):
        if "autoplay" in a:
            for need in ("muted", "playsinline", "poster"):
                if need not in a:
                    yield f"line {ln}: autoplay video without {need}"


@check("cdn-pinned", 2)
def _(p):
    for tag, a, ln in p.tags:
        ref = a.get("src") or a.get("href") or ""
        if tag in ("script", "link") and re.match(r"https://(cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net)", ref) and not re.search(r"\d+\.\d+\.\d+", ref):
            yield f"line {ln}: CDN resource without a pinned version"


@check("placeholders", 4)
def _(p):
    for pat in (r"YOUR_[A-Z_]+", r"lorem ipsum", r"via\.placeholder\.com", r"\bTODO\b", r"example\.com"):
        m = re.search(pat, p.html, re.I)
        if m:
            yield f"placeholder text left in page: {m.group(0)}"


@check("external-links", 4)
def _(p):
    if "--links" not in sys.argv:
        return
    urls = sorted({a.get("href") for _, a, _ in p.all("a") if a.get("href", "").startswith("http")})
    for u in urls:
        try:
            req = urllib.request.Request(u, method="GET", headers={"User-Agent": "Mozilla/5.0 (rsi-audit)"})
            with urllib.request.urlopen(req, timeout=15) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:  # network errors are findings, not crashes
            yield f"{u} -> {type(e).__name__}"
            continue
        # 403/429/999 are bot walls (LinkedIn, Medium), not dead links
        if code >= 400 and code not in (403, 429, 999):
            yield f"{u} -> HTTP {code}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    page = Page(args[0])
    results, score = [], 100
    for cid, weight, fn in CHECKS:
        findings = list(fn(page))
        if findings:
            score -= weight
        results.append({"check": cid, "weight": weight, "findings": findings})
    report = {"page": args[0], "score": max(score, 0), "checks": len(CHECKS),
              "failed": sum(1 for r in results if r["findings"]), "results": results}
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
        return
    print(f"{args[0]}: score {report['score']}/100, {report['failed']} of {report['checks']} checks failing")
    for r in results:
        for f in r["findings"]:
            print(f"  [{r['check']} -{r['weight']}] {f}")


if __name__ == "__main__":
    main()
