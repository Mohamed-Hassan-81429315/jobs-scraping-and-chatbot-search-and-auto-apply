#!/usr/bin/env python3
"""
New logo: navy rounded tile, white "A", green dot  (replaces the old gradient bracket mark).

Changes, from the project root:
  jobs-frontend/components/Logo.js   LogoMark now draws the whole tile (default 36px)
  jobs-frontend/app/icon.svg         favicon / structured-data logo
  jobs-frontend/app/globals.css      small override so the old gradient tile behind it disappears
  jobs-frontend/app/opengraph-image.js   share-image logo (only if it still has the original markup)

Your brand name (lib/brand.js) and layout.js are NOT touched.
Run:  python3 install_logo.py        Backups: <name>.prepatch (created once, never overwritten)
"""
import pathlib
import re
import shutil
import sys

FRONT = pathlib.Path("jobs-frontend")
if not (FRONT / "app").exists():
    sys.exit("Run this from the project root (the folder that contains jobs-frontend).")

LOGO_JS = r"""export function LogoMark({ size = 36 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect width="40" height="40" rx="9" fill="#112a46" />
      <rect x=".5" y=".5" width="39" height="39" rx="8.5" stroke="#ffffff" strokeOpacity=".1" />
      <path d="M12 30L20 11.5L28 30" stroke="#ffffff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="20" cy="24" r="3.4" fill="#1fe0a0" />
    </svg>
  );
}

export default LogoMark;
"""
ICON_SVG = r"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
  <rect width="40" height="40" rx="9" fill="#112a46"/>
  <path d="M12 30L20 11.5L28 30" fill="none" stroke="#ffffff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="20" cy="24" r="3.4" fill="#1fe0a0"/>
</svg>
"""
CSS_MARK = "/* applyra logo */"
CSS = r"""

/* applyra logo */
.brand .brand-mark,
.brand-mark {
  width: 36px !important;
  height: 36px !important;
  padding: 0 !important;
  border: 0 !important;
  border-radius: 0 !important;
  background: none !important;
  box-shadow: none !important;
  display: grid;
  place-items: center;
  color: inherit;
}
.brand-mark svg { display: block; width: 36px; height: 36px; }
"""

OG_TILE = r"""<svg width="128" height="128" viewBox="0 0 40 40" fill="none">
          <rect width="40" height="40" rx="9" fill="#112a46" />
          <path d="M12 30L20 11.5L28 30" stroke="#ffffff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="20" cy="24" r="3.4" fill="#1fe0a0" />
        </svg>"""


def backup(path):
    bak = path.with_name(path.name + ".prepatch")
    if path.exists() and not bak.exists():
        shutil.copy2(path, bak)
        print(f"backup  {bak}")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    backup(path)
    path.write_text(content, encoding="utf-8")
    print(f"write   {path}")


write(FRONT / "components" / "Logo.js", LOGO_JS)
write(FRONT / "app" / "icon.svg", ICON_SVG)

css = FRONT / "app" / "globals.css"
if css.exists():
    text = css.read_text(encoding="utf-8")
    if CSS_MARK not in text:
        backup(css)
        css.write_text(text.rstrip() + "\n" + CSS, encoding="utf-8")
        print(f"patch   {css} (+ logo override)")
    else:
        print(f"skip    {css} (already patched)")
else:
    print("warn    jobs-frontend/app/globals.css not found: add the .brand-mark override by hand")

og = FRONT / "app" / "opengraph-image.js"
if og.exists():
    src = og.read_text(encoding="utf-8")
    pattern = re.compile(r"<div\s+style=\{\{[^}]*borderRadius:\s*34[^}]*\}\}\s*>\s*<svg[\s\S]*?</svg>\s*</div>")
    if pattern.search(src):
        backup(og)
        og.write_text(pattern.sub(lambda m: OG_TILE, src, count=1), encoding="utf-8")
        print(f"patch   {og}")
    else:
        print("skip    opengraph-image.js (logo markup differs from the original; left unchanged)")

print("\nDone. Restart the dev server (cd jobs-frontend && npm run dev) and hard-refresh (Ctrl+Shift+R).")
print("If the browser tab still shows the old icon, clear the site's cache: favicons are cached hard.")
