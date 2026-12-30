# Onmyou Taisenki: Byakko Enbu English translation

Unofficial English fan translation of **Onmyou Taisenki: Byakko Enbu** (陰陽大戦記 白虎演舞; PlayStation 2, Bandai, 2005):
the source text and tools that build the patch.

**Work in progress: there is no patch yet.** It will appear under [Releases](../../releases). This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Menus and messages | Translated, not yet in a build |
| Story scenes | Translated, not yet in a build |
| Title screen, logos, graphics with text | Translated, not yet in a build |

## What's here

| Path | What it is |
|---|---|
| `build.py` | Rebuilds the disc image. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python tools: archive and compression readers, checks, release. |
| `tests/` | pytest suite (disc-dependent tests skip when the disc is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc image

Needs Python 3.12+, `pip install pytest pillow numpy`, and your own dump of the Japanese game (SLPS-20417).

```sh
git clone https://github.com/mtlgames/onmyou-taisenki-byakko-enbu-en
cd onmyou-taisenki-byakko-enbu-en
# copy your dump to: rom/Onmyou Taisenki - Byakko Enbu (Japan).bin (and .cue)
#   (731,987,088 bytes, SHA-1 d78280ff2de7827fee1f572c27fc18751ba623f3; the build refuses any other dump)
# put mkpsxiso 2.30 (github.com/Lameguy64/mkpsxiso) in tools/mkpsxiso/
python -X utf8 build.py                                # -> build/onmyou_byakko_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text is Bandai's and is included only so the translation can
be checked against it. Onmyou Taisenki: Byakko Enbu is (c) Bandai and its licensors; this project is not affiliated with them.
Do not share patched disc images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
