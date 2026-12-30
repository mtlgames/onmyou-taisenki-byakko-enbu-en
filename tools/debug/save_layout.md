# Save data layout (`BISLPS-20416OET`)

All findings below are **verified** from disassembly of `SLPS_204.17` (`0x52B8E0..0x52BC00`, `0x52C780..0x52C7D0`,
`0x52F270..0x52F420`, `0x5A6A10..0x5A6DC0`, `0x50A2E8..0x50A35C`).

## Memory card path
- PS2 8 MB Memory Card image (`.ps2`): 16,384 pages × 528 bytes (512 data + 16 spare; 4 × 3-byte Hamming ECC for each
  128-byte chunk + 4 × `0xFF`).
- Directory: `/BISLPS-20416OET/`
- Save file: `/BISLPS-20416OET/BISLPS-20416OET` — exact size **`0x610` bytes (1,552 bytes)**, spanning 2 clusters (4 pages).
- Icon files beside it: `icon.sys`, `mc_oet01.ico`.

## Outer envelope (`0x610` bytes, RAM buffer `0x6A4E60`)
| Offset | Size | Type | Field |
|---|---|---|---|
| `0x00` | 4 | `u32` | Version magic: `0x3F666666` (IEEE-754 float `0.9f`) |
| `0x04` | 4 | `u32` | Plaintext checksum: `sum(plaintext[0x000:0x600]) & 0xFFFFFFFF` (`0x52F340`) |
| `0x08` | 2 | `u16` | XOR cipher seed (`0..99`, chosen at save time by `0x40EEA0(100)`) |
| `0x0A` | 6 | `u8[6]` | Padding (zero) |
| `0x10` | `0x600` | `u8[1536]` | Encrypted save payload (XOR stream from `0x52F380`) |

### Payload encryption (`0x52F380`)
Symmetric byte-wise XOR with the 64-bit Knuth/newlib LCG (`0x50A2E8` `srand` / `0x50A300` `rand`):
```python
state = seed & 0xFFFF
for i in range(0x600):
    state = (state * 0x5851F42D4C957F2D + 1) & 0xFFFFFFFFFFFFFFFF
    r = (state >> 32) & 0x7FFFFFFF
    out[i] = data[i] ^ (r & 0xFF)
```
Checksum is computed over the **decrypted** `0x600`-byte payload before encryption (verified on load at `0x52BB20..0x52BB6C`).

## Decrypted payload (`0x600` = 1,536 bytes, `0x5A6B40` / `0x5A6CB0`)
| Offset | Size | Field |
|---|---|---|
| `0x000..0x0DF` | `8 × 0x1C` (224 B) | 8 playable shikigami stat blocks (RAM `0x70D670`, IDs at `0x5DE710`: `101` Kogenta, `102` Horin, `103` Fusanoshin, `104` Rangetsu, `106` Namazubou, `107` Kibachiyo, `110` Sanemaro, `111` Isoroku) |
| `0x0E0..0x5DF` | `0x500` (1,280 B) | Global story/unlock/card/move flag bitfield (10,240 bits, RAM `0x683AA0`) |
| `0x5E0` | `s16` | Screen adjust X offset (`0x629BB8`) |
| `0x5E2` | `s16` | Screen adjust Y offset (`0x629BBA`) |
| `0x5E4` | `f32` | BGM volume (`0.0..1.0`, default `1.0f` = `0x3F800000`) |
| `0x5E8` | `f32` | SE volume (`0.0..1.0`, default `1.0f`) |
| `0x5EC` | `f32` | VOICE volume (`0.0..1.0`, default `1.0f`) |
| `0x5F0` | `u8` | Audio mode (`0` = mono, `1` = stereo; RAM `0x6257EC`) |
| `0x5F1` | `u8` | Copy of flag bit `0x18` (game cleared) |
| `0x5F2..0x5FF` | 14 B | Unused/padding |

### Shikigami stat block (`0x1C` = 28 bytes each)
| Offset | Type | Meaning |
|---|---|---|
| `+0x00` | `u8` | Rank/level (`1..8` = `壱`..`極`, default `1`) |
| `+0x01..0x04` | `u8[4]` | Sub-stats / flags |
| `+0x08` | `u32` | Experience points (EXP) |
| `+0x0C..0x17` | `u32[3]` | Battle/bonus counters |
| `+0x18` | `u32` | Shikigami ID (`101, 102, 103, 104, 106, 107, 110, 111`) |

### Key flag bits (offset `0x0E0 + (bit >> 3)`, mask `1 << (bit & 7)`)
- `0x0B` (11): Prologue cleared (Title `Start` enters Main Menu instead of Prologue `05open01`).
- `0x15..0x1C` (21..28): Playable shikigami 0..7 unlocked (`0x5A6AC0`).
- `0x18` (24): Game cleared / extra content flag (`0x5A6D94`).
- `0x1EB..0x1ED` (491..493): Transient session flags cleared on load (`0x5A6BDC..0x5A6C14`).
- `0x44C + i*0x64 + m` (`i = 0..7`, `m = 0..19`): Shikigami `i`'s learned moves/seals (`0x5A6A44..0x5A6ABC`).
