"""tour.py: Phase 8 headless PS2 QA tour (EN and JP reference) with contact sheets, zoom crops, and text coverage.

    python -X utf8 tools/tour.py [--jp] [--jobs 4] [--groups boot_title,menus,...] [RUN_NAME ...]
    python -X utf8 tools/tour.py --list

Runs cold-boot scenes, flow screens, stress saves, special-move/summon/credits graphics checks, and the full 662-string
MSDA viewer sweep through $SKILL/scripts/pool.py. Writes contact sheets into work/qa/tour/ (or work/qa/tour_jp/ with
--jp) and copies text-coverage logs + build/strings.tsv into work/qa/cover/ (EN runs).
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import marker  # noqa: E402
from debug.save import PS2MemoryCard, SAVE_DIR  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
from pool import run_pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
SHEET = str(Path(SCRIPTS) / "sheet.py")
WARP = str(ROOT / "tools/debug/warp.lua")
EN_ROM = str(ROOT / "build/onmyou_byakko_en.cue")
JP_ROM = str(ROOT / "rom/Onmyou Taisenki - Byakko Enbu (Japan).cue")

SAVE_CREATE_ROUTE = (
    "760 -; 6 down; 25 -; 6 circle; 120 -; 29 lx=1.0; 4 ly=0.5; 10 -; 6 circle; "
    "210 -; 6 circle; 200 -; 6 lx=-1.0; 20 -"
)
MAIN_MENU_CYCLE_ROUTE = (
    "1120 -; 44 lx=1.0; 8 ly=1.0; 10 -; 6 circle; 140 -; "
    "6 circle; 140 -; 6 circle; 140 -; 6 circle; 140 -; 6 circle; 140 -"
)
SEALS_HOVER_ROUTE = (
    "1350 -; 18 lx=1.0; 24 ly=1.0; 60 -; 8 lx=-1.0; 60 -; 8 lx=1.0; 60 -; "
    "6 circle; 120 -; 6 circle; 120 -"
)
TALLY_ROUTE = "1300 -; 30 lx=1.0; 4 ly=0.5; 10 -; 6 circle; 60 -; 6 circle"


def _viewer_blocks():
    """Split all 662 active main MSDA text rows into 12 viewer blocks (incl. continuation pages 10201:2..4, 10202:2..3)."""
    rows = [r for r in marker.script("main") if r["kind"] == "text"]
    tokens = []
    for r in rows:
        mid, pg = r["msg"], r["page"]
        tokens.append(f"{mid}:{pg}" if pg > 1 else str(mid))
    # 12 balanced blocks (~55-56 strings each)
    n = 12
    step = (len(tokens) + n - 1) // n
    return [(f"view_b{i + 1:02d}", tokens[i * step:(i + 1) * step])
            for i in range(n) if tokens[i * step:(i + 1) * step]]


def build_jobs():
    """Return list of job dicts: name, group, emu_args, sheets, timeout, check_icon."""
    jobs = []

    def add(name, group, emu_args, sheets, timeout=240, check_icon=False):
        jobs.append({
            "name": name, "group": group, "emu_args": emu_args,
            "sheets": sheets, "timeout": timeout, "check_icon": check_icon,
        })

    # 1. Boot, Caution, Title, Calibration, Save creation
    add("boot_ctrl", "boot_title",
        ["--var", "SCENE='ctrl_select'", "--frames", "950", "--shots", "760,840,920"],
        [("boot_ctrl", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_eyetoy", "boot_title",
        ["--var", "SCENE='boot_eyetoy'", "--frames", "1100", "--shots", "920,1040"],
        [("boot_eyetoy", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_autosave", "boot_title",
        ["--var", "SCENE='boot_autosave'", "--frames", "1200", "--shots", "960,1120"],
        [("boot_autosave", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"]),
         ("boot_autosave_btn", ["--crop", "350,40,140,110", "--zoom", "2", "--cols", "2", "--max", "2", "--changed", "0.01"])])
    add("boot_caution1", "boot_title",
        ["--var", "SCENE='caution1'", "--frames", "1200", "--shots", "960,1120"],
        [("boot_caution1", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_logos", "boot_title",
        ["--var", "SCENE='logos'", "--frames", "1300", "--shots", "940,1100,1260"],
        [("boot_logos", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_caution2", "boot_title",
        ["--var", "SCENE='caution2'", "--frames", "1550", "--shots", "960,1100,1250,1420"],
        [("boot_caution2", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_title", "boot_title",
        ["--var", "SCENE='title'", "--frames", "1500", "--shots", "1150,1350,1480"],
        [("boot_title", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_calib", "boot_title",
        ["--var", "SCENE='calibration'", "--frames", "1500", "--shots", "1150,1350,1480"],
        [("boot_calib", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("boot_save_create", "boot_title",
        ["--route-str", SAVE_CREATE_ROUTE, "--frames", "2300", "--mash", "60", "--mash-key", "circle",
         "--shots", "900,1150,1350,1550,1750,1950"],
        [("boot_save_create", ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.01"])],
        check_icon=True)

    # 2. Main Menu (all mode tabs) & all 9 Sub-Menus
    add("menu_main", "menus",
        ["--var", "SCENE='main_menu'", "--route-str", MAIN_MENU_CYCLE_ROUTE, "--frames", "2200",
         "--shots", "1100,1260,1410,1560,1710,1860,2010,2160"],
        [("menu_main", ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.015"])])
    add("menu_stage", "menus",
        ["--var", "SCENE='sub_stage'", "--frames", "1600", "--shots", "1250,1450,1580"],
        [("menu_stage", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"]),
         ("menu_stage_crop", ["--crop", "0,0,596,340", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "1500"])])
    add("menu_status", "menus",
        ["--var", "SCENE='sub_status'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_status", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_seals", "menus",
        ["--var", "SCENE='sub_seals'", "--route-str", SEALS_HOVER_ROUTE, "--frames", "2100",
         "--shots", "1350,1500,1650,1800,1950,2080"],
        [("menu_seals", ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.015"]),
         ("menu_seals_btn", ["--crop", "420,10,160,110", "--zoom", "2", "--cols", "2", "--max", "2", "--from", "1350", "--changed", "0.01"])])
    add("menu_cards", "menus",
        ["--var", "SCENE='sub_cards'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_cards", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_shikigami", "menus",
        ["--var", "SCENE='sub_shikigami'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_shikigami", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_audio", "menus",
        ["--var", "SCENE='sub_audio'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_audio", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_adjust", "menus",
        ["--var", "SCENE='sub_adjust'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_adjust", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_save", "menus",
        ["--var", "SCENE='sub_save'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_save", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])
    add("menu_load", "menus",
        ["--var", "SCENE='sub_load'", "--frames", "1600", "--shots", "1300,1550"],
        [("menu_load", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])

    # 3. Stress saves (loaded through Scene 0x01 via LOAD_SAVE=1) + zoomed stat/name crops
    stress_max = str(ROOT / "work/saves/stress_max.ps2")
    stress_mid = str(ROOT / "work/saves/stress_mid.ps2")
    stress_min = str(ROOT / "work/saves/stress_min.ps2")
    add("stress_max_status", "stress",
        ["--sav", stress_max, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_status'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_max_status", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"]),
         ("stress_max_status_crop", ["--crop", "0,115,596,200", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "2050"])])
    add("stress_mid_status", "stress",
        ["--sav", stress_mid, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_status'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_mid_status", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"]),
         ("stress_mid_status_crop", ["--crop", "0,115,596,200", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "2050"])])
    add("stress_min_status", "stress",
        ["--sav", stress_min, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_status'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_min_status", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"]),
         ("stress_min_status_crop", ["--crop", "0,115,596,200", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "2050"])])
    add("stress_max_shikigami", "stress",
        ["--sav", stress_max, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_shikigami'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_max_shikigami", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"])])
    add("stress_max_stage", "stress",
        ["--sav", stress_max, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_stage'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_max_stage", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"]),
         ("stress_max_stage_crop", ["--crop", "0,0,596,340", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "2050"])])
    add("stress_min_stage", "stress",
        ["--sav", stress_min, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_stage'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_min_stage", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"]),
         ("stress_min_stage_crop", ["--crop", "0,0,596,340", "--zoom", "2", "--cols", "1", "--max", "1", "--from", "2050"])])
    add("stress_max_audio", "stress",
        ["--sav", stress_max, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_audio'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_max_audio", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"])])
    add("stress_max_adjust", "stress",
        ["--sav", stress_max, "--var", "LOAD_SAVE=1", "--var", "SCENE='sub_adjust'", "--frames", "2150", "--shots", "1950,2100"],
        [("stress_max_adjust", ["--div", "1", "--cols", "2", "--max", "2", "--changed", "0.01"])])

    # 4. Gameplay, Flow screens, Battles, Pause, Results, Continue, Minigames + Tally + Battle Help
    for name, scene, frames, shots in (
        ("gp_ch0_prologue", "ch0_prologue", 1600, "1150,1350,1550"),
        ("gp_ch1_heart", "ch1_heart", 1600, "1150,1350,1550"),
        ("gp_ch2_tech", "ch2_tech", 1600, "1150,1350,1550"),
        ("gp_ch3_body", "ch3_body", 1600, "1150,1350,1550"),
        ("gp_ch3_room4", "ch3_room4", 1800, "1100,1300,1500,1700"),
        ("gp_ch4_ultimate", "ch4_ultimate", 1600, "1150,1350,1550"),
        ("gp_story_battle", "story_battle", 1900, "1400,1650,1850"),
        ("gp_boss_battle", "boss_battle", 2100, "1500,1800,2050"),
        ("gp_ch4_boss", "ch4_boss_battle", 2100, "1500,1800,2050"),
        ("gp_pause", "pause_menu", 1600, "1350,1550"),
        ("gp_results", "stage_results", 1800, "1450,1650,1780"),
        ("gp_continue", "continue_scr", 1700, "1450,1650"),
        ("gp_mg_seal", "mg_seal_break", 1700, "1350,1600"),
        ("gp_mg_trap", "mg_trap_dodge", 1700, "1350,1600"),
        ("gp_mg_leaf", "mg_leaf_cut", 1700, "1350,1600"),
        ("gp_mg_challenge", "mg_challenge", 1700, "1350,1600"),
    ):
        add(name, "gameplay",
            ["--var", f"SCENE='{scene}'", "--frames", str(frames), "--shots", shots],
            [(name, ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.015"])])

    add("gp_mg_tally", "gameplay",
        ["--var", "SCENE='mg_seal_break'", "--var", "MG_RESULT=1",
         "--route-str", TALLY_ROUTE, "--frames", "2200", "--shots", "1350,1500,1650,1750"],
        [("gp_mg_tally", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.01"])])

    for bhid in (50500, 50501, 50502, 50503, 50504):
        add(f"gp_bhelp_{bhid}", "gameplay",
            ["--var", "SCENE='mg_seal_break'", "--var", f"VIEW_ID={bhid}", "--var", "VIEW_FROM=50001",
             "--frames", "1500", "--shots", "1450"],
            [(f"gp_bhelp_{bhid}", ["--div", "1", "--cols", "1", "--max", "1"])])

    # 5. Events & Graphics-text showcase: all 8 summons, 4 story cutscenes (with zoom 2 subtitle crops),
    #    12 special-move banners, and full 9-page staff credits (e_001..e_009)
    for name in ("ev_kogenta", "ev_horin", "ev_fusanoshin", "ev_rangetsu",
                 "ev_namazu", "ev_kibachiyo", "ev_sanemaro", "ev_isoroku"):
        add(name, "events_gfx",
            ["--var", f"SCENE='{name}'", "--frames", "1400",
             "--shots", "950,1020,1090,1160,1230,1300"],
            [(name, ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])])

    for name in ("ev_story_101", "ev_story_102", "ev_story_103"):
        add(name, "events_gfx",
            ["--var", f"SCENE='{name}'", "--frames", "1800",
             "--shots", "1050,1200,1350,1500,1650,1780"],
            [(name, ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"]),
             (f"{name}_sub", ["--crop", "0,310,596,137", "--zoom", "2", "--cols", "1", "--max", "6", "--changed", "0.01"])])
    # ev_story_104 is a short intro clip (no subtitles) that ends around ~1040 before DEMO.PSS
    add("ev_story_104", "events_gfx",
        ["--var", "SCENE='ev_story_104'", "--frames", "1030",
         "--shots", "880,920,960,1000"],
        [("ev_story_104", ["--div", "1", "--cols", "2", "--max", "4", "--changed", "0.02"])])

    # ev_sp_501 settles at 1245-1255 after the zoom ghost
    add("ev_sp_501", "events_gfx",
        ["--var", "SCENE='ev_sp_501'", "--frames", "1400",
         "--shots", "1060,1140,1200,1245,1255,1300,1340"],
        [("ev_sp_501", ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])])
    for name in ("ev_sp_502", "ev_sp_510", "ev_sp_521", "ev_sp_524",
                 "ev_sp_561", "ev_sp_570", "ev_sp_601", "ev_sp_681"):
        add(name, "events_gfx",
            ["--var", f"SCENE='{name}'", "--frames", "1400",
             "--shots", "1060,1100,1140,1180,1220,1260,1300,1340"],
            [(name, ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])])
    # ev_sp_621 settles around 1120-1160 after the initial zoom echo
    add("ev_sp_621", "events_gfx",
        ["--var", "SCENE='ev_sp_621'", "--frames", "1400",
         "--shots", "1060,1120,1150,1180,1220,1260,1300,1340"],
        [("ev_sp_621", ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])])
    # ev_sp_541 and ev_sp_701 finish earlier and transition into DEMO.PSS around ~1300
    for name in ("ev_sp_541", "ev_sp_701"):
        add(name, "events_gfx",
            ["--var", f"SCENE='{name}'", "--frames", "1280",
             "--shots", "980,1020,1060,1100,1140,1180,1220,1260"],
            [(name, ["--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])])

    add("ev_credits", "events_gfx",
        ["--var", "SCENE='credits'", "--frames", "15600", "--shot-every", "600"],
        [("ev_credits", ["--from", "1200", "--to", "15600", "--div", "1", "--cols", "2", "--max", "6", "--changed", "0.02"])],
        timeout=360)

    # 6. Complete 662-string MSDA viewer sweep (12 blocks -> --zoom 2 dialogue box crops + 100% textcover)
    for bname, tokens in _viewer_blocks():
        vids = ",".join(tokens)
        frames = 1100 + len(tokens) * 65
        add(bname, "dialogue_all",
            ["--var", f"VIEW_IDS='{vids}'", "--frames", str(frames)],
            [(bname, ["VIEW_LIST", tokens, "--crop", "0,314,596,133", "--zoom", "2", "--cols", "1", "--max", "7"])],
            timeout=300)

    return jobs


def _check_icon_sys(card_path):
    card = PS2MemoryCard(bytearray(card_path.read_bytes()))
    icon = card.read_file(SAVE_DIR, "icon.sys")
    title, split = marker.icon_data(marker.TITLE)
    if (icon[:4] != b"PS2D" or int.from_bytes(icon[6:8], "little") != split
            or icon[192:256].split(b"\0")[0] != title):
        raise ValueError("wrong English title or split byte in game-written icon.sys")


def _make_sheets(tmp_dir, out_dir, raw_root, job):
    out_dir.mkdir(parents=True, exist_ok=True)
    for sheet_name, sargs in job["sheets"]:
        if sargs and sargs[0] == "VIEW_LIST":
            tokens = sargs[1]
            sargs = sargs[2:]
            imgs = []
            missing = []
            for tok in tokens:
                if ":" in tok:
                    mid, pg = tok.split(":")
                    p = tmp_dir / f"view_{mid}_p{pg}.png"
                else:
                    p = tmp_dir / f"view_{tok}.png"
                if p.is_file():
                    imgs.append(p)
                else:
                    missing.append(p.name)
            if missing:
                raise ValueError(f"{job['name']}: missing {len(missing)} viewer shots, e.g. {missing[:5]}")
            srcs = [str(p) for p in imgs]
        else:
            srcs = [str(tmp_dir)]
        out_png = out_dir / f"{sheet_name}.png"
        pat = re.compile(rf"^{re.escape(sheet_name)}(_\d+)?$")
        for old in out_dir.glob(f"{sheet_name}*.png"):
            if pat.match(old.stem):
                old.unlink()
        cmd = [*PY, SHEET, *srcs, *sargs, "--out", str(out_png)]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError(f"sheet.py failed for {sheet_name}: {(r.stdout + r.stderr)[-500:]}")
    if raw_root is not None and job["name"] in (
        "gp_continue", "gp_results", "gp_mg_tally", "gp_pause", "boot_autosave",
        "boot_ctrl", "menu_stage", "menu_status", "ev_credits", "ev_story_101",
    ):
        raw_dir = raw_root / job["name"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        for p in sorted(tmp_dir.glob("f0*.png")):
            shutil.copyfile(p, raw_dir / p.name)
        if (tmp_dir / "final.png").is_file():
            shutil.copyfile(tmp_dir / "final.png", raw_dir / "final.png")


def _job_key(job, rom_path, jp_mode):
    h = hashlib.sha1()
    p = Path(rom_path)
    st = p.stat()
    # Include BIN size + mtime + warp.lua + job definition
    bin_p = p.with_suffix(".bin")
    bst = bin_p.stat() if bin_p.exists() else st
    h.update(f"{rom_path}:{bst.st_size}:{bst.st_mtime_ns}:{jp_mode}".encode())
    h.update(Path(WARP).read_bytes())
    h.update(json.dumps(job, sort_keys=True).encode())
    return h.hexdigest()[:16]


def run_one(job, rom_path, tour_root, cover_root, raw_root, jp_mode):
    group_dir = tour_root / job["group"]
    group_dir.mkdir(parents=True, exist_ok=True)
    cmd = [*PY, EMU, rom_path, "--script", WARP, "--var", "LOG_TEXT=1", *job["emu_args"]]
    last_err = ""
    for attempt in range(3):
        with tempfile.TemporaryDirectory(prefix=f"tour_{job['name']}_") as td:
            td_path = Path(td)
            try:
                r = subprocess.run([*cmd, "--out", str(td_path)], cwd=ROOT,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=job["timeout"])
            except subprocess.TimeoutExpired:
                last_err = f"timeout after {job['timeout']}s"
                continue
            if r.returncode != 0:
                last_err = (r.stdout + r.stderr)[-400:].strip()
                continue
            if job["check_icon"] and not jp_mode:
                _check_icon_sys(td_path / "memcard1.ps2")
            _make_sheets(td_path, group_dir, raw_root, job)
            if not jp_mode and cover_root is not None:
                cdir = cover_root / job["name"]
                cdir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(td_path / "log.txt", cdir / "log.txt")
                if (ROOT / "build/strings.tsv").is_file():
                    shutil.copyfile(ROOT / "build/strings.tsv", cdir / "strings.tsv")
            print(f"  [{job['group']}/{job['name']}] ok", flush=True)
            return 0
    print(f"  [{job['group']}/{job['name']}] FAIL: {last_err}", file=sys.stderr, flush=True)
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jp", action="store_true", help="Run on original Japanese ROM into work/qa/tour_jp")
    ap.add_argument("--jobs", type=int, default=4, help="Parallel emulators (default 4)")
    ap.add_argument("--groups", help="Comma-separated group filter")
    ap.add_argument("--force", action="store_true", help="Ignore skip markers and re-run all selected jobs")
    ap.add_argument("--list", action="store_true", help="List available jobs and exit")
    ap.add_argument("names", nargs="*", help="Optional specific job names to run")
    a = ap.parse_args(argv)

    all_jobs = build_jobs()
    if a.list:
        for j in all_jobs:
            print(f"{j['group']:14s} {j['name']:24s} sheets={[s[0] for s in j['sheets']]}")
        return 0

    selected = all_jobs
    if a.groups:
        gs = set(a.groups.split(","))
        selected = [j for j in selected if j["group"] in gs]
    if a.names:
        want = set(a.names)
        selected = [j for j in selected if j["name"] in want]
    if not selected:
        sys.exit("tour.py: no jobs matched")

    rom_path = JP_ROM if a.jp else EN_ROM
    tour_root = ROOT / ("work/qa/tour_jp" if a.jp else "work/qa/tour")
    cover_root = None if a.jp else (ROOT / "work/qa/cover")
    raw_root = ROOT / ("work/qa/raw_jp" if a.jp else "work/qa/raw")
    marker_dir = tour_root / "_markers"
    marker_dir.mkdir(parents=True, exist_ok=True)
    if cover_root:
        cover_root.mkdir(parents=True, exist_ok=True)
        if (ROOT / "build/strings.tsv").is_file():
            shutil.copyfile(ROOT / "build/strings.tsv", cover_root / "strings.tsv")

    by_name = {j["name"]: j for j in selected}
    names = [j["name"] for j in selected]
    print(f"tour.py: {'JP' if a.jp else 'EN'} ({Path(rom_path).name}), {len(names)} jobs, workers={a.jobs}", flush=True)

    results = run_pool(
        names,
        lambda n: run_one(by_name[n], rom_path, tour_root, cover_root, raw_root, a.jp),
        workers=a.jobs,
        key=None if a.force else (lambda n: _job_key(by_name[n], rom_path, a.jp)),
        marker=None if a.force else (lambda n: marker_dir / f"{n}.done"),
        cost=lambda n: 100 if n == "ev_credits" else (50 if n.startswith("view_") else 10),
    )
    failed = [(n, status) for n, status in results.items() if status not in ("ok", "skipped")]
    if failed:
        print(f"tour.py: {len(failed)} FAILED:", file=sys.stderr)
        for n, status in failed:
            print(f"  {n}: {status}", file=sys.stderr)
        return 1
    skipped = sum(1 for s in results.values() if s == "skipped")
    print(f"tour.py: all {len(names)} jobs ok ({skipped} skipped) -> {tour_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
