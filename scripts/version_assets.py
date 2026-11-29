"""Stamp local stylesheet and script references with a content hash (?v=...) so HTML, CSS and JS update together.

Cloudflare caches .css/.js for up to the origin max-age (600 s) while HTML is served fresh, so without
versioned URLs a deploy can briefly pair new HTML with old CSS or JS.

Run from the repo root after editing any local .css/.js file: python3 scripts/version_assets.py
Check only (used in CI, exits 1 if a stamp is stale):     python3 scripts/version_assets.py --check
"""
import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = re.compile(r'((?:href|src)=")([^"?#]+\.(?:css|js))(\?v=[0-9a-f]+)?(")')


def tracked_html():
    out = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / p for p in out.stdout.split()]


def resolve(page, ref):
    if ref.startswith(("http://", "https://", "//")):
        return None
    path = ROOT / ref.lstrip("/") if ref.startswith("/") else page.parent / ref
    return path if path.is_file() else None


def digest(path, cache={}):
    if path not in cache:
        cache[path] = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
    return cache[path]


def main():
    check = "--check" in sys.argv
    stale = []
    for page in tracked_html():
        text = page.read_text(encoding="utf-8")

        def stamp(m):
            target = resolve(page, m.group(2))
            if target is None:
                return m.group(0)
            want = f"?v={digest(target)}"
            if m.group(3) != want:
                stale.append(f"{page.relative_to(ROOT)}: {m.group(2)}")
            return f"{m.group(1)}{m.group(2)}{want}{m.group(4)}"

        new = REF.sub(stamp, text)
        if new != text and not check:
            page.write_text(new, encoding="utf-8")
    if check and stale:
        print("Stale stylesheet versions (run python3 scripts/version_assets.py):")
        print("\n".join(f"  - {s}" for s in stale))
        sys.exit(1)
    print(("Stylesheet versions up to date." if check else f"Stamped {len(stale)} stylesheet reference(s)."))


if __name__ == "__main__":
    main()
