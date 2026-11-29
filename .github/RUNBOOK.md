# Haarks Clinic website — release & recovery runbook

Static HTML site in `HaarksClinic/haarksclinic-site`, served by **GitHub Pages** behind **Cloudflare** at https://www.haarksclinic.com (`haarksclinic.com` 301-redirects to www).

## Release
1. Branch from `main`, change, open a PR. The **Quality gates** check runs: `release_gate.py` (pricing, legal markers, advisory panel, exposure, size budgets) and `visual_diff.mjs` (base vs head screenshots). Download the `visual-diff` artifact for any failure.
2. Merge the PR. The **Deploy to GitHub Pages** workflow (`pages.yml`) publishes the merged commit; the Pages deployment is identified by that commit SHA.
3. If the deploy step fails with *"Fetching artifact metadata failed"* / *"No artifacts named github-pages"*, it is a transient GitHub error: re-run the same run (`gh run rerun <run-id>`).
4. Verify live pages (see "Checking live" below).

The daily **Update surgical evidence** workflow commits `intelligence/evidence.json` and dispatches the Pages deploy itself.

## Roll back
Revert the merge commit in a PR (`gh pr revert <number>` or `git revert -m 1 <merge-sha>`), merge it, and let Pages redeploy. Do not force-push `main`. Every deployed state corresponds to a commit on `main`, so any earlier state can be restored this way.

## Checking live
- Browsers may keep a page for up to **10 minutes** (`Cache-Control: max-age=600` from GitHub Pages). Cloudflare does not cache the HTML (`cf-cache-status: DYNAMIC`), but it does cache `.css` for up to 10 minutes. Stylesheet links therefore carry a content hash (`?v=…`) so new HTML never pairs with old CSS: after editing any local `.css` or `.js`, run `python3 scripts/version_assets.py` (the "Quality gates" PR check fails if a stamp is stale).
- Cloudflare **Email Obfuscation** rewrites email addresses in served HTML (`/cdn-cgi/l/email-protection`), so live HTML is never byte-identical to the repo; compare after decoding.
- `haarksclinic-site.vercel.app` is a separate copy built from `main` by an existing Vercel integration. It is not on the domain; its pages declare www canonicals.

## Accounts
The machine's active `gh` account belongs to another project. Use the HaarksClinic account per command only:
`GH_TOKEN=$(gh auth token --user HaarksClinic) gh ...`. Do not run `gh auth switch`.

## Refreshing size budgets
After an intentional change in page weight: `python3 .github/scripts/release_gate.py --measure`, then update `.github/perf-budgets.json` (measured + ~15%).

## Site structure (multi-page)
Home `/` is a gateway; content lives on dedicated pages: `/features/`, `/how-it-works/`, `/privacy-security/`, `/pricing/` (three plans + billing selector), `/founding-surgeon/` ($299/yr card + More Information panel), `/faq/`, `/contact/`, plus `/about/`, `/advisory-panel/`, `/download`, `/specialties/`, `/use-cases/`, `/intelligence/`, `/resources/`, `/hospitals`, `/hospital-network/` and the legal pages. Pages built from the home template share `/site.css` and `/site.js` (stamped `?v=` by `scripts/version_assets.py`). Adding a page: create it, add it to `data/site.json`, run `python3 scripts/build_site_meta.py` and `python3 scripts/version_assets.py`, add it to `REQUIRED` in `release_gate.py` and to `TARGETS` in `visual_diff.mjs` if it should be protected.

## Navigation
Header dropdowns and the footer menu on all pages are generated from `data/navigation.json` by `python3 scripts/build_nav.py` (marker blocks `NAV`/`FOOTNAV` in HTML, `NAV` in site.css, content.css, legal.css and the inline styles of hospitals.html and download.html). Edit the JSON, run the script, then `python3 scripts/version_assets.py`. The Quality gates check fails if blocks are stale.

## Published artifact
pages.yml stages the site without `.github/`, `scripts/`, `data/`, `*.py`, `.gitignore` and `vercel.json`, then runs `.github/scripts/publish_clean.py`, which strips HTML/CSS/JS developer comments and generator markers from the staged copy (licence notices kept). Source files keep their comments and markers.

