# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/marker.py` bracket strokes | drawn for this project | same as repo | yes | both game font slots | new 32×32 tiles |
| `fonts/FiraSansCondensed-ExtraBold.ttf` | github.com/google/fonts, `ofl/firasanscondensed` | SIL OFL 1.1 (`fonts/OFL-FiraSans.txt`) | yes, drawn into textures | menu labels, plates, caution screens | none |
| `fonts/FiraSansCondensed-Bold.ttf` | github.com/google/fonts, `ofl/firasanscondensed` | SIL OFL 1.1 (`fonts/OFL-FiraSans.txt`) | yes, drawn into textures | credits, copyright lines | none |
| `fonts/FiraSansExtraCondensed-ExtraBold.ttf` | github.com/google/fonts, `ofl/firasansextracondensed` | SIL OFL 1.1 (`fonts/OFL-FiraSans.txt`) | yes, drawn into textures | round buttons | none |
| `fonts/CaveatBrush-Regular.ttf` | github.com/google/fonts, `ofl/caveatbrush` | SIL OFL 1.1 (`fonts/OFL-CaveatBrush.txt`) | yes, drawn into textures | brush lettering: moves, summons, battle words, names | none |
| `fonts/Knewave-Regular.ttf` | github.com/google/fonts, `ofl/knewave` | SIL OFL 1.1 (`fonts/OFL-Knewave.txt`) | yes, drawn into textures | bold brush words | none |
| `fonts/Anton-Regular.ttf` | github.com/google/fonts, `ofl/anton` | SIL OFL 1.1 (`fonts/OFL-Anton.txt`) | yes, drawn into textures | title logo | none |

The marker build reads the two proportional Latin alphabets directly from the player's
`common.lz`. It mirrors the slash in slot 1 to make the missing backslash. Keep the
original font, generated FONT binary and unpacked glyph sheets out of git. No external
font is needed for MSDA insertion. The graphics redraws (`tools/gfx.py`) use the open-licence fonts above; the font
files themselves are not on the patched disc.
