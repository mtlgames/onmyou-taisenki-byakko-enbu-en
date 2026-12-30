# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/marker.py` bracket strokes | drawn for this project | same as repo | yes | both game font slots | new 32×32 tiles |

The marker build reads the two proportional Latin alphabets directly from the player's
`common.lz`. It mirrors the slash in slot 1 to make the missing backslash. Keep the
original font, generated FONT binary and unpacked glyph sheets out of git. No external
font is needed for MSDA insertion. Record the sources and licences of graphics fonts
when choosing them for the redraws.
