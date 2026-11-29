"""Strip developer comments from the staged public site (run by pages.yml on the staged copy only).

Source files keep their comments and generator markers; the published artifact does not.
Licence notices are kept (comments containing "Licen", "OFL", "@license" or starting with "/*!").

Usage: python3 .github/scripts/publish_clean.py <staged-site-dir>
"""
import pathlib
import re
import sys

KEEP = re.compile(r"Licen[cs]e|OFL|@license|^/\*!", re.I)


def strip_css(s):
    return re.sub(r"/\*.*?\*/", lambda m: m.group(0) if KEEP.search(m.group(0)) else "", s, flags=re.S)


def strip_js(s):
    """Remove // and /* */ comments outside string/template literals (comment-safe for this site's code)."""
    out, i, n = [], 0, len(s)
    prev_sig = ""
    while i < n:
        c = s[i]
        if c in "'\"`":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1]); prev_sig = c; i = j + 1
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2); j = n if j < 0 else j + 2
            com = s[i:j]
            out.append(com if KEEP.search(com) else ""); i = j
        elif s.startswith("//", i) and prev_sig not in ")]" + "_$" and not prev_sig.isalnum():
            j = s.find("\n", i); j = n if j < 0 else j
            i = j
        elif c == "/" and (prev_sig == "" or prev_sig in "(,=:[!&|?{};+-*%<>~^"):
            j = i + 1; in_class = False
            while j < n and s[j] != "\n":
                if s[j] == "\\": j += 2; continue
                if s[j] == "[": in_class = True
                elif s[j] == "]": in_class = False
                elif s[j] == "/" and not in_class: break
                j += 1
            out.append(s[i:j + 1]); prev_sig = "/"; i = j + 1
        else:
            out.append(c)
            if not c.isspace(): prev_sig = c
            i += 1
    return "".join(out)


def strip_html(s):
    parts, pos = [], 0
    for m in re.finditer(r"(<script\b[^>]*>)(.*?)(</script>)|(<style\b[^>]*>)(.*?)(</style>)", s, re.S | re.I):
        parts.append(re.sub(r"<!--(?!\[if).*?-->", "", s[pos:m.start()], flags=re.S))
        if m.group(1):
            body = m.group(2) if "ld+json" in m.group(1) else strip_js(m.group(2))
            parts.append(m.group(1) + body + m.group(3))
        else:
            parts.append(m.group(4) + strip_css(m.group(5)) + m.group(6))
        pos = m.end()
    parts.append(re.sub(r"<!--(?!\[if).*?-->", "", s[pos:], flags=re.S))
    return "".join(parts)


def tidy(s):
    return re.sub(r"\n[ \t]*(?:\n[ \t]*)+\n", "\n\n", re.sub(r"[ \t]+\n", "\n", s))


def main():
    root = pathlib.Path(sys.argv[1])
    changed = 0
    for p in root.rglob("*"):
        if p.suffix not in (".html", ".css", ".js") or not p.is_file():
            continue
        s = p.read_text(encoding="utf-8")
        fn = {".html": strip_html, ".css": strip_css, ".js": strip_js}[p.suffix]
        new = tidy(fn(s))
        if new != s:
            p.write_text(new, encoding="utf-8"); changed += 1
    leftover = [str(p.relative_to(root)) for p in root.rglob("*.html") if re.search(r"<!--(?!\[if)", p.read_text(encoding="utf-8"))]
    if leftover:
        sys.exit("HTML comments remain in: " + ", ".join(leftover))
    print(f"Cleaned {changed} file(s).")


if __name__ == "__main__":
    main()
