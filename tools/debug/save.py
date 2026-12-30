"""save.py: Read, inspect, and edit Onmyou Taisenki: Byakko Enbu PS2 Memory Card saves.

    python -X utf8 tools/debug/save.py info  CARD.ps2
    python -X utf8 tools/debug/save.py edit  BASE.ps2 OUT.ps2 [--unlock-all] [--clear-prologue]
                                             [--rank N] [--exp N] [--set-flag BIT]...
                                             [--audio mono|stereo] [--screen X,Y]

Starts from a game-written 8 MB PS2 Memory Card (.ps2) containing /BISLPS-20416OET/BISLPS-20416OET,
decrypts the 0x610-byte save file (64-bit Knuth LCG XOR cipher at 0x52F380), applies edits,
recomputes the plaintext byte-sum checksum (0x52F340), re-encrypts, and writes the modified
file pages back into the PS2 MCFS card with valid Sony 128-byte Hamming ECC per page.
"""
import argparse
import struct
import sys
from pathlib import Path

SAVE_DIR = "BISLPS-20416OET"
SAVE_FILE = "BISLPS-20416OET"
SAVE_SIZE = 0x610
PAYLOAD_SIZE = 0x600
SAVE_MAGIC = 0x3F666666
SHIKIGAMI_IDS = (101, 102, 103, 104, 106, 107, 110, 111)
SHIKIGAMI_NAMES = (
    "Kogenta", "Horin", "Fusanoshin", "Rangetsu",
    "Namazubou", "Kibachiyo", "Sanemaro", "Isoroku",
)

# ---------------------------------------------------------------------------
# PS2 Memory Card Hamming ECC (3 bytes per 128-byte chunk)
# ---------------------------------------------------------------------------

def _build_ecc_tables():
    parity = [0] * 256
    cp = [0] * 256
    for i in range(256):
        b = i
        p = 0
        for _ in range(8):
            p ^= b & 1
            b >>= 1
        parity[i] = p
    # Column parity masks matching Sony PS2 MC / mymc / PCSX2
    # bit0: 0xAA, bit1: 0x55, bit2: 0xCC, bit3: 0x33, bit4: 0xF0, bit5: 0x0F
    masks = (0x55, 0xAA, 0x33, 0xCC, 0x0F, 0xF0)
    for i in range(256):
        v = 0
        for bit, m in enumerate(masks):
            if parity[i & m]:
                v |= 1 << bit
        cp[i] = v
    return parity, cp

_PARITY, _CP = _build_ecc_tables()


def ecc_chunk(chunk128: bytes) -> bytes:
    """Compute standard 3-byte Sony PS2 Memory Card ECC for a 128-byte data slice."""
    c = 0
    lp0 = 0
    lp1 = 0
    for i in range(128):
        b = chunk128[i]
        c ^= _CP[b]
        if _PARITY[b]:
            lp0 ^= ~i & 0x7F
            lp1 ^= i & 0x7F
    return bytes((c & 0x3F, lp0 & 0x7F, lp1 & 0x7F))


def page_ecc(page512: bytes) -> bytes:
    """Compute 16-byte spare area (4 x 3-byte ECC + 4 x 0xFF) for a 512-byte MC page."""
    assert len(page512) == 512
    out = bytearray()
    for off in range(0, 512, 128):
        out.extend(ecc_chunk(page512[off:off + 128]))
    out.extend(b"\xFF\xFF\xFF\xFF")
    return bytes(out)


# ---------------------------------------------------------------------------
# PS2 MCFS (.ps2 8 MB Memory Card) reader / in-place file updater
# ---------------------------------------------------------------------------

class PS2MemoryCard:
    RAW_PAGE = 528
    DATA_PAGE = 512

    def __init__(self, data: bytearray):
        self.data = bytearray(data)
        if len(self.data) < 528 * 16:
            raise ValueError(f"Too small for PS2 memory card: {len(self.data)} bytes")
        sb = self.read_page(0)
        if not sb.startswith(b"Sony PS2 Memory Card Format "):
            raise ValueError(f"Unformatted or invalid PS2 memory card (magic={sb[:28]!r})")
        (
            self.page_len,
            self.pages_per_cluster,
            self.pages_per_block,
            _,
            self.clusters_per_card,
            self.alloc_offset,
            self.alloc_end,
            self.rootdir_cluster,
        ) = struct.unpack_from("<HHHHIIII", sb, 0x28)
        self.ifc_list = struct.unpack_from("<32I", sb, 0x50)
        self.cluster_size = self.page_len * self.pages_per_cluster

    def read_page(self, page_idx: int) -> bytes:
        off = page_idx * self.RAW_PAGE
        return bytes(self.data[off:off + self.DATA_PAGE])

    def write_page(self, page_idx: int, page512: bytes) -> None:
        assert len(page512) == self.DATA_PAGE
        off = page_idx * self.RAW_PAGE
        self.data[off:off + self.DATA_PAGE] = page512
        self.data[off + self.DATA_PAGE:off + self.RAW_PAGE] = page_ecc(page512)

    def read_abs_cluster(self, abs_cluster: int) -> bytes:
        out = bytearray()
        base = abs_cluster * self.pages_per_cluster
        for p in range(self.pages_per_cluster):
            out.extend(self.read_page(base + p))
        return bytes(out)

    def write_abs_cluster(self, abs_cluster: int, cdata: bytes) -> None:
        assert len(cdata) == self.cluster_size
        base = abs_cluster * self.pages_per_cluster
        for p in range(self.pages_per_cluster):
            self.write_page(base + p, cdata[p * self.DATA_PAGE:(p + 1) * self.DATA_PAGE])

    def fat_next(self, rel_cluster: int) -> int:
        fat_idx = rel_cluster // 256
        fat_off = rel_cluster % 256
        ifc_idx = fat_idx // 256
        ifc_off = fat_idx % 256
        ifc_cluster = self.ifc_list[ifc_idx]
        ifc_data = self.read_abs_cluster(ifc_cluster)
        fat_cluster = struct.unpack_from("<I", ifc_data, ifc_off * 4)[0]
        fat_data = self.read_abs_cluster(fat_cluster)
        entry = struct.unpack_from("<I", fat_data, fat_off * 4)[0]
        return entry

    def cluster_chain(self, first_rel_cluster: int) -> list[int]:
        chain = []
        cur = first_rel_cluster
        while cur != 0xFFFFFFFF and len(chain) < 1024:
            chain.append(cur)
            nxt = self.fat_next(cur)
            if nxt == 0xFFFFFFFF:
                break
            if (nxt & 0x80000000) == 0:
                break
            cur = nxt & 0x7FFFFFFF
        return chain

    def read_dir(self, first_rel_cluster: int) -> list[dict]:
        chain = self.cluster_chain(first_rel_cluster)
        raw = b"".join(self.read_abs_cluster(self.alloc_offset + c) for c in chain)
        entries = []
        for off in range(0, len(raw), 512):
            mode = struct.unpack_from("<H", raw, off)[0]
            if (mode & 0x8000) == 0:
                continue
            length = struct.unpack_from("<I", raw, off + 0x04)[0]
            cluster = struct.unpack_from("<I", raw, off + 0x10)[0]
            name_raw = raw[off + 0x40:off + 0x60]
            name = name_raw.split(b"\x00", 1)[0].decode("ascii", "replace")
            entries.append({"mode": mode, "length": length, "cluster": cluster, "name": name})
        return entries

    def find_file(self, dir_name: str, file_name: str) -> dict:
        root = self.read_dir(self.rootdir_cluster)
        d = next((e for e in root if e["name"] == dir_name and (e["mode"] & 0x0020)), None)
        if not d:
            raise FileNotFoundError(f"Directory /{dir_name} not found on memory card")
        sub = self.read_dir(d["cluster"])
        f = next((e for e in sub if e["name"] == file_name and (e["mode"] & 0x0010)), None)
        if not f:
            raise FileNotFoundError(f"File /{dir_name}/{file_name} not found on memory card")
        return f

    def read_file(self, dir_name: str, file_name: str) -> bytes:
        f = self.find_file(dir_name, file_name)
        chain = self.cluster_chain(f["cluster"])
        raw = b"".join(self.read_abs_cluster(self.alloc_offset + c) for c in chain)
        return raw[:f["length"]]

    def write_file_inplace(self, dir_name: str, file_name: str, content: bytes) -> None:
        f = self.find_file(dir_name, file_name)
        if len(content) != f["length"]:
            raise ValueError(f"In-place write requires exact size {f['length']}, got {len(content)}")
        chain = self.cluster_chain(f["cluster"])
        padded = content + b"\x00" * (len(chain) * self.cluster_size - len(content))
        for i, rel_c in enumerate(chain):
            orig = bytearray(self.read_abs_cluster(self.alloc_offset + rel_c))
            seg_start = i * self.cluster_size
            seg_end = min(len(content), seg_start + self.cluster_size)
            n = seg_end - seg_start
            if n > 0:
                orig[:n] = content[seg_start:seg_end]
            self.write_abs_cluster(self.alloc_offset + rel_c, bytes(orig))


# ---------------------------------------------------------------------------
# Game save payload cipher & checksum (0x52F340 / 0x52F380 / 0x50A300)
# ---------------------------------------------------------------------------

def xor_crypt(seed: int, data: bytes) -> bytes:
    """Symmetric XOR stream cipher matching SLPS_204.17 0x52F380 + 0x50A300."""
    state = seed & 0xFFFF
    out = bytearray(len(data))
    for i, b in enumerate(data):
        state = (state * 0x5851F42D4C957F2D + 1) & 0xFFFFFFFFFFFFFFFF
        r = (state >> 32) & 0x7FFFFFFF
        out[i] = b ^ (r & 0xFF)
    return bytes(out)


def calc_checksum(payload: bytes) -> int:
    """Unsigned byte sum matching SLPS_204.17 0x52F340."""
    assert len(payload) == PAYLOAD_SIZE
    return sum(payload) & 0xFFFFFFFF


def unpack_save(raw: bytes) -> tuple[int, int, int, bytearray]:
    """Return (magic, stored_checksum, seed, decrypted_payload)."""
    if len(raw) != SAVE_SIZE:
        raise ValueError(f"Expected {SAVE_SIZE} bytes, got {len(raw)}")
    magic, csum, seed = struct.unpack_from("<IIH", raw, 0)
    payload = bytearray(xor_crypt(seed, raw[0x10:0x10 + PAYLOAD_SIZE]))
    return magic, csum, seed, payload


def pack_save(payload: bytes, seed: int = 42, magic: int = SAVE_MAGIC) -> bytes:
    """Compute checksum, encrypt payload, and return 0x610-byte save blob."""
    assert len(payload) == PAYLOAD_SIZE
    csum = calc_checksum(payload)
    hdr = struct.pack("<IIH6x", magic, csum, seed & 0xFFFF)
    return hdr + xor_crypt(seed, payload)


# ---------------------------------------------------------------------------
# High-level payload helpers
# ---------------------------------------------------------------------------

def get_flag(payload: bytes, bit: int) -> bool:
    return bool(payload[0xE0 + (bit >> 3)] & (1 << (bit & 7)))


def set_flag(payload: bytearray, bit: int, val: bool = True) -> None:
    off = 0xE0 + (bit >> 3)
    mask = 1 << (bit & 7)
    if val:
        payload[off] |= mask
    else:
        payload[off] &= ~mask


def apply_unlock_all(payload: bytearray) -> None:
    set_flag(payload, 0x0B, True)  # prologue cleared
    for b in range(0x00, 0x61):
        set_flag(payload, b, True)
    for ch in range(8):
        set_flag(payload, 0x15 + ch, True)
        for m in range(20):
            set_flag(payload, 0x44C + ch * 0x64 + m, True)
    for b in range(0x100, 0x241):
        set_flag(payload, b, True)
    payload[0x5F1] = 1  # flag 0x18 copy


def set_shikigami_stats(payload: bytearray, rank: int | None = None, exp: int | None = None) -> None:
    for i, sid in enumerate(SHIKIGAMI_IDS):
        base = i * 0x1C
        if rank is not None:
            payload[base + 0x00] = max(1, min(8, rank))
        if exp is not None:
            struct.pack_into("<I", payload, base + 0x08, exp)
        if struct.unpack_from("<I", payload, base + 0x18)[0] == 0:
            struct.pack_into("<I", payload, base + 0x18, sid)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_info(args):
    mc = PS2MemoryCard(Path(args.card).read_bytes())
    raw = mc.read_file(SAVE_DIR, SAVE_FILE)
    magic, stored_csum, seed, payload = unpack_save(raw)
    actual_csum = calc_checksum(payload)
    ok = (magic == SAVE_MAGIC and stored_csum == actual_csum)
    print(f"File: /{SAVE_DIR}/{SAVE_FILE} ({len(raw)} bytes)")
    print(f"Magic: 0x{magic:08X} ({'OK' if magic == SAVE_MAGIC else 'MISMATCH'})")
    print(f"Seed: {seed}  Checksum: stored=0x{stored_csum:08X} actual=0x{actual_csum:08X} ({'OK' if ok else 'BAD'})")
    sx, sy = struct.unpack_from("<hh", payload, 0x5E0)
    bgm, se, voice = struct.unpack_from("<fff", payload, 0x5E4)
    audio = "stereo" if payload[0x5F0] else "mono"
    print(f"Prologue cleared (bit 0x0B): {get_flag(payload, 0x0B)}  Cleared (0x18): {get_flag(payload, 0x18)}")
    print(f"Screen: ({sx}, {sy})  Audio: {audio}  Vol: BGM={bgm:.2f} SE={se:.2f} VOICE={voice:.2f}")
    print("Shikigami:")
    for i, name in enumerate(SHIKIGAMI_NAMES):
        base = i * 0x1C
        rk = payload[base]
        exp = struct.unpack_from("<I", payload, base + 0x08)[0]
        sid = struct.unpack_from("<I", payload, base + 0x18)[0]
        unl = get_flag(payload, 0x15 + i)
        print(f"  [{i}] {name:11s} (id={sid:3d}): rank={rk} exp={exp:6d} unlocked={unl}")
    return 0 if ok else 1


def cmd_edit(args):
    mc = PS2MemoryCard(Path(args.base).read_bytes())
    raw = mc.read_file(SAVE_DIR, SAVE_FILE)
    magic, stored_csum, seed, payload = unpack_save(raw)
    if stored_csum != calc_checksum(payload):
        sys.exit(f"Base save checksum mismatch: stored=0x{stored_csum:08X} actual=0x{calc_checksum(payload):08X}")
    if args.clear_prologue:
        set_flag(payload, 0x0B, True)
    if args.unlock_all:
        apply_unlock_all(payload)
    if args.rank is not None or args.exp is not None:
        set_shikigami_stats(payload, rank=args.rank, exp=args.exp)
    for b in args.set_flag or []:
        set_flag(payload, int(b, 0), True)
    if args.audio:
        payload[0x5F0] = 1 if args.audio == "stereo" else 0
    if args.screen:
        sx, sy = (int(x) for x in args.screen.split(","))
        struct.pack_into("<hh", payload, 0x5E0, sx, sy)
    new_raw = pack_save(payload, seed=seed, magic=magic)
    mc.write_file_inplace(SAVE_DIR, SAVE_FILE, new_raw)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(mc.data)
    print(f"Wrote {out} (checksum=0x{calc_checksum(payload):08X}, seed={seed})")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_info = sub.add_parser("info", help="Inspect a .ps2 memory card save")
    p_info.add_argument("card")
    p_info.set_defaults(fn=cmd_info)

    p_edit = sub.add_parser("edit", help="Edit a base .ps2 card into a new .ps2 card")
    p_edit.add_argument("base")
    p_edit.add_argument("out")
    p_edit.add_argument("--clear-prologue", action="store_true")
    p_edit.add_argument("--unlock-all", action="store_true")
    p_edit.add_argument("--rank", type=int)
    p_edit.add_argument("--exp", type=int)
    p_edit.add_argument("--set-flag", action="append", help="Flag bit to set (decimal or 0x hex)")
    p_edit.add_argument("--audio", choices=["mono", "stereo"])
    p_edit.add_argument("--screen", help="X,Y screen adjust offset")
    p_edit.set_defaults(fn=cmd_edit)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
