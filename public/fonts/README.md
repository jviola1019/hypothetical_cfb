# Self-hosted fonts

| File | Family / face | Licence | Upstream |
|---|---|---|---|
| `barlow-condensed-{400,600,700,800,900}.woff2`, `barlow-condensed-{700,900}-italic.woff2` | Barlow Condensed | SIL OFL 1.1 (`OFL-BarlowCondensed.txt`), no Reserved Font Name | https://github.com/jpt/barlow via Google Fonts `v13` |
| `roboto-condensed-wght-400-900.woff2` | Roboto Condensed (variable, wght 400–900) | SIL OFL 1.1 (`OFL-RobotoCondensed.txt`), no Reserved Font Name | https://github.com/googlefonts/roboto-classic via Google Fonts `v31` |

These are exactly the faces the UI renders that Google Fonts declared at `7ae82b3`. The
list comes from the computed font of every visible text node across tabs, sub-tabs, the
138-team bracket, the championship ceremony, the trophy case and the research page at 320,
768 and 1366 px (`tests/css_bundle_equivalence_browser.py`). Modifications, which the
OFL permits without renaming when no Reserved Font Name is declared:

- Source: the Google Fonts `latin` woff2 files (fetched 2026-12-13).
- `pyftsubset` (fonttools 4.55.3): same `latin` unicode-range, `--no-hinting --desubroutinize`,
  default layout features plus `tnum,lnum,case`, woff2 output.
- Roboto Condensed: weight axis limited to 400–900 with `fontTools.varLib.instancer`
  (the UI uses no weight below 400).

Total: 124,964 bytes for 8 files. `barlow-condensed-400.woff2` (13,528 bytes) is requested only
by `<option>` text inside an open desktop dropdown, so first-load font transfer is the other
7 files, 111,436 bytes. Re-running the method above on the 600 weight reproduces the committed
file byte for byte.
