# Onmyou Taisenki: Byakko Enbu — English Translation

Unofficial English fan translation of **Onmyou Taisenki: Byakko Enbu** (陰陽大戦記 白虎演舞; PlayStation 2, Bandai / Matrix Software, 2005): the source script, redrawn graphics, assembly patches, and tools that build the patch.

This repository holds **no copyrighted game data or pre-patched disc images**; you need your own dump of the Japanese PlayStation 2 CD-ROM (`SLPS-20417`).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, or crashes. Attaching a PCSX2 savestate or memory card helps most.

## Translation status

| Part | Status |
|---|---|
| Story dialogue & cutscenes | Translated (100% of active `MSDA` script; 662 main pages + unused prototype/sample banks) |
| Menus, help panels, talismans & tutorials | Translated (100%, proportional VWF font with centered layout fix) |
| Memory card prompts & PS2 Browser save title | Translated (`Onmyou Taisenki` / `Byakko Enbu` in `icon.sys`) |
| Title screen, logos, HUD & graphics text | Translated (276 unique textures / 530 copies redrawn in English) |
| Ending staff credits | Translated (all 9 pages in English) |
| Stage scenery & attract movies | Kept original: architectural stage kanji (D12), 16 px menu icons (D13), and silent attract-mode clips `MOVIE/DEMO*.PSS` (D14) |

## Supported base disc (Redump)

- **Title:** Onmyou Taisenki - Byakko Enbu (Japan) (`SLPS-20417`, PS2 CD-ROM, Track 1 `MODE2/2352`)
- **Filename:** `Onmyou Taisenki - Byakko Enbu (Japan).bin` (with matching `.cue`)
- **Size:** `731,987,088` bytes
- **CRC32:** `1EB4255E`
- **MD5:** `3e089629cdf6cae7ddaf53eedc9313c1`
- **SHA-1:** `d78280ff2de7827fee1f572c27fc18751ba623f3`

## Tested in

- **PCSX2** (tested across cold boots, full 86-scene automated visual QA tour, stress saves, and chapter-by-chapter agent playtests in `pcsx2-headless` qa-2 with PS2 BIOS).
- **Cold-boot note:** Always boot the patched disc from a **cold boot** (or load a regular PS2 memory card save `.ps2`). Do not load savestates created on the Japanese disc or an earlier patch version, as savestates retain old executable code and VRAM textures.
- **Controls note:** This game supports both the PlayStation 2 EyeToy USB camera and a standard DualShock 2 **Analog Controller**. On the first boot screen (`Controls`), press Down + Circle to select `Analog Controller` if you do not have an EyeToy camera attached.

## Known issues & translation notes

All design rulings are documented with rationale in [`docs/decisions.md`](docs/decisions.md):

- **Attract-mode movies (`MOVIE/DEMO*.PSS`):** The three 10-second silent gameplay preview clips keep their original burned-in Japanese HUD (D14).
- **Background scenery & tiny icons:** Architectural seal-script kanji on floors, pillars, plaques, grave boards, Isoroku's `五十六` sash, and single decorative kanji on Drives are kept as scenery (D12). The 16 px `印` emblems on the Seal Check menu and tiny rank orbs on the Status dial are kept as icons (D13).
- **Title logo & terminology:** Title logo reads `ONMYOU TAISENKI / WAR CHRONICLE / BYAKKO ENBU` (D9). Bagua trigrams are translated by meaning (`Thunder`, `Wind`, `Fire`, `Earth`, `Lake`, `Heaven`, `Water`, `Mountain`) so players can distinguish them in seal minigames (D10). The 26 px fourth Stage Select orb reads `FINAL` while the full name `Ultimate Fukumaden` appears in text and stage banners (D20).
- **Credits staff readings:** Staff names shared with *Onmyou Taisenki: Zeroshiki* reuse its glossary spellings; remaining readings that could not be independently verified use standard Hepburn readings (D16).
- **Chapter 4 stage not played through:** When testers entered the last stage (Ultimate Fukumaden) through the debug tool, its corridor looped without reaching an encounter. The original Japanese disc did the same from the same warp. The final boss and ending were tested by warping to them, so nobody has yet confirmed the whole stage in normal play; please report it if you get stuck there.

## What's here

| Path | What it is |
|---|---|
| `build.py` | Rebuilds the patched disc image (`build/onmyou_byakko_en.bin` + `.cue`). |
| `script/` | Extracted Japanese + English script JSONs (`main`, `prototype`, `sample`, `elf`, `metadata`). |
| `gfx/` | Texture redraw specs (`*.tsv`) and inventory for all 835 unique textures. |
| `glossary.md` | Binding names, terms and style rules (aligned with *Onmyou Taisenki: Zeroshiki*). |
| `tools/` | Python tools: archive/LZ/texture codecs, assembler hooks (`tools/asm/vwf.asm`), QA tour, checks, and `tools/release.py`. |
| `tests/` | pytest suite (disc-dependent tests skip when the disc is absent). |
| `docs/re/` | Reverse-engineering notes (disc layout, text engine, graphics formats, debug tool). |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Design rulings, project progress, and phase verification checks. |
| `docs/fonts.md` | Open-licence fonts used for redrawn textures and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc image

Needs Python 3.12+, `pip install pytest pillow numpy`, `mkpsxiso` 2.30, `armips` 0.11.0, and your own dump of the Japanese disc (`SLPS-20417`).

```sh
git clone https://github.com/mtlgames/onmyou-taisenki-byakko-enbu-en
cd onmyou-taisenki-byakko-enbu-en
# Copy your dump to: rom/Onmyou Taisenki - Byakko Enbu (Japan).bin (and .cue)
#   (731,987,088 bytes, SHA-1 d78280ff2de7827fee1f572c27fc18751ba623f3; the build refuses any other dump)
# Place mkpsxiso 2.30 in tools/mkpsxiso/ and armips 0.11.0 in tools/armips/
python -X utf8 build.py                                # -> build/onmyou_byakko_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Credits

- **Original game:** Bandai / Matrix Software (2005); *Onmyou Taisenki* created by Hiroyuki Kaido & Yoshihiko Tomizawa / Shueisha, WiZ, Sunrise, TV Tokyo.
- **Series glossary:** Character and shikigami spellings follow the sibling *Onmyou Taisenki: Zeroshiki* English translation.
- **Fonts:** Open-licence SIL OFL 1.1 fonts (`Fira Sans Condensed`, `Fira Sans Extra Condensed`, `Caveat Brush`, `Knewave`, `Anton`) — see [`docs/fonts.md`](docs/fonts.md).
- **AI disclosure:** This translation and its tooling were created with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and Google Gemini). Corrections and pull requests are very welcome.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT (`LICENSE`). The original Japanese text is Bandai's and is included only so the translation can be checked against it. *Onmyou Taisenki: Byakko Enbu* is © Bandai and its licensors; this project is unofficial and not affiliated with them. Do not share pre-patched disc images.
