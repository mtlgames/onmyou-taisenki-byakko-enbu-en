# Onmyou Taisenki: Byakko Enbu (PS2) — English Translation v{VERSION}

Unofficial English fan translation patch for **Onmyou Taisenki: Byakko Enbu** (陰陽大戦記 白虎演舞; PlayStation 2, Bandai / Matrix Software, 2005).

This archive contains **only the xdelta3 patch** and this README — no copyrighted game data or pre-patched disc images are included.

## Translation status

- **Story dialogue & cutscenes:** 100% translated (all 662 active `MSDA` pages, plus unused banks)
- **Menus, help panels, talismans & tutorials:** 100% translated (proportional VWF font + fixed centering)
- **Memory card prompts & PS2 save title:** 100% translated (`Onmyou Taisenki` / `Byakko Enbu`)
- **Title screen, logos, HUD & graphics text:** 276 unique textures (530 copies) redrawn in English
- **Ending staff credits:** 100% translated (all 9 pages)
- **Kept original:** Architectural stage kanji scenery, 16 px Seal Check / Status emblems, and the three silent attract-mode clips (`MOVIE/DEMO*.PSS`)

## Disc hashes

- **Base disc (`Onmyou Taisenki - Byakko Enbu (Japan).bin`, `SLPS-20417`, Redump PS2 CD):**
  - {BASE}
  - MD5: `3e089629cdf6cae7ddaf53eedc9313c1`
- **Patched disc (`onmyou_byakko_en.bin`):**
  - {PATCHED}

## How to patch

1. Use **Delta Patcher** (GUI) or **xdelta3** (CLI) to apply `Onmyou_Taisenki_Byakko_Enbu_EN_v{VERSION}.xdelta` to your clean Japanese `.bin` dump:
   ```sh
   xdelta3 -d -s "Onmyou Taisenki - Byakko Enbu (Japan).bin" Onmyou_Taisenki_Byakko_Enbu_EN_v{VERSION}.xdelta onmyou_byakko_en.bin
   ```
2. Create a matching `onmyou_byakko_en.cue` file in the same folder:
   ```text
   FILE "onmyou_byakko_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. Boot `onmyou_byakko_en.cue` in **PCSX2** (or your preferred PS2 loader).

## Important notes

- **Cold boot required:** Start from a cold boot (or load a regular PS2 memory card save). Do not load savestates made on the Japanese disc or an older patch version.
- **Controls:** On the initial `Controls` screen, press Down + Circle to select `Analog Controller` if playing without an EyeToy USB camera.
- **Tested in:** PCSX2 (`pcsx2-headless` qa-2 with PS2 BIOS) across cold boots, full visual QA tours, stress saves, and chapter-by-chapter playtests.

## Known issues

- The three silent 10-second attract-mode preview videos (`MOVIE/DEMO*.PSS`) retain their original burned-in Japanese HUD.
- Decorative kanji on stage architecture/props and tiny 16 px menu icons are intentionally left as scenery/icons.
- Staff credit readings not shared with *Onmyou Taisenki: Zeroshiki* use standard Hepburn readings where official English credits could not be confirmed.

## Credits & disclaimer

- Original game © Bandai / Matrix Software (2005); *Onmyou Taisenki* © Hiroyuki Kaido, Yoshihiko Tomizawa / Shueisha, WiZ, Sunrise, Onmyou Production Committee, TV Tokyo 2004.
- Open-licence fonts (SIL OFL 1.1): `Fira Sans Condensed`, `Fira Sans Extra Condensed`, `Caveat Brush`, `Knewave`, `Anton`.
- This translation was made with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and Google Gemini).
- Unofficial fan translation. Do not distribute pre-patched disc images. Bug reports and feedback: https://github.com/mtlgames/onmyou-taisenki-byakko-enbu-en
