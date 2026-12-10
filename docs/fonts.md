# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| (none) HMKKNJ.DAT half-width ASCII | the game's own font | - | yes (unchanged game data) | all dialogue and menu text (D10) | - |
| fonts/PT_Sans-Narrow-Web-Bold.ttf | github.com/google/fonts `ofl/ptsansnarrow` (main, 2026-12-10) | OFL 1.1 (`fonts/OFL-PTSans.txt`) | yes, as rendered pixels | name plates (`tools/gfx.py`, 14 px) | - |
| fonts/PT_Sans-Web-Bold.ttf | github.com/google/fonts `ofl/ptsans` (main, 2026-12-10) | OFL 1.1 (`fonts/OFL-PTSans.txt`) | yes, as rendered pixels | graphics groups that need a wider face (`tools/gfx.py`) | - |
