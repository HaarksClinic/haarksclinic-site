"""Render the advisory panel cards in advisory-panel/index.html from advisory-panel/panel.json.

panel.json is the single source of truth (also intended for future app use).
Run from the repo root after editing it:  python3 scripts/build_advisory_panel.py
Only the block between the PANEL:START / PANEL:END markers is rewritten.
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "advisory-panel" / "panel.json"
PAGE = ROOT / "advisory-panel" / "index.html"
START, END = "<!-- PANEL:START (generated from panel.json) -->", "<!-- PANEL:END -->"

AVATAR = ('<svg class="ap-avatar" viewBox="0 0 120 120" aria-hidden="true">'
          '<circle cx="60" cy="46" r="22"/><path d="M18 112c4-24 22-38 42-38s38 14 42 38z"/></svg>')


def esc(value):
    return html.escape(value, quote=True)


def member_card(m):
    if m.get("photo"):
        photo = ('<picture>'
                 f'<source srcset="{esc(m["photo"])}" type="image/webp">'
                 f'<img src="{esc(m["photoFallback"])}" alt="{esc(m["name"])}" width="640" height="800" loading="lazy" decoding="async">'
                 '</picture>')
    else:
        photo = AVATAR
    location = ", ".join(x for x in (m["city"], m["region"], m["country"]) if x)
    rows = [("Designation", m["designation"]), ("Department", m["department"]),
            ("Institution", m["institution"]), ("Location", location)]
    dl = "".join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k, v in rows)
    return (f'      <article class="ap-card" id="{esc(m["id"])}">\n'
            f'        <div class="ap-photo">{photo}</div>\n'
            f'        <div class="ap-body">\n'
            f'          <h3 class="ap-name">{esc(m["name"])}</h3>\n'
            f'          <p class="ap-qual">{esc(m["qualifications"])}</p>\n'
            f'          <dl class="ap-meta">{dl}</dl>\n'
            f'        </div>\n'
            f'      </article>\n')


def open_card():
    return ('      <div class="ap-card ap-open" aria-hidden="true">\n'
            f'        <div class="ap-photo">{AVATAR}</div>\n'
            '        <div class="ap-body"><p class="ap-open-label">Future panel member</p></div>\n'
            '      </div>\n')


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    members = data["members"]
    slots = max(data.get("slots", 0), len(members))
    block = "".join(member_card(m) for m in members) + open_card() * (slots - len(members))
    page = PAGE.read_text(encoding="utf-8")
    i, j = page.index(START) + len(START), page.index(END)
    PAGE.write_text(page[:i] + "\n" + block + "      " + page[j:], encoding="utf-8")


if __name__ == "__main__":
    main()
