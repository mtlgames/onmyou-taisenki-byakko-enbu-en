"""Dump or verify the Japanese script against a fresh extraction of the pinned disc.

    python -X utf8 tools/extract.py dump [--out script] [--lang en]
    python -X utf8 tools/extract.py check [--out script] [--lang en]

Dump refuses to overwrite any existing bank. Check compares source fields only,
so translations, box measurements, translator notes and progress survive.
"""
import argparse
import json
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import datadat
import gamepak
import lz
import msda

sys.path.append(str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402

COMMON = "DATA/common.lz"
SAMPLE = "DATA/sample.pak"
STATS = "DATA/BATTLE/oet_AC_deta.csv"
# (archive name, packed block, unpacked offset) -> (bank, FILE index, size, messages, pages, alignment)
BANKS = {
    (COMMON, 0, 0x179380): ("prototype", 3, 1408, 33, 33, 128),
    (COMMON, 0, 0x179900): ("main", 4, 112512, 1669, 1674, 128),
    (SAMPLE, 128, 0x48E900): ("sample", 15, 255, 8, 8, 1),
}
RUBY = re.compile(r"@RB(?:-\d{3}|\d{4})(\d{4})@")
PITCH = re.compile(r"@RP(?:\d+\.\d+f?)?@")
# Same tutorial, system or room label. Leave identical dialogue in different scenes independent.
SHARED = {
    "main": {10203: 10201, 10207: 10202, 10210: 10206, 40057: 40023, 40113: 40055,
             40081: 40056, 40303: 40302, 40404: 40403, 40406: 40405, 40407: 40405,
             40503: 40502},
    "prototype": {4001: 3005},
}


def kind(bank, mid, text):
    if (bank == "prototype" and 1 <= mid <= 6) or (bank == "main" and 3000 <= mid < 8000):
        return "ruby"
    if (bank == "main" and 19001 <= mid <= 19004) or (bank == "sample" and mid == 101):
        return "font-test"
    if not text or text == "■":
        return "placeholder"
    return "text"


def bank_rows(bank, raw, alignment):
    messages = msda.unpack(raw, alignment)
    ruby = {mid for mid, _, pages in messages if kind(bank, mid, pages[0][1]) == "ruby"}
    rows = []
    rebuilt = []
    for mid, ptr, pages in messages:
        payloads = []
        for page, (offset, jp) in enumerate(pages, 1):
            key = f"{bank}_{mid}_{page}"
            missing = {int(m) for m in RUBY.findall(jp)} - ruby
            if missing:
                raise ValueError(f"{key}: missing ruby IDs {missing}")
            if "@" in PITCH.sub("", RUBY.sub("", jp)).replace("@CR@", ""):
                raise ValueError(f"{key}: unclassified @ control")
            rows.append(dict(id=key, msg=mid, page=page, ptr=ptr, offset=offset,
                             kind=kind(bank, mid, jp), jp=jp))
            payloads.append(msda.encode(jp))
        rebuilt.append((mid, payloads))
    if msda.pack(rebuilt, alignment) != raw:
        raise ValueError(f"{bank}: MSDA rebuild differs")
    print(f"{bank}: {len(messages)} messages, {len(rows)} pages, {len(raw):,} bytes identical")
    return rows


def inspect_entry(job):
    """Search the raw regions between LZ streams and every fully expanded block."""
    name, data = job
    banks, captions = {}, []
    count = 0

    def scan(buf, block, base=0):
        for match in re.finditer(b"MSDA", buf):
            key = name, block, base + match.start()
            if key not in BANKS:
                raise ValueError(f"unaccounted MSDA at {key}")
            _, index, size, _, _, _ = BANKS[key]
            pgpk = gamepak.unpack_pak(buf)[0] if name == COMMON else buf
            bank = gamepak.unpack_pgpk(pgpk)[1][index]
            if len(bank) != size or bank != buf[match.start():match.start() + size]:
                raise ValueError(f"unexpected FILE range at {key}")
            banks[key] = bank
        for match in re.finditer(rb"caption=([^;\x00]*);", buf):
            captions.append((name, block, base + match.start(1), match[1]))

    start = 0
    for pos, buf, end in lz.blocks(data):
        if buf is None:
            raise ValueError(f"{name} at {pos:#x}: {end}")
        scan(data[start:pos], None, start)
        scan(buf, pos)
        start = end
        count += 1
    scan(data[start:], None, start)
    return count, banks, captions


def elf_rows(elf):
    rows = []
    for offset, role, expected in [(0x1EC3B0, "fallback", "ＮＯ　ＴＩＴＬＥ"),
                                   (0x1EC4D0, "text", "陰陽大戦記白虎演舞")]:
        end = elf.index(b"\0", offset)
        jp = msda.decode(elf[offset:end])
        if jp != expected:
            raise ValueError(f"unexpected icon.sys string at {offset:#x}")
        rows.append(dict(id=f"elf_{offset:x}", offset=offset, kind=role, jp=jp))
    return rows


def metadata(stats, captions):
    """Keep all locations for duplicate non-script fields, without translating them."""
    rows = {}
    for name, block, offset, raw in captions:
        key = ("caption", msda.decode(raw))
        rows.setdefault(key, []).append([name, block, offset])
    # This particular CSV is unquoted. Include headings, names, elements and planning notes.
    if b'"' in stats or stats.count(b"\r\n") != 641:
        raise ValueError("unexpected battle spreadsheet layout")
    cells = 0
    for match in re.finditer(rb"[^,\r\n]+", stats):
        if not match[0].isascii():
            key = ("stat", msda.decode(match[0]))
            rows.setdefault(key, []).append([STATS, None, match.start()])
            cells += 1
    if (len(captions), cells) != (43, 712):
        raise ValueError(f"unexpected metadata counts: {len(captions)} captions, {cells} stat cells")
    print(f"metadata: {len(captions)} captions, {cells} Japanese CSV fields ({len(rows)} groups)")
    result = []
    for (role, jp), slots in rows.items():
        name, _, offset = slots[0]
        key = f"{role}_{Path(name).stem}_{offset:x}"
        result.append(dict(id=key, kind=role, slots=slots, jp=jp))
    return result


def extract(tree):
    data = (tree / "DATA.DAT").read_bytes()
    entries = {name: (off, size) for name, off, size, _, _ in datadat.entries(data)}

    def read(name):
        off, size = entries[name]
        return data[off:off + size]

    banks, captions = {}, []
    blocks = 0
    with ProcessPoolExecutor(max_workers=4) as pool:
        for n, found, props in pool.map(inspect_entry, ((name, read(name)) for name in entries)):
            blocks += n
            banks.update(found)
            captions.extend(props)
    if len(entries) != 547 or blocks != 556 or banks.keys() != BANKS.keys():
        raise ValueError(f"incomplete coverage: {len(entries)} files, {blocks} blocks, {list(banks)}")
    print(f"DATA.DAT: {len(entries)} files, {blocks} LZ blocks, {len(banks)} MSDA banks")
    docs = {}
    for key, (name, _, _, count, pages, alignment) in BANKS.items():
        rows = bank_rows(name, banks[key], alignment)
        if len(rows) != pages or len({r["msg"] for r in rows}) != count:
            raise ValueError(f"{name}: unexpected message or page count")
        docs[name] = rows
    docs["elf"] = elf_rows((tree / "SLPS_204.17").read_bytes())
    docs["metadata"] = metadata(read(STATS), captions)
    return docs


def dump(docs, out, lang):
    out.mkdir(parents=True, exist_ok=True)
    for bank in docs:
        path = out / f"{bank}.json"
        if path.exists():
            raise FileExistsError(f"refusing to overwrite {path}, use --out with an empty directory")
    for bank, rows in docs.items():
        script = [dict(row, **{lang: ""}, box=None, max=None,
                       status="pending" if row["kind"] == "text" else "data", notes="")
                  for row in rows]
        by_id = {r["id"]: r for r in script}
        for duplicate, source in SHARED.get(bank, {}).items():
            target = by_id[f"{bank}_{duplicate}_1"]
            original = by_id[f"{bank}_{source}_1"]
            if target["jp"] != original["jp"]:
                raise ValueError(f"mismatched duplicates: {duplicate} and {source}")
            target["dup"] = original["id"]
        with (out / f"{bank}.json").open("x", encoding="utf-8", newline="\n") as f:
            json.dump(script, f, ensure_ascii=False, indent=1)
            f.write("\n")


def check(docs, out, lang):
    for bank, rows in docs.items():
        path = out / f"{bank}.json"
        saved = json.loads(path.read_text(encoding="utf-8"))
        if len(saved) != len(rows):
            raise ValueError(f"{bank}: expected {len(rows)} rows, got {len(saved)}")
        for original, row in zip(rows, saved):
            for field, value in original.items():
                if row[field] != value:
                    raise ValueError(f"{original['id']}: changed source field {field}")
            if not isinstance(row[lang], str):
                raise ValueError(f"{original['id']}: invalid {lang} field")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["dump", "check"])
    ap.add_argument("--out", type=Path, default=build.ROOT / "script")
    ap.add_argument("--lang", default="en")
    args = ap.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in {"jp", "id"}:
        ap.error("use a two-letter target language such as en")
    build.check_rom.check()
    with tempfile.TemporaryDirectory(prefix="extract-") as tmp:
        disc = Path(tmp)
        build.unpack(disc)
        docs = extract(disc / "tree")
    if args.command == "dump":
        dump(docs, args.out, args.lang)
    check(docs, args.out, args.lang)
    total = sum(r["kind"] == "text" for rows in docs.values() for r in rows)
    print(f"Verified {len(docs)} script files against original disc, {total} candidate text rows")


if __name__ == "__main__":
    main()
