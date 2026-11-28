# Build scripts

| Script | Produces | Runs |
|---|---|---|
| `build_hero.py` | `assets/hero.webp`, `assets/hero.gif` (3D particle globe, rendered in software) | manually, when you want to change the hero. `pip install -r scripts/requirements.txt` |
| `build_assets.py` | typing strip, terminal, project panels, headers, chips, footer (SVG) | manually, when content changes |
| `build_live.py` | `assets/generated/*` (stats, activity terrain, snake, data.json) | automatically every day by `.github/workflows/update-profile.yml` |

Resources downloaded at build time (not committed): JetBrains Mono (OFL) and Natural Earth land polygons (public domain).
Edit the copy in `build_hero.py` / `build_assets.py`, rerun, commit the regenerated files.
