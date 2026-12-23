# Player renders

Offline generator for the three player images in `public/assets/`. Nothing here ships to the
browser and the site gains no dependency: only the WebP output is published.

| Output (per role) | Content |
|---|---|
| `*-hero.webp` | Neutral grey uniform, lit and shaded, transparent background |
| `*-mask.webp` | R jersey, G helmet, B pants |
| `*-detail.webp` | R collar trim, G facemask, B socks |
| `*-chart.webp` | Lossless design coordinates: R,G position; B zone (`CHART` in `src/uniformDesign.js`) |

`src/retroPortraits.js` tints these per team and paints the chest name, 26 and stripes.

## Rebuild

1. Python 3.13 with `bpy` 5.3.1, `numpy`, `scikit-image` and `pillow`.
2. Unpack the `anny` 0.6.2 wheel (PyPI) and set `MH` to its `anny/data/mpfb2` folder. Only the
   MakeHuman data there is used; it is CC0 1.0 (`LICENSE.md` in that folder).
3. In a scratch folder:

```
python player.py qb f-qb 1 64 all fine
python player.py runner f-runner 1 64 all fine
python player.py defender f-defender 1 48 all fine
python pack.py <output folder>
```

Each role takes about two minutes on four cores. Drop `fine` and use `.7 20` for a quick preview.
Cloth simulation means a rebuild can differ by a few pixels, so commit all four files of a role together. `pack.py <folder> defender` packs one role.

`body.py` loads and poses the body. `player.py` models the pads, jersey cloth, pants, helmet,
cage, gloves, cleats and football, then renders. The gear is original geometry written in code.
