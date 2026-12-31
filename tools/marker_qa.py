"""Cold boot marker routes. Launch via tools/when_idle.py from the repo root."""
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import marker
import datadat
import gamepak
import lz
import msda
from debug.save import PS2MemoryCard, SAVE_DIR
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
OUT = Path("work/qa/marker")
STAGE = Path("work/marker")
SAVE = ("760 -; 6 down; 25 -; 6 circle; 120 -; 29 lx=1.0; 4 ly=0.5; 10 -; 6 circle; "
        "210 -; 6 circle; 200 -; 6 lx=-1.0; 20 -")
ROUTES = {
    "glyphs": ["--var", "VIEW_IDS='19001,19002,19003,19004'", "--frames", "1150"],
    "save": ["--route-str", SAVE, "--frames", "2300", "--mash", "60", "--mash-key", "circle",
             "--shots", "900,1150,1350,1550,1650"],
    "smoke": ["--route", "tools/routes/boot.txt", "--smoke"],
    "score": ["--var", "SCENE='mg_seal_break'", "--var", "MG_RESULT=1",
              "--route-str", "1300 -; 30 lx=1.0; 4 ly=0.5; 10 -; 6 circle; 60 -; 6 circle",
              "--shots", "1350,1500,1650,1850", "--frames", "2200"],
    "last_page": ["--var", "VIEW_ID=10202", "--var", "VIEW_PAGE=3", "--frames", "950"],
    "fourth": ["--var", "VIEW_ID=10201", "--var", "VIEW_PAGE=4", "--frames", "950"],
    "viewer": ["--var", "VIEW_IDS='10201,20301,30201,35001,40059,40062,40116,40201,40301,50000,50006,2000,1000,30703'",
               "--frames", "1800"],
    "intro": ["--var", "SCENE='caution2'", "--shots", "1050,1200,1400", "--frames", "1550"],
    "instructions": ["--var", "SCENE='mg_seal_break'", "--var", "VIEW_ID=50500", "--var", "VIEW_FROM=50001",
                     "--frames", "1500"],
}
for name, frames in {
    "main_menu": 1500, "sub_seals": 1600, "sub_stage": 1600, "sub_shikigami": 1600,
    "sub_cards": 1600, "pause_menu": 1600, "sub_save": 1600, "sub_load": 1600,
    "boot_eyetoy": 1100, "calibration": 1500, "stage_results": 1800, "continue_scr": 1700,
    "mg_seal_break": 1700, "mg_leaf_cut": 1700, "ev_story_101": 1500, "ch0_prologue": 1600,
    "ch1_heart": 1600, "story_battle": 1900, "ev_story_102": 1500,
}.items():
    ROUTES[name] = ["--var", f"SCENE='{name}'", "--frames", str(frames), "--shots", "1000,1200,1400"]

REQUIRED = {
    "save": [40001, 40005, 40009, 40010], "glyphs": list(range(19001, 19005)),
    "intro": [10001, 10003], "main_menu": [20001], "ev_story_101": [10603],
    "score": [50000, 50003, 50004, 50005, 50006], "stage_results": [40211, 40302, 40251, 40252],
    "continue_scr": [36001], "mg_seal_break": [50001], "instructions": [50500],
    "boot_eyetoy": [30101, 30102, 30103], "fourth": [10201], "last_page": [10202],
    "viewer": [10201, 20301, 30201, 35001, 40059, 40062, 40116, 40201, 40301, 50000, 50006],
}


def proof(name, folder):
    log = (folder / "log.txt").read_text(encoding="utf8")
    if name == "smoke":
        return
    ids = {int(v) for v in re.findall(r"BANK \w+ count=1669 id=(\d+)", log)}
    missing = set(REQUIRED.get(name, [30703])) - ids
    if missing or re.search(r"BANK \w+ count=(33|8) ", log):
        raise ValueError(f"{name}: check the bank trace, missing {missing}")
    for line in Path("docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        shot = Path(line.split("\t")[3])
        if shot.parent == OUT / name and not (folder / shot.name).is_file():
            raise ValueError(f"missing fresh proof {shot}")
    if name in ("viewer", "glyphs", "fourth", "last_page"):
        for mid in REQUIRED[name]:
            if not (folder / f"view_{mid}.png").is_file():
                raise ValueError(f"{name}: missing shot for {mid}")
    if name in ("fourth", "last_page"):
        page = "10201 4" if name == "fourth" else "10202 3"
        if "VIEW_PAGE " + page not in log:
            raise ValueError(f"missing tutorial page {page}")


def boot(name):
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    args = ["--script", "tools/debug/warp.lua", "--var", "LOG_TEXT=1", "--var", "TRACE_BANK=1"]
    cmd = [*PY, str(Path(SCRIPTS) / "emu.py"), "build/marker.cue",
           *([] if name == "smoke" else args), *ROUTES[name]]
    for attempt in range(4):
        # PCSX2 reuses memcard1.ps2 in an existing output directory.
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            result = subprocess.run([*cmd, "--out", tmp], capture_output=True, text=True, encoding="utf8", errors="replace")
            if not result.returncode:
                proof(name, Path(tmp))
                for p in Path(tmp).iterdir():
                    if p.suffix in (".png", ".txt", ".log") or (name == "save" and p.name == "memcard1.ps2"):
                        shutil.copyfile(p, out / p.name)
                break
        print(name, result.stdout[-500:], result.stderr[-500:], flush=True)
    result.check_returncode()
    log = (out / "log.txt").read_text(encoding="utf8")
    print(name, "ok", [int(v, 16) for v in re.findall(r"TEXT ([0-9A-F]+)", log)][:15], flush=True)


def check_save():
    card = PS2MemoryCard(bytearray((OUT / "save/memcard1.ps2").read_bytes()))
    icon = card.read_file(SAVE_DIR, "icon.sys")
    title, split = marker.icon_data(marker.TITLE)
    if (icon[:4] != b"PS2D" or int.from_bytes(icon[6:8], "little") != split
            or icon[192:256].split(b"\0")[0] != title):
        raise ValueError("wrong title or second line on memory card")
    print("icon.sys OK", split, title.decode("cp932"))


def tour(names):
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(boot, names))
    if "save" in names:
        check_save()


def check_text():
    """Reopen the packed archive and verify every ID, page and visible marker."""
    data = (STAGE / "tree/DATA.DAT").read_bytes()
    blobs = {name: data[off:off+n] for name, off, n, *_ in datadat.entries(data)
             if name in ("DATA/common.lz", "DATA/sample.pak")}
    common = gamepak.unpack_pak(lz.decompress_lzb(blobs["DATA/common.lz"])[0])
    banks = gamepak.unpack_pgpk(common[0])[1]
    sample = gamepak.unpack_pgpk(lz.decompress_lzw(blobs["DATA/sample.pak"], 128)[0])[1]
    widths = dict(line.split("\t") for line in (STAGE / "widths.tsv").read_text(encoding="utf8").splitlines())
    widths = {c: int(w) for c, w in widths.items()}
    expected = {}
    for file, count in (("text.tsv", 663), ("unused.tsv", 33)):
        rows = (STAGE / file).read_text(encoding="utf8").splitlines()[1:]
        if len(rows) != count:
            raise ValueError(f"incomplete {file}")
        for line in rows:
            key, g, jp, en = line.split("\t")
            expected[key] = g, en.replace(r"\n", "\n")
    if expected.pop("elf_1ec4d0") != ("icon", "\n".join(marker.TITLE)):
        raise ValueError("missing title")
    total = original = 0
    for bank, raw in (("main", banks[4]), ("prototype", banks[3]), ("sample", sample[15])):
        pages = {(mid, i): (slot, offset, line) for mid, slot, parts in msda.unpack(raw, 1 if bank == "sample" else 128)
                 for i, (offset, line) in enumerate(parts, 1)}
        slots = []
        for row in marker.script(bank):
            slot, offset, value = pages.pop((row["msg"], row["page"]))
            if row["kind"] != "text":
                if bank == "main" and row["kind"] == "font-test":
                    if value != marker.TORTURE[row["msg"]-19001]:
                        raise ValueError("wrong torture page")
                elif value != row["jp"]:
                    raise ValueError(f"data changed in {row['id']}")
                continue
            slots.append(f"{slot:x} {offset:x}\n")
            box, exported = expected.pop(row["id"])
            if (value.removeprefix("@CR@") != exported or value.startswith("@CR@") != ("@CR@" in row["jp"])
                    or not re.match(r"\[" + marker.tag_id(box, row["msg"]) + r"[.\]]", exported)):
                raise ValueError(f"marker mismatch {row['id']}")
            limit, count = (480, 2) if box == "unused" else marker.LIMITS[box]
            lines = exported.split("\n")
            if len(lines) != count or any(not 0 <= limit - marker.width(s, widths) < widths["i"]
                                          for s in lines if s not in marker.TITLE):
                raise ValueError(f"wrong stress width {row['id']}")
            total += len(exported)
            original += len(re.sub(r"@[^@]*@", "", row["jp"]).encode("cp932"))
        if pages:
            raise ValueError("unexpected pages")
        path = STAGE / f"{bank}.msda"
        path.write_bytes(raw)
        path.with_suffix(".slots").write_text("".join(slots), encoding="ascii")
        subprocess.run([*PY, str(Path(SCRIPTS) / "jp_left.py"), path, "--sjis", "--kanji-runs",
                        "--min", "2", "--slots", path.with_suffix(".slots")], check=True)
    if expected:
        raise ValueError("unmatched text rows")
    print(f"MSDA stress payload {total:,} vs {original:,} visible JP bytes ({total/original:.2f}x)")
    if total < original * 2:
        raise ValueError("stress marker under twice the visible source size")


def check_boxes():
    seen = set()
    for line in Path("docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        group, wrap, limit, shot, note = line.split("\t")
        if (group in seen or (int(limit), int(note.split()[0])) != marker.LIMITS[group]
                or wrap != "px" or not Path(shot).read_bytes().startswith(b"\x89PNG")):
            raise ValueError(f"incorrect measurement {line}")
        seen.add(group)
    if seen != set(marker.LIMITS):
        raise ValueError("incomplete box measurements")
    subprocess.run([*PY, str(Path(SCRIPTS) / "boxes.py"), STAGE / "text.tsv", "docs/boxes.tsv"], check=True)


if __name__ == "__main__":
    if sys.argv[1:]:
        tour(sys.argv[1:])
    else:
        subprocess.run([*PY, "build.py", "--marker"], check=True)
        check_text()
        tour(ROUTES)
        check_boxes()
