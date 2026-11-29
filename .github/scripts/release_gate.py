"""Release gate: business invariants, exposure and size budgets for the static site.

Stdlib only. Run from the repo root:  python3 .github/scripts/release_gate.py [ROOT]
       Print current sizes (to refresh budgets):  python3 .github/scripts/release_gate.py --measure
Links, canonicals, JSON-LD and sitemap are checked by scripts/site_check.py, not here.
"""
import json, re, subprocess, sys, pathlib, html as H

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = pathlib.Path(args[0] if args else ".").resolve()
MEASURE = "--measure" in sys.argv
errors = []
def fail(msg): errors.append(msg)
def read(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.is_file() else None
def text(s): return " ".join(H.unescape(re.sub(r"<[^>]+>", " ", s)).split())

# Published files = tracked files minus .github (pages.yml uploads the repo root).
try:
    tracked = subprocess.run(["gi" + "t", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.split()
except Exception:
    tracked = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
published = [f for f in tracked if not f.startswith(".github/")]
pages = [f for f in published if f.endswith(".html")]

# 1. Required pages
REQUIRED = ["index.html", "features/index.html", "how-it-works/index.html", "privacy-security/index.html",
            "pricing/index.html", "founding-surgeon/index.html", "faq/index.html", "contact/index.html",
            "privacy.html", "terms.html", "account-deletion.html", "disclaimer.html", "advisory-panel/index.html"]
for p in REQUIRED:
    s = read(p)
    if not s or len(text(s)) < 200:
        fail(f"required page missing or empty: {p}")

# 2. Legal and company markers
priv = read("privacy.html") or ""
if "Last updated: 26 November 2026" not in priv:
    fail("privacy.html: 'Last updated: 26 November 2026' not found")
for p in pages:
    s = read(p) or ""
    if "Pvt Ltd" in s:
        fail(f"{p}: outdated company name 'Pvt Ltd'")
for p in ["privacy.html", "terms.html", "account-deletion.html"]:
    if "Haarks International OPC Private Limited" not in (read(p) or ""):
        fail(f"{p}: registered company name missing")

# 3. Pricing invariants (/pricing/ and /founding-surgeon/)
idx = read("pricing/index.html") or ""
pairs = set()
for tag in re.findall(r"<[^>]*data-monthly=[^>]*>", idx):
    m, a = re.search(r'data-monthly="([^"]*)"', tag), re.search(r'data-annual="([^"]*)"', tag)
    if m and a and m.group(1).startswith("$"):
        pairs.add((m.group(1), a.group(1)))
for want in [("$19.00", "$190.00"), ("$39.00", "$390.00"), ("$59.00", "$590.00")]:
    if want not in pairs:
        fail(f"pricing/index.html: plan price pair {want[0]}/{want[1]} missing")
fsp = read("founding-surgeon/index.html") or ""
fs = re.search(r'<article[^>]*hp-founder[^>]*>(.*?)</article>', fsp, re.S)
if not fs:
    fail("founding-surgeon/index.html: Founding Surgeon card missing")
else:
    card = fs.group(1)
    if "$299" not in card or "/yr" not in card:
        fail("founding-surgeon/index.html: Founding Surgeon must show $299 /yr")
    if "data-monthly" in card or "data-annual" in card:
        fail("founding-surgeon/index.html: Founding Surgeon price must not be controlled by the billing selector")
for p in pages:
    s_ = read(p) or ""
    if "$99/" in s_ or ">$99<" in s_:
        fail(f"{p}: stale $99 Founding Surgeon price")
for p in ["index.html", "features/index.html", "how-it-works/index.html", "privacy-security/index.html", "faq/index.html"]:
    for claim in ["Google Drive", "transient"]:
        if claim in (read(p) or ""):
            fail(f"{p}: withdrawn storage claim present: {claim!r}")

# 4. Advisory panel invariants
ap = read("advisory-panel/index.html") or ""
cards = re.findall(r'class="ap-card(?:\s[^"]*)?"', ap)
if len(cards) != 10:
    fail(f"advisory-panel: expected 10 cards, found {len(cards)}")
apt = text(ap)
PROFILES = [
    ["Dr. Inchara J. P.", "MBBS", "Second-Year OBG Resident", "Obstetrics & Gynaecology", "SNMC Medical College", "Bagalkot, Karnataka, India"],
    ["Dr. Nagabhshan B.", "MBBS, MD (Pulmonology)", "Assistant Professor", "Pulmonology", "Rajiv Gandhi Institute of Chest Diseases", "Bangalore, Karnataka, India"],
]
for prof in PROFILES:
    for field in prof:
        if field not in apt:
            fail(f"advisory-panel: expected profile text missing: {field!r}")
try:
    data = json.loads(read("advisory-panel/panel.json") or "{}")
    names = [m.get("name") for m in data.get("members", [])]
    if names[:2] != [p[0] for p in PROFILES]:
        fail(f"advisory-panel/panel.json: unexpected members {names[:2]}")
except ValueError:
    fail("advisory-panel/panel.json: invalid JSON")

# 5. Exposure: forbidden published files
FORBIDDEN = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|id_rsa.*|\.vercel/.*|.*\.sqlite3?|.*\.log)$")
for f in published:
    if FORBIDDEN.search(f):
        fail(f"forbidden file would be published: {f}")

# 6. Encoding, language, asset resolution, mixed content
ASSET = re.compile(r'\b(src|srcset|poster)="([^"]+)"|<link[^>]+href="([^"]+)"', re.I)
def resolve(page, ref):
    ref = ref.split("#")[0].split("?")[0]
    if not ref:
        return True
    base = ROOT / (ref.lstrip("/") if ref.startswith("/") else str(pathlib.Path(page).parent / ref))
    return base.is_file() or (base / "index.html").is_file() or base.with_suffix(".html").is_file()
for p in pages:
    s = read(p) or ""
    if not re.search(r'<meta\s+charset="?utf-8"?', s, re.I):
        fail(f"{p}: missing <meta charset=utf-8>")
    if not re.search(r'<html[^>]*\slang="[a-z]{2}', s, re.I):
        fail(f"{p}: missing <html lang>")
    for m in ASSET.finditer(s):
        refs = re.split(r",\s+", m.group(2)) if (m.group(1) or "").lower() == "srcset" else [m.group(2) or m.group(3)]
        for ref in refs:
            ref = ref.strip().split(" ")[0]
            if ref.startswith("http://"):
                fail(f"{p}: insecure (http) resource {ref}")
            elif ref and not re.match(r"(https?:)?//|data:|mailto:|tel:|#|javascript:", ref) and "${" not in ref and "'" not in ref and "+" not in ref:
                if not resolve(p, ref):
                    fail(f"{p}: missing local asset {ref}")

# 7. Size budgets
def weight(page):
    s = read(page) or ""
    eager = lazy = len(s.encode())
    reqs_local, reqs_3p = 1, set()
    seen = set()
    for m in re.finditer(r'<(img|script|link|source)\b[^>]*>', s, re.I):
        tag = m.group(0)
        refs = re.findall(r'(?:src|href)="([^"]+)"', tag) + [r.strip().split(" ")[0] for r in re.findall(r'srcset="([^"]+)"', tag) for r in r.split(",")][:1]
        is_lazy = 'loading="lazy"' in tag
        for ref in refs:
            if re.match(r"https?://|//", ref):
                if m.group(1).lower() in ("script", "img") or "stylesheet" in tag:
                    reqs_3p.add(ref)
                continue
            if m.group(1).lower() == "link" and not re.search(r'rel="(stylesheet|icon|preload|apple-touch-icon)"', tag):
                continue
            ref = ref.split("?")[0].split("#")[0]
            f = ROOT / (ref.lstrip("/") if ref.startswith("/") else str(pathlib.Path(page).parent / ref))
            if f.is_file() and f not in seen:
                seen.add(f)
                n = f.stat().st_size
                if is_lazy: lazy += n
                else: eager += n
                reqs_local += 1
    return {"eager_bytes": eager, "total_bytes": lazy + (eager - len(s.encode())), "requests": reqs_local + len(reqs_3p), "third_party": len(reqs_3p)}
measured = {p: weight(p) for p in REQUIRED}
if MEASURE:
    print(json.dumps(measured, indent=2)); sys.exit(0)
budgets = json.loads((ROOT / ".github/perf-budgets.json").read_text()).get("pages", {})
for p, lim in budgets.items():
    got = measured.get(p) or weight(p)
    for k, v in lim.items():
        if got.get(k, 0) > v:
            fail(f"budget exceeded: {p} {k} = {got[k]} > {v}")

if errors:
    print("RELEASE GATE FAILED:")
    for e in errors: print("  -", e)
    sys.exit(1)
print(f"Release gate passed: {len(pages)} pages, {len(published)} published files, budgets OK.")
