"""Static regression checks for the Haarks Clinic site (Python standard library only).

    python3 scripts/site_check.py

Exits 1 on any failure; warnings are printed but do not fail. Checks:
  * generated metadata/JSON-LD/sitemap are fresh (build_site_meta.py --check)
  * internal links and #anchors resolve; every sitemap page is reachable from / within 3 clicks
  * one canonical per page matching data/site.json; unique titles and descriptions; no noindex
  * every JSON-LD block parses; offers match data/site.json and the visible prices
  * sitemap URLs == data/site.json pages == HTML pages on disk; robots.txt sanity
  * required content markers (prices, Founding Surgeon $299, 10 panel cards, privacy date)
  * HTML sanity: tag balance, duplicate ids, exactly one <h1>, no skipped heading levels, landmarks
  * drift report (warning) for the shared nav/footer markup across content pages
"""
import collections
import html
import json
import pathlib
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / 'data' / 'site.json').read_text(encoding='utf-8'))
B = SITE['baseUrl']
errors, warnings = [], []
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr',
        'path', 'circle', 'rect', 'line', 'polyline', 'polygon', 'ellipse', 'stop', 'use'}


def fail(msg):
    errors.append(msg)


def pages_on_disk():
    return sorted(str(p.relative_to(ROOT)) for p in ROOT.glob('**/*.html')
                  if not any(part.startswith('.') for part in p.relative_to(ROOT).parts))


def url_to_file(path):
    path = path.split('#')[0].split('?')[0] or '/'
    cand = [path.lstrip('/') + 'index.html'] if path.endswith('/') else [path.lstrip('/'), path.lstrip('/') + '.html',
                                                                         path.lstrip('/') + '/index.html']
    for c in cand:
        if (ROOT / c).is_file():
            return c
    return None


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.ids, self.headings, self.links, self.landmarks = [], collections.Counter(), [], [], set()
        self.problems = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids[a['id']] += 1
        if tag in ('header', 'nav', 'main', 'footer'):
            self.landmarks.add(tag)
        if re.fullmatch(r'h[1-6]', tag):
            self.headings.append(int(tag[1]))
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            i = len(self.stack) - 1 - self.stack[::-1].index(tag)
            self.problems.append(f'unclosed <{self.stack[-1]}> before </{tag}> near line {self.getpos()[0]}')
            del self.stack[i:]
        else:
            self.problems.append(f'stray </{tag}> near line {self.getpos()[0]}')


def main():
    disk = pages_on_disk()
    listed = {p['file']: p for p in SITE['pages']}
    if set(disk) != set(listed):
        fail(f'data/site.json pages differ from HTML files on disk: {sorted(set(disk) ^ set(listed))}')

    r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_site_meta.py'), '--check'],
                       capture_output=True, text=True)
    if r.returncode:
        fail(r.stdout.strip() or r.stderr.strip())

    parsed, sources, titles, descs = {}, {}, collections.Counter(), collections.Counter()
    for f in disk:
        src = (ROOT / f).read_text(encoding='utf-8')
        sources[f] = src
        p = Page()
        p.feed(src)
        parsed[f] = p
        for prob in p.problems[:3]:
            fail(f'{f}: {prob}')
        dup = [k for k, v in p.ids.items() if v > 1]
        if dup:
            fail(f'{f}: duplicate ids {dup}')
        if p.headings.count(1) != 1:
            fail(f'{f}: expected exactly one <h1>, found {p.headings.count(1)}')
        skips = [(a, b) for a, b in zip(p.headings, p.headings[1:]) if b > a + 1]
        if skips:
            fail(f'{f}: skipped heading levels {skips}')
        missing = {'header', 'nav', 'main', 'footer'} - p.landmarks
        if missing:
            fail(f'{f}: missing landmarks {sorted(missing)}')
        if 'noindex' in src.lower():
            fail(f'{f}: contains noindex')
        canon = re.findall(r'<link rel="canonical" href="([^"]+)"', src)
        if f in listed and canon != [B + listed[f]['path']]:
            fail(f'{f}: canonical {canon} != {B + listed[f]["path"]}')
        t = re.search(r'<title>(.*?)</title>', src, re.S)
        d = re.search(r'<meta name="description" content="([^"]*)"', src)
        titles[t.group(1) if t else None] += 1
        descs[d.group(1) if d else None] += 1
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S):
            try:
                json.loads(block)
            except ValueError as e:
                fail(f'{f}: JSON-LD does not parse ({e})')
    for k, v in list(titles.items()) + list(descs.items()):
        if k is None or v > 1:
            fail(f'missing or duplicate title/description: {k!r} x{v}')

    # Internal links, anchors and reachability.
    graph = {}
    for f, p in parsed.items():
        graph[f] = set()
        for href in p.links:
            if href.startswith(('mailto:', 'tel:', 'javascript:')):
                continue
            u = urlparse(href)
            if u.scheme and u.netloc not in ('www.haarksclinic.com', 'haarksclinic.com'):
                continue
            if not u.path and u.fragment:
                if u.fragment not in p.ids and u.fragment != 'top':
                    fail(f'{f}: missing anchor #{u.fragment}')
                continue
            base = '/' + f.rsplit('/', 1)[0] + '/' if '/' in f else '/'
            path = u.path if u.path.startswith('/') else base + u.path
            target = url_to_file(path)
            if not target:
                fail(f'{f}: broken link {href}')
                continue
            graph[f].add(target)
            if u.fragment and target in parsed and u.fragment not in parsed[target].ids:
                fail(f'{f}: missing anchor {href}')
    depth, frontier = {'index.html': 0}, ['index.html']
    while frontier:
        nxt = []
        for f in frontier:
            for t in graph.get(f, ()):
                if t not in depth:
                    depth[t] = depth[f] + 1
                    nxt.append(t)
        frontier = nxt
    far = sorted(f for f in listed if depth.get(f, 99) > 3)
    if far:
        fail(f'pages not reachable from / within 3 clicks: {far}')

    # Sitemap and robots.
    sm = (ROOT / 'sitemap.xml').read_text(encoding='utf-8')
    locs = re.findall(r'<loc>([^<]+)</loc>', sm)
    if sorted(locs) != sorted(B + p['path'] for p in SITE['pages']):
        fail('sitemap.xml URLs differ from data/site.json pages')
    robots = (ROOT / 'robots.txt').read_text(encoding='utf-8')
    if f'Sitemap: {B}/sitemap.xml' not in robots:
        fail('robots.txt has no Sitemap line')
    star = re.search(r'User-agent: \*\s*\n(.*?)(?:\n\s*\n|$)', robots, re.S)
    if star and re.search(r'^Disallow: /\s*$', star.group(1), re.M):
        fail('robots.txt blocks all crawlers')

    # Pricing: data/site.json == visible markup == JSON-LD offers.
    plans_page = sources['pricing/index.html']
    for plan in SITE['pricing']['plans']:
        want = f'data-monthly="${plan["monthly"]}" data-annual="${plan["annual"]}"'
        if want not in plans_page:
            fail(f'visible {plan["name"]} price markup on /pricing/ differs from data/site.json ({want})')
    if plans_page.count('data-monthly="') != 6:
        fail('unexpected number of priced elements on /pricing/')
    fd = SITE['pricing']['founding']
    founding_page = sources['founding-surgeon/index.html']
    if (f'<span class="hp-price">${fd["annual"].removesuffix(".00")}</span><span class="hp-period">/yr</span>' not in founding_page
            or 'class="hp-card hp-founder"' not in founding_page or 'data-monthly="' in founding_page):
        fail('visible Founding Surgeon price on /founding-surgeon/ differs from data/site.json')
    want_offers = sorted([(p['monthly'], 'MON') for p in SITE['pricing']['plans']]
                         + [(p['annual'], 'ANN') for p in SITE['pricing']['plans']] + [(fd['annual'], 'ANN')])
    for f in [p['file'] for p in SITE['pages'] if p.get('includeApp')]:
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', sources[f], re.S).group(1))
        app = next(n for n in ld['@graph'] if n['@type'] == 'SoftwareApplication')
        got = sorted((o['price'], o['priceSpecification']['referenceQuantity']['unitCode']) for o in app['offers'])
        if got != want_offers:
            fail(f'{f}: JSON-LD offers {got} != data/site.json {want_offers}')

    # Required content markers.
    panel = sources['advisory-panel/index.html']
    cards = len(re.findall(r'<(?:article|div) class="ap-card[ "]', panel))
    if cards != 10:
        fail(f'advisory panel should have 10 cards, found {cards}')
    if 'Last updated: 26 November 2026 · Effective: 26 November 2026' not in sources['privacy.html']:
        fail('privacy policy date marker missing')
    if 'Haarks International OPC Private Limited' not in sources['privacy.html']:
        fail('registered company name missing from privacy policy')

    # Shared nav/footer drift across content pages (warning only).
    def block(src, pat):
        m = re.search(pat, src, re.S)
        return re.sub(r'\s+', ' ', re.sub(r' aria-current="page"| class="nav-link active"', '', m.group(0))) if m else None
    for name, pat in (('nav', r'<nav class="nav-links".*?</nav>'), ('footer', r'<footer class="footer">.*?</footer>')):
        variants = collections.defaultdict(list)
        for f, src in sources.items():
            b = block(src, pat)
            if b:
                variants[b].append(f)
        if len(variants) > 1:
            groups = sorted(variants.values(), key=len, reverse=True)
            warnings.append(f'{name} markup differs across content pages: majority {len(groups[0])} pages; '
                            f'others: {[g for g in groups[1:]]}')

    print(f'Checked {len(disk)} pages, {len(locs)} sitemap URLs; max click depth {max(depth.values())}.')
    for w in warnings:
        print('WARN:', w)
    for e in errors:
        print('FAIL:', e)
    if errors:
        sys.exit(1)
    print('All checks passed.')


if __name__ == '__main__':
    main()
