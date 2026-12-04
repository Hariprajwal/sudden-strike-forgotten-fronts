#!/usr/bin/env python3
"""
build_mod.py — Generate custom unit definitions (UNITS/, AVIA/) and localization (desc.lng)
by cloning verified stock templates from C:\\GOG Games\\Sudden Strike Resource War\\desc_common.sue
and lng.sue, then packaging them cleanly into mod_desc.sue and mod_lng.sue.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import sue_tool

GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")
OUT_SRC_DESC = ROOT / "mod_units" / "desc_src"
OUT_SRC_LNG = ROOT / "mod_units" / "lng_src"
OUT_DIST = ROOT / "mod_units" / "dist"


CUSTOM_UNIT_SPECS: List[Tuple[str, str, str, Dict[str, str]]] = [
    (
        "assam_rifles",
        "UNITS\\eguner",
        "Assam Rifles (Indian Jungle Inf.)",
        {
            "shortname": "Assam Rifles",
            "health": "115",
            "movespeed": "0.55 0.60",
            "sight": "13 14",
            "camouflage": "5",
            "shot1_damage": "38 42",
            "shot1_range": "700 760",
            "shot1_accuracy": "14 12",
            "ammo1": "60",
            "canbepara": "1",
        },
    ),
    (
        "gurkha_kukri",
        "UNITS\\esmguner",
        "Gurkha Shock Trooper",
        {
            "shortname": "Gurkha",
            "file": "commando",
            "icon": "55",
            "health": "155",
            "movespeed": "0.66 0.72",
            "sight": "12 13",
            "camouflage": "5",
            "moraleresist": "16384",
            "moralenoattack": "-32767",
            "shot1_damage": "28 31",
            "shot1_range": "470 515",
            "shot2_damage": "280 300",
            "shot2_range": "255 295",
            "ammo1": "320",
            "ammo2": "4",
            "canbepara": "1",
        },
    ),
    (
        "india_lee_grant",
        "UNITS\\sherman.v",
        "M3 Lee / Grant (14th Army)",
        {
            "shortname": "M3 Grant",
            "health": "780",
            "movespeed": "1.25 1.60",
            "shot1_damage": "270 300",
            "shot1_range": "640 700",
            "ammo1": "64",
        },
    ),
    (
        "centurion_mk7",
        "UNITS\\comet",
        "Centurion Mk.7 (105mm/20-pdr)",
        {
            "shortname": "Centurion",
            "health": "940",
            "movespeed": "1.35 1.75",
            "sight": "4 5",
            "shot1_id": "pierce8-10k",
            "shot1_damage": "345 385",
            "shot1_range": "750 820",
            "shot1_accuracy": "38 34",
            "armor EXPLOSIVE": "140 146 62 65 40 42",
            "armor PIERCE": "142 148 58 61 38 40",
            "protection PIERCE": "125 130 52 55 34 36",
            "ammo1": "64",
        },
    ),
    (
        "amx_13_in",
        "UNITS\\chaffee",
        "AMX-13 Light Tank",
        {
            "shortname": "AMX-13",
            "health": "500",
            "movespeed": "1.85 2.35",
            "shot1_id": "pierce4-5k",
            "shot1_damage": "220 245",
            "shot1_range": "635 695",
            "shot1_reloadtime": "95 75",
            "ammo1": "60",
        },
    ),
    (
        "rcl_jeep_106",
        "UNITS\\daimler.mkl",
        "106mm RCL Anti-Tank Jeep",
        {
            "shortname": "106mm RCL",
            "health": "145",
            "movespeed": "2.85 3.60",
            "backmovespeed": "1.45 1.80",
            "sight": "11 12",
            "shot1_id": "pierce8-10k",
            "shot1_sound": "rocket 0.4 perm 0 1",
            "shot1_damage": "410 460",
            "shot1_range": "570 630",
            "shot1_accuracy": "28 24",
            "shot1_reloadtime": "145 110",
            "shot1_burstshots": "1 1",
            "shot1_burstreloadtime": "145 110",
            "ammo1": "24",
        },
    ),
    (
        "m48_patton",
        "UNITS\\pershing",
        "M48 Patton (90mm)",
        {
            "shortname": "M48 Patton",
            "health": "880",
            "movespeed": "1.38 1.78",
            "shot1_id": "pierce6-7k",
            "shot1_damage": "300 335",
            "shot1_range": "710 770",
            "ammo1": "62",
        },
    ),
    (
        "punjab_rifle",
        "UNITS\\esmguner",
        "23 Punjab Infantry",
        {
            "shortname": "23 Punjab",
            "health": "130",
            "sight": "12 13",
            "moraleresist": "14000",
            "shot1_damage": "25 28",
            "shot1_range": "500 545",
            "shot2_damage": "275 300",
            "ammo1": "280",
            "ammo2": "3",
        },
    ),
    (
        "iaf_hunter",
        "UNITS\\spitfire.mk-xvl",
        "IAF Hawker Hunter",
        {
            "shortname": "IAF Hunter",
            "planeform": "iaf_hunter",
            "health": "540",
            "movespeed": "11.5 14.5",
            "sight": "12 13",
        },
    ),
    (
        "type_59",
        "UNITS\\t-34-85",
        "Type-59 Medium Tank",
        {
            "shortname": "Type-59",
            "health": "790",
            "movespeed": "1.50 1.95",
            "shot1_id": "pierce6-7k",
            "shot1_damage": "285 315",
            "shot1_range": "680 740",
            "ammo1": "48",
        },
    ),
    (
        "super_sherman",
        "UNITS\\sherman.v",
        "IDF M-51 Super Sherman",
        {
            "shortname": "M-51 Sherman",
            "health": "780",
            "shot1_id": "pierce8-10k",
            "shot1_damage": "350 385",
            "shot1_range": "735 800",
            "ammo1": "55",
        },
    ),
    (
        "shot_kal",
        "UNITS\\comet",
        "IDF Centurion Sho't Kal",
        {
            "shortname": "Sho't Kal",
            "health": "990",
            "sight": "5 6",
            "shot1_id": "pierce8-10k",
            "shot1_damage": "365 405",
            "shot1_range": "795 865",
            "shot1_accuracy": "30 26",
            "armor EXPLOSIVE": "148 154 65 68 42 44",
            "armor PIERCE": "152 158 62 65 40 42",
            "ammo1": "70",
        },
    ),
    (
        "t55_sy",
        "UNITS\\t-34-85",
        "Syrian T-55 / T-62",
        {
            "shortname": "T-55",
            "health": "830",
            "movespeed": "1.58 2.02",
            "shot1_id": "pierce6-7k",
            "shot1_damage": "305 340",
            "shot1_range": "715 780",
            "ammo1": "45",
        },
    ),
    (
        "finn_ski_at",
        "UNITS\\rats",
        "Finnish Sissi Ski/AT Hunter",
        {
            "shortname": "Sissi AT",
            "native": "german",
            "camouflage": "5",
            "health": "125",
            "movespeed": "0.68 0.75",
            "crouchmovespeed": "0.45 0.50",
            "sight": "13 14",
            "shot1_id": "panzerschreck",
            "shot1_damage": "245 275",
            "shot1_range": "485 535",
            "shot1_reloadtime": "165 130",
            "ammo1": "12",
            "canbepara": "1",
        },
    ),
    (
        "china_10corps",
        "UNITS\\rguner",
        "NRA 10th Corps Defender",
        {
            "shortname": "10th Corps",
            "health": "125",
            "moraleresist": "14000",
            "shot1_damage": "36 40",
            "shot1_range": "670 735",
            "ammo1": "60",
        },
    ),
    (
        "aif_jungle",
        "UNITS\\esmguner",
        "Australian 18th Bde Digger",
        {
            "shortname": "AIF Digger",
            "health": "135",
            "sight": "12 13",
            "movespeed": "0.55 0.61",
            "shot1_damage": "26 29",
            "shot1_range": "495 545",
            "shot2_damage": "275 300",
            "ammo1": "300",
            "ammo2": "3",
        },
    ),
]


def patch_desc_text(base_txt: str, uid: str, display_name: str, overrides: Dict[str, str]) -> str:
    lng_key = f"$UNIT_{uid.upper()}_NAME"
    merged = dict(overrides)
    merged["name"] = lng_key
    merged["*name"] = display_name

    # Multi-word keys like "armor PIERCE" match on first two tokens; single-word keys on first token
    lines = base_txt.replace("\r\n", "\n").split("\n")
    out_lines: List[str] = []
    seen = set()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        tokens = stripped.split()
        k1 = tokens[0].lower()
        k2 = f"{tokens[0]} {tokens[1]}".lower() if len(tokens) >= 2 else ""

        replaced = False
        for ov_k, ov_v in merged.items():
            ov_kl = ov_k.lower()
            if (" " in ov_kl and k2 == ov_kl) or (" " not in ov_kl and k1 == ov_kl):
                out_lines.append(f"{ov_k} {ov_v}")
                seen.add(ov_k)
                replaced = True
                break
        if not replaced:
            out_lines.append(stripped)

    for ov_k, ov_v in merged.items():
        if ov_k not in seen:
            out_lines.append(f"{ov_k} {ov_v}")

    return "\r\n".join(out_lines) + "\r\n"


def _parse_registry(raw: bytes, col: int = 0) -> set[str]:
    out: set[str] = set()
    for ln in raw.decode("cp1252", errors="replace").splitlines():
        s = ln.split(";", 1)[0].strip()
        if not s:
            continue
        parts = s.split()
        if len(parts) > col:
            out.add(parts[col].lower())
    return out


def validate_descriptor_refs(mod_desc_files: Dict[str, bytes], stock_desc: Dict[str, bytes]) -> List[str]:
    """Verify every custom UNITS/* and AVIA/* entry only references known desc_common tables."""
    soundschemes = _parse_registry(stock_desc["soundschemes"], 0) | {"none"}
    soundtypes = _parse_registry(stock_desc["soundtypes"], 0) | {"none"}
    shots = _parse_registry(stock_desc["SHOTS\\SHOTS"], 1) | {"none"}
    explosions = _parse_registry(stock_desc["EXPLOSIONS\\EXPLOSIONS"], 1) | {"none"}
    animats = _parse_registry(stock_desc["ANIMAT\\ANIMAT"], 1) | {"none"}
    targettypes = _parse_registry(stock_desc["TARGETTYPES"], 0)
    seltypes = _parse_registry(stock_desc["SELUNITTYPES"], 0)
    groupsel = _parse_registry(stock_desc["groupseltypes"], 0)
    scoretypes = _parse_registry(stock_desc["scoretypes"], 0)
    nations = _parse_registry(stock_desc["nations"], 0)
    units_reg = _parse_registry(mod_desc_files.get("UNITS\\UNITS", stock_desc["UNITS\\UNITS"]), 1)
    avia_reg = _parse_registry(mod_desc_files.get("AVIA\\AVIA", stock_desc["AVIA\\AVIA"]), 1)

    sound_keys = {
        "shot1_sound", "shot1_endburstsound", "shot2_sound", "shot2_endburstsound",
        "movesound", "turnsound", "rotatesound", "fallsound", "idlesound",
        "shot_air_sound", "shot_grn_sound", "startsnd", "endsnd",
    }
    shot_keys = {"shot1_id", "shot2_id", "shot_air_id", "shot_grn_id"}
    anim_keys = {"shot1_animat", "shot2_animat", "shot1_animation", "shot2_animation", "shotanimation"}

    errors: List[str] = []
    for path, raw in mod_desc_files.items():
        if not (path.startswith("UNITS\\") or path.startswith("AVIA\\")) or path in ("UNITS\\UNITS", "AVIA\\AVIA"):
            continue
        for ln in raw.decode("cp1252", errors="replace").splitlines():
            parts = ln.split()
            if len(parts) < 2:
                continue
            key = parts[0].lower()
            val = parts[1].lower()
            if key in sound_keys and val not in soundschemes:
                errors.append(f"{path}: unknown soundscheme {val!r} in '{ln}'")
            elif key == "soundtype" and val not in soundtypes:
                errors.append(f"{path}: unknown soundtype {val!r} in '{ln}'")
            elif key in shot_keys and val not in shots:
                errors.append(f"{path}: unknown shot id {val!r} in '{ln}'")
            elif key in anim_keys and val not in animats:
                errors.append(f"{path}: unknown animat {val!r} in '{ln}'")
            elif key in ("expl1_id", "expl2_id", "explosion") and val not in explosions:
                errors.append(f"{path}: unknown explosion {val!r} in '{ln}'")
            elif key == "targettype" and val not in targettypes:
                errors.append(f"{path}: unknown targettype {val!r}")
            elif key == "seltype" and val not in seltypes:
                errors.append(f"{path}: unknown seltype {val!r}")
            elif key == "groupseltype" and val not in groupsel:
                errors.append(f"{path}: unknown groupseltype {val!r}")
            elif key == "scoretype" and val not in scoretypes:
                errors.append(f"{path}: unknown scoretype {val!r}")
            elif key == "native" and val not in nations:
                errors.append(f"{path}: unknown nation {val!r}")
            elif key in ("crew_unit", "unitform") and val not in units_reg:
                errors.append(f"{path}: unknown unit ref {val!r} for {key}")
            elif key == "planeform" and val not in avia_reg:
                errors.append(f"{path}: unknown avia ref {val!r} for {key}")
    return errors


def build_all() -> List[str]:
    if not (GAME_DIR / "desc_common.sue").is_file():
        raise FileNotFoundError(f"Missing {GAME_DIR / 'desc_common.sue'}")

    desc_items = sue_tool.extract_all(GAME_DIR / "desc_common.sue")
    lng_items = sue_tool.extract_all(GAME_DIR / "lng.sue")

    # Build mod_desc.sue payload
    mod_desc_files: Dict[str, bytes] = {}
    OUT_SRC_DESC.mkdir(parents=True, exist_ok=True)
    (OUT_SRC_DESC / "UNITS").mkdir(parents=True, exist_ok=True)

    custom_ids: List[str] = []
    lng_additions: List[str] = []

    # Parse stock UNITS\UNITS so every custom unit keeps its exact engine class (Guner/Tank/Apc/Plane/etc.)
    stock_units_registry = desc_items["UNITS\\UNITS"].decode("cp1252", errors="replace").splitlines()
    stock_class_by_id: Dict[str, str] = {}
    for ln in stock_units_registry:
        parts = ln.split()
        if len(parts) >= 2:
            stock_class_by_id[parts[1].lower()] = parts[0]

    units_registry_out = list(stock_units_registry)
    existing_unit_ids = set(stock_class_by_id.keys())

    for uid, base_key, disp_name, overrides in CUSTOM_UNIT_SPECS:
        if base_key not in desc_items:
            raise KeyError(f"Base unit template {base_key} not found in desc_common.sue")
        base_id = base_key.split("\\", 1)[1].lower()
        unit_cls = stock_class_by_id.get(base_id)
        if not unit_cls:
            raise KeyError(f"Base unit {base_id} missing from stock UNITS\\UNITS registry")
        if uid.lower() not in existing_unit_ids:
            units_registry_out.append(f"{unit_cls} {uid}")
            existing_unit_ids.add(uid.lower())

        base_txt = desc_items[base_key].decode("cp1252", errors="replace")
        patched = patch_desc_text(base_txt, uid, disp_name, overrides)
        rel = f"UNITS\\{uid}"
        raw = patched.encode("cp1252", errors="replace")
        mod_desc_files[rel] = raw
        (OUT_SRC_DESC / "UNITS" / uid).write_bytes(raw)

        custom_ids.append(uid)
        lng_additions.append(f"UNIT_{uid.upper()}_NAME\t{disp_name}")

    # Register all custom units in overridden UNITS\UNITS master list (read by n2Game_Dll.dll at startup)
    units_reg_raw = ("\r\n".join(units_registry_out) + "\r\n").encode("cp1252")
    mod_desc_files["UNITS\\UNITS"] = units_reg_raw
    (OUT_SRC_DESC / "UNITS" / "UNITS").write_bytes(units_reg_raw)

    # Clone AVIA\spitfire.mk-xvl -> AVIA\iaf_hunter and register in AVIA\AVIA
    if "AVIA\\spitfire.mk-xvl" in desc_items:
        avia_base = desc_items["AVIA\\spitfire.mk-xvl"].decode("cp1252", errors="replace")
        avia_patched = patch_desc_text(
            avia_base,
            "iaf_hunter",
            "IAF Hawker Hunter",
            {
                "unitform": "iaf_hunter",
                "health": "540",
                "flyspeed": "16.50",
                "shot_grn_id": "autocannon",
                "shot_grn_damage": "145",
                "shot_grn_accuracy": "92",
                "shot_grn_maxdistance": "780",
            },
        )
        # Note: AVIA entries do not use name / *name keys; strip them if injected by patch_desc_text
        avia_clean = "\r\n".join(
            ln for ln in avia_patched.splitlines() if not ln.startswith(("name ", "*name "))
        ) + "\r\n"
        (OUT_SRC_DESC / "AVIA").mkdir(parents=True, exist_ok=True)
        avia_raw = avia_clean.encode("cp1252", errors="replace")
        mod_desc_files["AVIA\\iaf_hunter"] = avia_raw
        (OUT_SRC_DESC / "AVIA" / "iaf_hunter").write_bytes(avia_raw)

        stock_avia_registry = desc_items["AVIA\\AVIA"].decode("cp1252", errors="replace").splitlines()
        if not any(ln.split()[-1].lower() == "iaf_hunter" for ln in stock_avia_registry if ln.strip()):
            stock_avia_registry.append("Interceptor iaf_hunter")
        avia_reg_raw = ("\r\n".join(stock_avia_registry) + "\r\n").encode("cp1252")
        mod_desc_files["AVIA\\AVIA"] = avia_reg_raw
        (OUT_SRC_DESC / "AVIA" / "AVIA").write_bytes(avia_reg_raw)

    desc_errors = validate_descriptor_refs(mod_desc_files, desc_items)
    if desc_errors:
        raise ValueError("Invalid descriptor references:\n  " + "\n  ".join(desc_errors))

    # Build full desc.lng for mod_lng.sue (preserving all original 831 lines + our 16 custom names)
    orig_desc_lng = lng_items["desc.lng"].decode("cp1252", errors="replace").rstrip("\r\n")
    full_desc_lng = orig_desc_lng + "\r\n" + "\r\n".join(lng_additions) + "\r\n"
    OUT_SRC_LNG.mkdir(parents=True, exist_ok=True)
    lng_raw = full_desc_lng.encode("cp1252", errors="replace")
    (OUT_SRC_LNG / "desc.lng").write_bytes(lng_raw)

    OUT_DIST.mkdir(parents=True, exist_ok=True)
    sue_tool.pack_dict(mod_desc_files, OUT_DIST / "mod_desc.sue")
    sue_tool.pack_dict({"desc.lng": lng_raw}, OUT_DIST / "mod_lng.sue")

    print(f"Built mod_desc.sue ({len(mod_desc_files)} custom units) -> {OUT_DIST / 'mod_desc.sue'}")
    print(f"Built mod_lng.sue (desc.lng with +{len(lng_additions)} names) -> {OUT_DIST / 'mod_lng.sue'}")
    return custom_ids


if __name__ == "__main__":
    build_all()
