#!/usr/bin/env python3
"""
build_missions.py - Build all 10 historical Forgotten Fronts single-player missions (.ssm)
into missions/dist/ for Sudden Strike: Resource War.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from missions import mission_lib
from mod_units import build_mod
from tools import ssm_tool

GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")
OUT_DIST = ROOT / "missions" / "dist"


def default_players(
    p0_name: str = "Player",
    p1_name: str = "Enemy",
    p0_bomber: str = "b-17c",
    p0_fighter: str = "spitfire.mk-xvl",
    p0_bombs: Tuple[int, int, int] = (2, 2, 180),
    p0_spies: Tuple[int, int, int] = (2, 2, 180),
    p0_trans: Tuple[int, int, int] = (2, 0, 180),
    p0_boxer: Tuple[int, int, int] = (2, 0, 180),
    p0_inter: Tuple[int, int, int] = (2, 0, 180),
    descent_units: List[Tuple[str, int]] = (),
    cargo_units: List[Tuple[str, int]] = (),
    p1_bomber: str = "he-111",
    p1_fighter: str = "bf-109",
) -> List[ssm_tool.PlayerConfig]:
    p0 = ssm_tool.PlayerConfig(
        name=p0_name,
        team=0,
        color_rgb565=0x07EA,  # Green
        nation=0,
        bomber=ssm_tool.PlaneSlot(p0_bomber, p0_bombs[0], p0_bombs[1], p0_bombs[2]),
        spy=ssm_tool.PlaneSlot("audax", p0_spies[0], p0_spies[1], p0_spies[2]),
        transport=ssm_tool.PlaneSlot("c47", p0_trans[0], p0_trans[1], p0_trans[2]),
        boxer=ssm_tool.PlaneSlot("b_c47", p0_boxer[0], p0_boxer[1], p0_boxer[2]),
        interceptor=ssm_tool.PlaneSlot(p0_fighter, p0_inter[0], p0_inter[1], p0_inter[2]),
        descent_units=list(descent_units) if descent_units else [("assam_rifles", 6), ("gurkha_kukri", 4), ("eofficer", 1), ("esmguner", 4)],
        cargo_units=list(cargo_units) if cargo_units else [("ammo.box", 2), ("ammo.box", 2), ("spare.parts", 1), ("ammo.box", 2)],
    )
    p1 = ssm_tool.PlayerConfig(
        name=p1_name,
        team=1,
        color_rgb565=0xF800,  # Red
        nation=1,
        bomber=ssm_tool.PlaneSlot(p1_bomber, 6, 4, 240),
        spy=ssm_tool.PlaneSlot("fw-189", 4, 2, 240),
        transport=ssm_tool.PlaneSlot("ju-52", 4, 0, 240),
        boxer=ssm_tool.PlaneSlot("b_ju-52", 2, 0, 240),
        interceptor=ssm_tool.PlaneSlot(p1_fighter, 6, 0, 180),
    )
    p2 = ssm_tool.PlayerConfig(name="Ally", team=0, color_rgb565=0xFFE0, nation=0)
    p3 = ssm_tool.PlayerConfig(name="Neutral", team=3, color_rgb565=0x001F, nation=0)
    return [p0, p1, p2, p3]


def add_standard_end_triggers(
    m: mission_lib.MissionAssembler,
    win_phrase_id: int,
    loss_phrase_id: int,
    win_cond: List[int],
    win_delay_timer: int = 49,
    loss_delay_timer: int = 48,
) -> None:
    """Attach standard clean Victory & Defeat triggers with autosave & timers."""
    sb = m.scripts
    # Victory
    sb.add(
        sb.c_and(sb.c_time_gt(20), win_cond),
        sb.a_dialog(win_phrase_id) + sb.a_start_timer(win_delay_timer, 4),
    )
    sb.add(sb.c_timer(win_delay_timer), sb.a_victory())

    # Defeat if all player combat troops & vehicles are lost after 15s (utype=3 matches Desert.ssm)
    sb.add(
        sb.c_and(sb.c_time_gt(15), sb.c_units_of_player_lt(0, 1, utype=3)),
        sb.a_dialog(loss_phrase_id) + sb.a_start_timer(loss_delay_timer, 4),
    )
    sb.add(sb.c_timer(loss_delay_timer), sb.a_defeat())


# ===========================================================================
# 1. INDIA 1 - Kohima: The Tennis Court (1944)
# ===========================================================================
def build_india_1(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "mplay" / "(2x2) Jungles.smm")

    m = mission_lib.MissionAssembler(
        "India 1 - Kohima 1944",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="Indian XIV Army",
            p1_name="Japanese 15th Army",
            p0_bomber="mk-lv.mosquito",
            p0_fighter="spitfire.mk-xvl",
            p0_bombs=(2, 2, 240),
            p0_spies=(2, 2, 180),
            p0_trans=(2, 0, 200),
            p0_boxer=(3, 0, 150),
            p0_inter=(2, 0, 180),
            descent_units=[("gurkha_kukri", 5), ("assam_rifles", 6), ("eofficer", 1), ("piat", 3)],
            p1_bomber="g-3m",
            p1_fighter="a-6m",
        ),
        tpl_players,
    )

    m.briefing = (
        "INDIA 1 - KOHIMA: THE TENNIS COURT (April - May 1944)\n"
        "Operation U-Go: The Japanese 31st Division has cut off the Dimapur-Imphal road.\n"
        "Your outnumbered garrison of Assam Rifles, Gurkhas, and British defenders holds\n"
        "Garrison Hill and the Deputy Commissioner's Tennis Court.\n\n"
        "Primary Objectives:\n"
        "1. Hold Garrison Hill (central ridge) against Japanese night & flank assaults.\n"
        "2. Link up with the 5th Indian Division armored relief column from the Northwest.\n"
        "3. Repel the Japanese 31st Division assault and secure the Eastern Airfield ridge.\n"
        "4. Hold the Kohima Field Hospital (South Ridge) & capture the Dimapur Workshop (West Road).\n\n"
        "Hint: Watch for C-47 drops! Holding the Hospital spawns Gurkha squads; the Workshop repairs Lee-Grants!"
    )

    m.phrases = {
        0: "KOHIMA RIDGE, APRIL 1944: Enemy scouts spotted in the jungle! Hold Garrison Hill until 5th Indian Division breaks through from Dimapur!",
        1: "RADIO ALERT: Japanese 31st Division infiltrators are flanking Garrison Hill from the North and South ridges!",
        2: "AIR SUPPLY: RAF C-47 Dakotas inbound over Garrison Hill! Collect the ammunition crates!",
        3: "WARNING: Japanese Chi-Kha tanks and mountain guns are advancing from the East ridge!",
        4: "RELIEF COLUMN ARRIVED: 5th Indian Division M3 Grants and Gurkha Shock Troopers are pushing down the Dimapur Road!",
        5: "VICTORY AT KOHIMA! The 'Stalingrad of the East' is held and the Imphal lifeline is reopened!",
        6: "DEFEAT: Garrison Hill has fallen to the Japanese offensive.",
    }

    # Zones on 256x256 Jungles map (100% verified dry land connected across stock bridges)
    m.zones.paint_circle(1, 96, 144, 14)    # Garrison Hill / Tennis Court (Central-West Island ridge)
    m.zones.paint_circle(2, 64, 52, 16)     # North NW Ridge
    m.zones.paint_circle(3, 48, 226, 14)    # South Highway
    m.zones.paint_circle(4, 162, 152, 14)   # Central-East Ridge (across bridge)
    m.zones.paint_circle(5, 36, 140, 12)    # West Dimapur Road bridge approach

    # Flags for reinforcements (all on verified dry highway approaches)
    m.set_flag(0, 20, 140, owner=16)   # Player relief entry West Dimapur Road
    m.set_flag(1, 196, 52, owner=1)    # Enemy NE
    m.set_flag(2, 220, 138, owner=1)   # Enemy East Ridge
    m.set_flag(3, 216, 226, owner=1)   # Enemy SE Highway

    # Player garrison on dry Central-West Garrison Hill (96, 144)
    m.spawn_squad(["assam_rifles"] * 6 + ["gurkha_kukri"] * 4 + ["eofficer", "cmedic"], 94, 142, player=0, grp=1, expa=40)
    m.spawn_squad(["eguner"] * 6 + ["esmguner"] * 4 + ["piat"] * 3 + ["eminer"] * 2, 100, 146, player=0, grp=1, expa=35)
    m.spawn_unit("25p", 90, 148, player=0, grp=1, direction=8, expa=35)
    m.spawn_unit("17p", 102, 138, player=0, grp=1, direction=8, expa=35)
    m.spawn_unit("vickers.f", 98, 152, player=0, grp=1, direction=8)
    m.spawn_unit("vickers.f", 90, 136, player=0, grp=1, direction=24)
    m.spawn_supply_truck("bedford", 94, 148, player=0, grp=1)
    m.spawn_supply_truck("bedford", 98, 140, player=0, grp=1)
    m.spawn_unit("etanker", 93, 150, player=0, grp=1)

    # Minefields protecting Garrison Hill eastern & southern bridge approaches
    m.paint_minefield(110, 132, 114, 156, mine_type=1, density=0.35, seed=11)
    m.paint_minefield(88, 159, 108, 163, mine_type=1, density=0.30, seed=12)

    # Enemy Wave 1 (Central-East across river & South Highway pickets)
    m.spawn_squad(["jguner"] * 8 + ["jsmguner"] * 4 + ["jmortar"] * 2 + ["jofficer"], 162, 150, player=1, grp=10, direction=24, expa=25)
    m.spawn_squad(["jguner"] * 8 + ["jsmguner"] * 4 + ["kamikaze"] * 2 + ["jofficer"], 50, 222, player=1, grp=11, direction=0, expa=25)

    # Enemy Garrison at East Ridge (grp 12)
    m.spawn_squad(["jguner"] * 8 + ["jhmg"] * 2 + ["jofficer"], 220, 138, player=1, grp=12, direction=24, expa=30)
    m.spawn_unit("75mount", 216, 144, player=1, grp=12, direction=24)
    m.spawn_unit("75mount", 216, 132, player=1, grp=12, direction=24)
    m.spawn_unit("type.88", 226, 138, player=1, grp=12, direction=24)
    m.spawn_unit("2597.chi-kha", 212, 136, player=1, grp=12, direction=24)
    m.spawn_unit("2597.chi-kha", 212, 140, player=1, grp=12, direction=24)

    # Enemy support waves (blocks 0, 1) & Player 5th Indian Div Relief (block 2)
    m.add_support_convoy(0, [("jguner", 13, 10), ("jsmguner", 13, 6), ("kamikaze", 13, 2), ("jofficer", 13, 1)], player=1, expa=30)
    m.add_support_convoy(1, [("2597.chi-kha", 14, 3), ("ho-ni", 14, 2), ("jguner", 14, 8), ("jats", 14, 2)], player=1, expa=30)
    m.add_support_convoy(
        2,
        [("india_lee_grant", 2, 4), ("stuart", 2, 2), ("gurkha_kukri", 2, 8), ("assam_rifles", 2, 8), ("eofficer", 2, 2)],
        player=0,
        expa=45,
        include_ammo_truck="bedford",
    )

    m.groups = {
        10: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 2, "zone2": 1},
        11: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 3, "zone2": 1},
        12: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 4, "zone2": 4},
        13: {"ai": ssm_tool.AI_SOLD_FOLLOW, "zone1": 1, "zone2": 1},
        14: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 75) + sb.a_start_timer(2, 140) + sb.a_start_timer(3, 220) + sb.a_start_timer(4, 310))
    # 1:15 - First flank assault
    sb.add(sb.c_timer(1), sb.a_phrase(1) + sb.a_set_ai(10, ssm_tool.AI_SOLD_FOLLOW, 1, 1) + sb.a_set_ai(11, ssm_tool.AI_SOLD_FOLLOW, 1, 1) + sb.a_send_reinf(1, 0, 1, 2, 0))
    # 2:20 - C-47 supply drop over Garrison Hill
    sb.add(sb.c_timer(2), sb.a_phrase(2) + sb.a_send_planes(0, ssm_tool.PLANE_SUPPLY, 2, 1, 0))
    # 3:40 - Armor + Mountain Gun counterattack
    sb.add(sb.c_timer(3), sb.a_phrase(3) + sb.a_send_reinf(1, 1, 2, 1, 0))
    # 5:10 - 5th Indian Division M3 Grants + Gurkha relief!
    sb.add(sb.c_timer(4), sb.a_autosave() + sb.a_camera(5) + sb.a_dialog(4) + sb.a_send_reinf(0, 2, 0, 5, 0))

    # Capturable Field Hospital (South Garrison Ridge) & Dimapur Road Repair Workshop
    m.add_capturable_facility(
        name="Kohima Aid Hospital",
        tx=96, ty=170,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=324,
        unit_specs=[("assam_rifles", 3), ("gurkha_kukri", 2), ("eguner", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=20, zone_radius=4, expa=40,
        capture_text="Kohima Field Hospital secured! Recovered Indian & Gurkha troops will muster here.",
        lost_text="Warning: Enemy troops inside Kohima Field Hospital! Clear them to resume medical reinforcements!",
        spawn_text="Kohima Hospital: Recovered infantry & medics are ready for duty!",
    )
    m.add_capturable_facility(
        name="Dimapur Road Workshop",
        tx=15, ty=160,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("india_lee_grant", 1), ("piat", 2), ("eminer", 1)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=5, expa=45,
        capture_text="Dimapur Repair Workshop is ours! Repaired M3 Lee-Grants & PIAT teams will deploy shortly.",
        lost_text="We lost the Dimapur Repair Workshop!",
        spawn_text="Dimapur Workshop: Repaired M3 Lee-Grant tank & PIAT team deployed!",
    )

    add_standard_end_triggers(m, 5, 6, sb.c_units_of_player_lt(1, 4, utype=3))
    m.build_ssm(OUT_DIST / "India 1 - Kohima 1944.ssm")


# ===========================================================================
# 2. INDIA 2 - Asal Uttar: Patton Nagar (1965)
# ===========================================================================
def build_india_2(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "mplay" / "(2x2) Two Rivers.smm")
    m = mission_lib.MissionAssembler(
        "India 2 - Asal Uttar 1965",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="Indian 4th Mtn & 2nd Armd",
            p1_name="Pakistani 1st Armd Div",
            p0_fighter="iaf_hunter",
            p0_bombs=(2, 2, 200),
            p0_inter=(2, 0, 180),
        ),
        tpl_players,
    )

    m.briefing = (
        "INDIA 2 - ASAL UTTAR: 'PATTON NAGAR' (8 - 10 September 1965)\n"
        "Khem Karan Sector, Punjab: Outnumbered Indian Centurions, AMX-13s, and\n"
        "106mm RCL Jeeps must lure the heavy M48 Pattons across the canal bridges\n"
        "into a U-shaped ambush inside the flooded sugarcane fields!\n\n"
        "Primary Objectives:\n"
        "1. Lure the enemy armored spearhead into the central Horseshoe Trap.\n"
        "2. Ambush the column with concealed 106mm RCL Jeeps & Centurion crossfire.\n"
        "3. Destroy the enemy armored regiments and recapture the western crossing.\n"
        "4. Hold the Asal Uttar Field Hospital (West Horseshoe) & capture Chima Workshop (Zone 2 North).\n\n"
        "Hint: Keep 106mm RCL Jeeps behind cover - capturing Chima Workshop repairs extra Centurions!"
    )

    m.phrases = {
        0: "ASAL UTTAR, SEPT 1965: Pakistani M48 Pattons are rolling east across the canal! Prepare your U-shaped ambush in the center!",
        1: "THEY TOOK THE BAIT! Canal sluices breached - water is flooding the fields! Ambush teams, OPEN FIRE!",
        2: "CQMH ABDUL HAMID'S RCL JEEP TEAM & CENTURION FLANKERS UNLEASHED FROM THE SUGARCANE!",
        3: "ENEMY RESERVE WAVE: Additional Pattons and Chaffees crossing from the Northwest!",
        4: "IAF HAWKER HUNTERS CLEARED FOR CLOSE AIR SUPPORT!",
        5: "PATTON NAGAR! The enemy 1st Armoured Division is shattered across the fields!",
        6: "DEFEAT: Our armored line at Asal Uttar has collapsed.",
    }

    # 128x128 Two Rivers: rivers at x~32 and x~96, bridges at y=15,26,33,104,105,116
    m.zones.paint_circle(1, 64, 64, 16)    # Central Horseshoe Trap
    m.zones.paint_circle(2, 64, 24, 12)    # North sugarcane flank
    m.zones.paint_circle(3, 64, 104, 12)   # South sugarcane flank
    m.zones.paint_circle(4, 16, 40, 12)    # West bank enemy staging
    m.zones.paint_circle(5, 114, 64, 10)   # East bank Indian HQ (dry)

    m.set_flag(0, 116, 105, owner=16)  # East Indian entry aligned with East Bridge (99,105)
    m.set_flag(1, 64, 14, owner=16)    # North ambush entry
    m.set_flag(2, 14, 26, owner=1)     # NW enemy entry aligned with West North Bridge (34,26)
    m.set_flag(3, 14, 104, owner=1)    # SW enemy entry aligned with West South Bridge (32,104)

    # Player Central Horseshoe + East Reserve
    m.spawn_unit("centurion_mk7", 68, 50, player=0, grp=1, direction=24, expa=45)
    m.spawn_unit("centurion_mk7", 72, 64, player=0, grp=1, direction=24, expa=45)
    m.spawn_unit("centurion_mk7", 68, 78, player=0, grp=1, direction=24, expa=45)
    m.spawn_unit("amx_13_in", 60, 44, player=0, grp=1, direction=20, expa=40)
    m.spawn_unit("amx_13_in", 60, 84, player=0, grp=1, direction=28, expa=40)
    m.spawn_unit("rcl_jeep_106", 54, 48, player=0, grp=1, direction=20, expa=60)
    m.spawn_unit("rcl_jeep_106", 54, 80, player=0, grp=1, direction=28, expa=60)
    m.spawn_squad(["punjab_rifle"] * 8 + ["gurkha_kukri"] * 4 + ["eofficer", "eminer", "cmedic"], 62, 64, player=0, grp=1, expa=35)
    m.spawn_unit("25p", 82, 58, player=0, grp=1, direction=24)
    m.spawn_unit("25p", 82, 70, player=0, grp=1, direction=24)
    m.spawn_supply_truck("bedford", 76, 62, player=0, grp=1)
    m.spawn_unit("etanker", 78, 66, player=0, grp=1)

    # Enemy West Bank Vanguard (pushing into central trap)
    for y in [34, 42, 64, 86]:
        m.spawn_unit("m48_patton", 20, y, player=1, grp=10, direction=8, expa=30)
        m.spawn_unit("chaffee", 24, y + 3, player=1, grp=10, direction=8, expa=25)
    m.spawn_squad(["aguner"] * 8 + ["asmguner"] * 4 + ["aofficer"], 18, 56, player=1, grp=10, direction=8, expa=25)

    # Enemy Rear Guards on West Bank
    m.spawn_unit("m48_patton", 14, 72, player=1, grp=11, direction=8, expa=30)
    m.spawn_unit("sherman.lll", 16, 46, player=1, grp=11, direction=8, expa=25)
    m.spawn_unit("m1a1", 12, 62, player=1, grp=11, direction=8)

    # Reinforcements
    m.add_support_convoy(0, [("rcl_jeep_106", 2, 3), ("centurion_mk7", 2, 2), ("gurkha_kukri", 2, 6)], player=0, expa=55, include_ammo_truck="bedford")
    m.add_support_convoy(1, [("m48_patton", 12, 4), ("chaffee", 12, 2), ("aguner", 12, 6)], player=1, expa=30)
    m.add_support_convoy(2, [("centurion_mk7", 3, 2), ("amx_13_in", 3, 3), ("punjab_rifle", 3, 6)], player=0, expa=45)
    m.add_support_convoy(3, [("m48_patton", 13, 3), ("chaffee", 13, 2), ("asmguner", 13, 6)], player=1, expa=30)

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        11: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 4, "zone2": 4},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        13: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 130) + sb.a_start_timer(2, 210) + sb.a_start_timer(3, 290) + sb.a_start_timer(4, 150))
    # Surprise 1: When enemy enters Horseshoe Trap Zone 1 (or timer 1 fallback)
    sb.add(
        sb.c_or(sb.c_units_in_loc_player_gt(1, 1, 2), sb.c_timer(1)),
        sb.a_autosave() + sb.a_dialog(1) + sb.a_phrase(2) + sb.a_send_reinf(0, 0, 1, 2, 0),
    )
    # Wave 2 Enemy + IAF air support unlocked
    sb.add(sb.c_timer(2), sb.a_phrase(3) + sb.a_send_reinf(1, 1, 2, 1, 0) + sb.a_phrase(4) + sb.a_add_planes(0, ssm_tool.PLANE_FIGHTER, 2))
    # SW Flanking enemy armor column across South West Bridge
    sb.add(sb.c_timer(4), sb.a_send_reinf(1, 3, 3, 1, 0))
    # Indian East Counterattack reinforcement
    sb.add(sb.c_timer(3), sb.a_send_reinf(0, 2, 0, 1, 0))

    # Capturable Asal Uttar Field Hospital & Chima Armored Workshop
    m.add_capturable_facility(
        name="Asal Uttar Field Hospital",
        tx=47, ty=67,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        unit_specs=[("punjab_rifle", 3), ("gurkha_kukri", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=20, max_alive=18, zone_radius=4, expa=40,
        capture_text="The Asal Uttar Hospital is ours! Recovered Punjab & Gurkha soldiers will reinforce us.",
        lost_text="We lost the Asal Uttar Field Hospital!",
        spawn_text="Hospital Reinforcements: Recovered Punjab & Gurkha troops reporting!",
    )
    m.add_capturable_facility(
        name="Chima Armored Workshop",
        tx=66, ty=21,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("centurion_mk7", 1), ("rcl_jeep_106", 1)],
        period_sec=95, first_delay_sec=25, max_alive=8, zone_radius=4, expa=50,
        capture_text="Chima Repair Workshop is under our control! Centurions & RCL Jeeps will be repaired here.",
        lost_text="We lost the Chima Armored Workshop!",
        spawn_text="Chima Workshop: Repaired Centurion Mk.7 & 106mm RCL Jeep deployed!",
    )

    add_standard_end_triggers(m, 5, 6, sb.c_units_of_player_lt(1, 3, utype=3))
    m.build_ssm(OUT_DIST / "India 2 - Asal Uttar 1965.ssm")


# ===========================================================================
# 3. INDIA 3 - Longewala: Hold Until Dawn (1971)
# ===========================================================================
def build_india_3(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "single" / "Desert.ssm")
    m = mission_lib.MissionAssembler(
        "India 3 - Longewala 1971",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="23 Punjab & IAF",
            p1_name="Pakistani 18th Div",
            p0_bomber="mk-lv.mosquito",
            p0_fighter="iaf_hunter",
            p0_bombs=(0, 2, 180),
            p0_inter=(0, 0, 180),
            p1_bomber="b-17c",
            p1_fighter="bf-109",
        ),
        tpl_players,
    )

    m.briefing = (
        "INDIA 3 - LONGEWALA: HOLD UNTIL DAWN (4 - 7 December 1971)\n"
        "Thar Desert, Rajasthan: Major Kuldip Singh Chandpuri's lone company of\n"
        "23rd Punjab (~120 men) with a jeep-mounted 106mm RCL gun and mortars\n"
        "must stall an entire Pakistani Type-59 & Sherman armored regiment until dawn!\n\n"
        "Primary Objectives:\n"
        "1. Defend the Longewala dune post until Dawn breaks (6-minute countdown).\n"
        "2. At Dawn, coordinate IAF Hawker Hunter air strikes & AMX-13 counterattacks\n"
        "   to destroy the enemy armored column.\n"
        "3. Defend the Longewala Aid Hospital (in post) & capture the North Desert Workshop.\n\n"
        "Hint: Hold the northwest ridge, defend your Field Hospital, and send a squad to take the North Workshop!"
    )

    m.phrases = {
        0: "LONGEWALA POST, NIGHT OF 4 DEC 1971: Enemy armor is advancing in the dark! Hold this dune until Dawn brings the IAF Hunters!",
        1: "ENEMY PROBE! Type-59 tanks spotted approaching from the South dunes!",
        2: "DECOY WIRE WORKED! The enemy mistook our hasty wire for a dense minefield and halted - pound them with mortars!",
        3: "FLANKING ALERT: Enemy armor attempting an eastern sweep around the post!",
        4: "DAWN BREAKS! IAF HAWKER HUNTERS ROARING OUT OF JAISALMER + AMX-13 RELIEF ARRIVING!",
        5: "VICTORY AT LONGEWALA! The Thar Desert is littered with burning enemy armor!",
        6: "DEFEAT: Longewala Post has fallen before Dawn.",
    }

    m.zones.paint_circle(1, 44, 36, 14)   # Longewala Post
    m.zones.paint_circle(2, 66, 76, 16)   # Central Desert Track
    m.zones.paint_circle(3, 94, 38, 12)   # Eastern Dune Flank (dry open desert)

    m.set_flag(0, 118, 28, owner=16)  # East Indian relief entry
    m.set_flag(1, 56, 120, owner=1)   # South enemy armor entry
    m.set_flag(2, 114, 118, owner=1)  # SE enemy entry

    # Player garrison on Longewala Post (x=44, y=36)
    m.spawn_squad(["punjab_rifle"] * 10 + ["eofficer"] * 2 + ["eminer"] * 2 + ["cmedic"], 44, 36, player=0, grp=1, direction=12, expa=50)
    m.spawn_unit("rcl_jeep_106", 48, 38, player=0, grp=1, direction=12, expa=65)
    m.spawn_unit("rcl_jeep_106", 40, 40, player=0, grp=1, direction=14, expa=65)
    m.spawn_unit("82mm", 42, 33, player=0, grp=1, direction=12)
    m.spawn_unit("82mm", 46, 33, player=0, grp=1, direction=12)
    m.spawn_unit("vickers.f", 45, 42, player=0, grp=1, direction=12)
    m.spawn_unit("vickers.f", 39, 36, player=0, grp=1, direction=14)
    m.spawn_supply_truck("bedford", 41, 31, player=0, grp=1)

    # Sparse defensive minefield south of post
    m.paint_minefield(34, 48, 58, 54, mine_type=1, density=0.35, seed=71)

    # Enemy initial vanguard in far south + small scout picket guarding North Workshop (64, 9)
    for x in [48, 58, 68, 78]:
        m.spawn_unit("type_59", x, 108, player=1, grp=10, direction=28, expa=25)
    m.spawn_squad(["rguner"] * 8 + ["rsmguner"] * 4 + ["rofficer"], 62, 112, player=1, grp=10, direction=28, expa=20)
    m.spawn_unit("type_59", 68, 12, player=1, grp=13, direction=24, expa=25)
    m.spawn_squad(["rsmguner"] * 4, 65, 13, player=1, grp=13, direction=24, expa=20)

    # Support waves
    m.add_support_convoy(0, [("type_59", 11, 4), ("sherman.lll", 11, 2), ("rguner", 11, 8)], player=1, expa=25)
    m.add_support_convoy(1, [("type_59", 12, 3), ("rsmguner", 12, 8), ("rofficer", 12, 1)], player=1, expa=25)
    m.add_support_convoy(2, [("amx_13_in", 2, 4), ("rcl_jeep_106", 2, 2), ("punjab_rifle", 2, 6)], player=0, expa=50, include_ammo_truck="bedford")

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 2, "zone2": 1},
        11: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 3, "zone2": 1},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        13: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 57, "zone2": 57},
    }

    sb = m.scripts
    # 6 minute countdown (360s) to Dawn!
    sb.add(sb.c_mist(), sb.a_set_cell(0, 0) + sb.a_camera(1) + sb.a_dialog(0) + sb.a_countdown(360) + sb.a_start_timer(1, 55) + sb.a_start_timer(2, 145) + sb.a_start_timer(3, 225) + sb.a_start_timer(4, 360))
    sb.add(sb.c_timer(1), sb.a_phrase(1) + sb.a_send_reinf(1, 0, 1, 2, 0))
    sb.add(sb.c_timer(2), sb.a_phrase(2))
    sb.add(sb.c_timer(3), sb.a_phrase(3) + sb.a_send_reinf(1, 1, 2, 3, 0))
    # DAWN! IAF Hunter strikes + AMX-13 counterattack + set Dawn flag cell 0 = 1
    sb.add(
        sb.c_timer(4),
        sb.a_autosave()
        + sb.a_set_cell(0, 1)
        + sb.a_dialog(4)
        + sb.a_add_planes(0, ssm_tool.PLANE_FIGHTER, 4)
        + sb.a_add_planes(0, ssm_tool.PLANE_BOMBER, 3)
        + sb.a_send_planes(0, ssm_tool.PLANE_FIGHTER, 2, 2, 0)
        + sb.a_send_planes(0, ssm_tool.PLANE_FIGHTER, 2, 1, 0)
        + sb.a_send_reinf(0, 2, 0, 1, 0)
        + sb.a_set_ai(10, ssm_tool.AI_TANK_GUARD, 2, 2)
        + sb.a_set_ai(11, ssm_tool.AI_TANK_GUARD, 3, 3),
    )

    add_standard_end_triggers(m, 5, 6, sb.c_and(sb.c_cell_eq(0, 1), sb.c_units_of_player_lt(1, 3, utype=3)))

    # Capturable Longewala Post Aid Hospital & Northern Mechanical Workshop
    m.add_capturable_facility(
        name="Longewala Field Hospital",
        tx=38, ty=38,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        unit_specs=[("punjab_rifle", 3), ("rcl_jeep_106", 1), ("cmedic", 1)],
        period_sec=75, first_delay_sec=20, max_alive=16, zone_radius=4, expa=45,
        capture_text="Longewala Field Hospital operational! Wounded Punjab riflemen & RCL crews returning to duty.",
        lost_text="Warning: Enemy armor inside the Longewala Aid Hospital!",
        spawn_text="Longewala Hospital: Recovered Punjab Rifles & 106mm RCL team reporting!",
    )
    m.add_capturable_facility(
        name="Northern Desert Workshop",
        tx=64, ty=9,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("amx_13_in", 1), ("rcl_jeep_106", 1)],
        period_sec=90, first_delay_sec=25, max_alive=8, zone_radius=4, expa=45,
        capture_text="Northern Mechanical Workshop captured! Extra AMX-13 light tanks & RCL Jeeps will deploy here.",
        lost_text="We lost the Northern Desert Workshop!",
        spawn_text="Desert Workshop: Repaired AMX-13 tank & RCL Jeep rolled out!",
    )

    m.build_ssm(OUT_DIST / "India 3 - Longewala 1971.ssm")


# ===========================================================================
# 4. ISRAEL 1 - Abu-Ageila: Night Combined Arms (1967)
# ===========================================================================
def build_israel_1(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "single" / "DesertEndeavour.ssm")

    m = mission_lib.MissionAssembler(
        "Israel 1 - Abu-Ageila 1967",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="IDF Ugda 38",
            p1_name="Egyptian 2nd Div",
            p0_bomber="b-17c",
            p0_fighter="spitfire.mk-xvl",
            p0_bombs=(2, 2, 200),
            p0_trans=(2, 0, 200),
            descent_units=[("esmguner", 6), ("asmguner", 6), ("bazooka", 3), ("aofficer", 1)],
        ),
        tpl_players,
    )

    m.briefing = (
        "ISRAEL 1 - ABU-AGEILA: NIGHT COMBINED ARMS (5 - 6 June 1967)\n"
        "Sinai Peninsula: Break the heavily fortified Umm-Katef / Abu-Ageila defensive\n"
        "complex using Maj. Gen. Sharon's synchronized combined-arms doctrine:\n"
        "helicopter paratroops hitting rear artillery, sappers clearing mines, and\n"
        "Super Shermans & Centurions enveloping the fortified ridges!\n\n"
        "Primary Objectives:\n"
        "1. Silence the Egyptian rear artillery batteries behind the central ridge.\n"
        "2. Clear the mine belts and capture the Umm-Katef crossroads.\n"
        "3. Defeat the Egyptian armored counterattack from the southern desert.\n"
        "4. Capture the Negev Repair Workshop (NE) & Umm-Katef Field Hospital for ongoing reinforcements."
    )

    m.phrases = {
        0: "ABU-AGEILA, JUNE 1967: Night assault begins! Send sappers forward to clear mine lanes while paratroops hit their rear artillery!",
        1: "VERTICAL ENVELOPMENT: IDF Paratroopers have landed behind the western ridge! Strike the Egyptian artillery park!",
        2: "WARNING: Egyptian T-34-85s and SU-85s launching an armored counter-thrust from the South!",
        3: "REINFORCEMENTS: Second Super Sherman & Centurion column rolling in from the East!",
        4: "ABU-AGEILA BREACHED! The gateway to central Sinai lies wide open!",
        5: "DEFEAT: Ugda 38 has been repelled before Umm-Katef.",
    }

    m.zones.paint_circle(1, 218, 128, 16)  # East IDF assembly
    m.zones.paint_circle(2, 136, 118, 18)  # Central Umm-Katef crossroads
    m.zones.paint_circle(3, 98, 102, 14)   # West rear artillery park (dry Sinai mainland)
    m.zones.paint_circle(4, 150, 220, 16)  # South Egyptian tank counterattack

    m.set_flag(0, 244, 128, owner=16)
    m.set_flag(1, 148, 248, owner=1)

    # Player IDF force in East
    for i, y in enumerate([114, 122, 130, 138]):
        m.spawn_unit("super_sherman", 214, y, player=0, grp=1, direction=24, expa=45)
        m.spawn_unit("centurion_mk7", 224, y, player=0, grp=1, direction=24, expa=45)
    m.spawn_squad(["esmguner"] * 8 + ["asmguner"] * 6 + ["eminer"] * 4 + ["bazooka"] * 3 + ["aofficer"] * 2 + ["cmedic"], 218, 128, player=0, grp=1, expa=40)
    m.spawn_supply_truck("gmc.cckw.353", 230, 124, player=0, grp=1)
    m.spawn_supply_truck("gmc.cckw.353", 230, 132, player=0, grp=1)
    m.spawn_unit("atanker", 234, 128, player=0, grp=1)

    # Mine belt east of Umm-Katef
    m.paint_minefield(172, 92, 180, 164, mine_type=2, density=0.35, seed=67)

    # Egyptian defenders at Umm-Katef (Zone 2) & West Artillery (Zone 3)
    m.spawn_squad(["rguner"] * 12 + ["rhmg"] * 3 + ["rats"] * 3 + ["rofficer"] * 2, 138, 118, player=1, grp=10, direction=8, expa=25)
    m.spawn_unit("t-34-85", 132, 110, player=1, grp=10, direction=8)
    m.spawn_unit("t-34-85", 134, 128, player=1, grp=10, direction=8)
    m.spawn_unit("zis-3", 146, 114, player=1, grp=10, direction=8)
    m.spawn_unit("zis-3", 146, 124, player=1, grp=10, direction=8)

    # Rear artillery park (Zone 3 on connected Sinai mainland)
    for ay in [94, 102, 110]:
        m.spawn_unit("d-1", 96, ay, player=1, grp=11, direction=8)
    m.spawn_squad(["rguner"] * 6 + ["rsmguner"] * 4, 102, 102, player=1, grp=11, direction=8)

    # Support waves: Player C-47 Para drop via script + Eastern armor + Enemy South counterattack
    m.add_support_convoy(0, [("t-34-85", 12, 4), ("su-85", 12, 2), ("ba64", 12, 2), ("rsmguner", 12, 8)], player=1, expa=25)
    m.add_support_convoy(1, [("super_sherman", 2, 3), ("centurion_mk7", 2, 2), ("esmguner", 2, 8)], player=0, expa=45, include_ammo_truck="gmc.cckw.353")

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 2, "zone2": 2},
        11: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 3, "zone2": 3},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 2, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 75) + sb.a_start_timer(2, 240))
    # 1:15 - Paratroop drop over Zone 3!
    sb.add(sb.c_timer(1), sb.a_camera(3) + sb.a_phrase(1) + sb.a_send_planes(0, ssm_tool.PLANE_TRANSPORT, 2, 3, 0))
    # When player reaches central Zone 2 -> Egyptian armored counterattack from South
    sb.add(sb.c_units_in_loc_player_gt(0, 2, 2), sb.a_autosave() + sb.a_phrase(2) + sb.a_send_reinf(1, 0, 1, 2, 0))
    # 4:00 - Second IDF armor echelon arrives from East
    sb.add(sb.c_timer(2), sb.a_phrase(3) + sb.a_send_reinf(0, 1, 0, 2, 0))

    # Capturable Sinai Oasis Hospital (Umm-Katef center) & Northern Negev Workshop
    m.add_capturable_facility(
        name="Umm-Katef Field Hospital",
        tx=144, ty=115,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        unit_specs=[("esmguner", 3), ("asmguner", 2), ("bazooka", 1), ("cmedic", 1)],
        period_sec=80, first_delay_sec=25, max_alive=18, zone_radius=4, expa=45,
        capture_text="Umm-Katef Field Hospital is under IDF control! Recovered infantry & AT teams will join you.",
        lost_text="We lost the Umm-Katef Field Hospital!",
        spawn_text="Sinai Hospital: Recovered infantry & bazooka team ready for battle!",
    )
    m.add_capturable_facility(
        name="Negev Forward Workshop",
        tx=227, ty=30,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("super_sherman", 1), ("centurion_mk7", 1)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=5, expa=45,
        capture_text="Forward Armor Workshop secured! Repaired Super Shermans & Centurions will roll out periodically.",
        lost_text="We lost the Forward Armor Workshop!",
        spawn_text="Armor Workshop: Repaired Super Sherman & Centurion Mk.7 deployed!",
    )

    add_standard_end_triggers(m, 4, 5, sb.c_units_of_player_lt(1, 4, utype=3))
    m.build_ssm(OUT_DIST / "Israel 1 - Abu-Ageila 1967.ssm")


# ===========================================================================
# 5. ISRAEL 2 - Valley of Tears: Golan Stand (1973)
# ===========================================================================
def build_israel_2(base_unames, custom_ids, cat, tpl_players):
    # Custom-sculpted 128x128 Golan volcanic ridge + anti-tank ditch + southern tank valley
    terrain = mission_lib.create_desert_terrain(
        GAME_DIR / "maps" / "single" / "Desert.ssm",
        size=128,
        seed=1973,
        ridge_rects=[
            (6, 20, 34, 34), (44, 20, 82, 34), (92, 20, 122, 34),
            (6, 46, 36, 52), (48, 46, 80, 52), (92, 46, 122, 52),
            (4, 96, 22, 122), (106, 96, 124, 122),
        ],
        fort_boxes=[(22, 22, 40, 34), (86, 22, 106, 34)],
        road_corridors=[(35, 10, 43, 120), (83, 10, 91, 120), (10, 10, 118, 22), (10, 56, 118, 122)],
        crater_zones=[(20, 54, 108, 92, 38)],
        road_splines=[
            [(10, 16), (40, 14), (64, 17), (88, 15), (118, 16)],
            [(39, 14), (37, 42), (41, 68), (38, 96), (39, 122)],
            [(87, 15), (89, 44), (85, 72), (88, 98), (87, 122)],
            [(14, 66), (40, 62), (64, 65), (88, 63), (114, 66)],
        ],
        extra_doms=[(38, 22), (44, 24), (86, 22), (91, 24), (60, 18), (68, 18)],
    )

    m = mission_lib.MissionAssembler(
        "Israel 2 - Valley of Tears 1973",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="IDF 7th Armored Bde",
            p1_name="Syrian 7th Div & Armor",
            p0_fighter="spitfire.mk-xvl",
            p0_inter=(2, 0, 180),
        ),
        tpl_players,
    )

    m.briefing = (
        "ISRAEL 2 - VALLEY OF TEARS (6 - 9 October 1973)\n"
        "Golan Heights: Lt. Col. Avigdor Kahalani's outnumbered Centurion 'Sho't Kal'\n"
        "tanks hold the northern volcanic ramparts above an anti-tank ditch while\n"
        "hundreds of Syrian T-55s surge across the valley floor.\n\n"
        "Primary Objectives:\n"
        "1. Hold the Northern Golan Ridge (Zones 1 & 2) until reserve armor arrives (6-min timer).\n"
        "2. Protect your ammo supply trucks behind the ridge and destroy surviving Syrian tanks.\n"
        "3. Hold Booster Ridge Field Hospital (West) & Hermonit Tank Workshop (East) for steady reinforcements.\n\n"
        "Hint: Keep Sho't Kals supplied and hold the Field Hospital & Tank Workshop to replace battle losses!"
    )

    m.phrases = {
        0: "GOLAN HEIGHTS, OCT 1973: Massive Syrian armored columns advancing up the valley! Hold the Booster Ridge until reserves arrive!",
        1: "WAVE 1: Syrian T-55 regiments advancing on both the West and East crossing gaps!",
        2: "AMMUNITION CONVOY: Supply trucks and repair crews racing up the northern ridge road!",
        3: "CRITICAL PUSH: Enemy Syrian T-55s and artillery pressing hard against the ridge line!",
        4: "RESERVES ARRIVED! Fresh Sho't Kal and Super Sherman tanks hitting the Syrian flank - counterattack!",
        5: "VICTORY AT THE VALLEY OF TEARS! The northern Golan line held against impossible odds!",
        6: "DEFEAT: The Syrian armored spearhead broke through the Golan Ridge.",
    }

    m.zones.paint_circle(1, 39, 28, 12)  # West Ridge Rampart Gap
    m.zones.paint_circle(2, 87, 28, 12)  # East Ridge Rampart Gap
    m.zones.paint_circle(3, 64, 78, 20)  # Valley Floor kill zone

    m.set_flag(0, 12, 14, owner=16)   # NW IDF Reserve entry
    m.set_flag(1, 116, 14, owner=16)  # NE Supply entry
    m.set_flag(2, 38, 120, owner=1)   # SW Syrian entry
    m.set_flag(3, 88, 120, owner=1)   # SE Syrian entry

    # Player Sho't Kal hull-down tanks & infantry on Northern Ridge
    for tx in [36, 40, 44, 82, 86, 90]:
        m.spawn_unit("shot_kal", tx, 30, player=0, grp=1, direction=16, expa=65)
    m.spawn_squad(["esmguner"] * 8 + ["bazooka"] * 4 + ["eofficer"] * 2 + ["cmedic"], 62, 16, player=0, grp=1, direction=16, expa=50)
    m.spawn_unit("humber", 54, 16, player=0, grp=1, direction=16)
    m.spawn_unit("humber", 70, 16, player=0, grp=1, direction=16)
    m.spawn_supply_truck("bedford", 44, 14, player=0, grp=1)
    m.spawn_supply_truck("bedford", 82, 14, player=0, grp=1)
    m.spawn_unit("morris.c8", 64, 13, player=0, grp=1)
    m.spawn_unit("etanker", 60, 13, player=0, grp=1)

    m.paint_minefield(32, 54, 46, 58, mine_type=2, density=0.30, seed=1973)
    m.paint_minefield(80, 54, 94, 58, mine_type=2, density=0.30, seed=1974)

    # Initial Syrian Vanguard
    for tx in [34, 42, 82, 90]:
        m.spawn_unit("t55_sy", tx, 94, player=1, grp=10, direction=0, expa=25)
    m.spawn_unit("ba64", 62, 90, player=1, grp=10, direction=0)
    m.spawn_squad(["rguner"] * 8 + ["rsmguner"] * 4, 62, 98, player=1, grp=10, direction=0)

    m.add_support_convoy(0, [("t55_sy", 11, 5), ("rsmguner", 11, 8), ("rofficer", 11, 1)], player=1, expa=30)
    m.add_support_convoy(1, [("t55_sy", 12, 5), ("su-85", 12, 2), ("rguner", 12, 6)], player=1, expa=30)
    m.add_support_convoy(2, [("bedford", 2, 2), ("morris.c8", 2, 1)], player=0, expa=40, include_ammo_truck="bedford")
    m.add_support_convoy(3, [("shot_kal", 3, 4), ("super_sherman", 3, 2), ("esmguner", 3, 6)], player=0, expa=60)

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 2},
        11: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 3},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 2, "zone2": 3},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_set_cell(0, 0) + sb.a_camera(1) + sb.a_dialog(0) + sb.a_countdown(360) + sb.a_start_timer(1, 50) + sb.a_start_timer(2, 145) + sb.a_start_timer(3, 220) + sb.a_start_timer(4, 360))
    sb.add(sb.c_timer(1), sb.a_phrase(1) + sb.a_send_reinf(1, 0, 2, 1, 0))
    sb.add(sb.c_timer(2), sb.a_phrase(2) + sb.a_send_reinf(0, 2, 1, 2, 0))
    sb.add(sb.c_timer(3), sb.a_phrase(3) + sb.a_send_reinf(1, 1, 3, 2, 0))
    sb.add(sb.c_timer(4), sb.a_autosave() + sb.a_set_cell(0, 1) + sb.a_dialog(4) + sb.a_send_reinf(0, 3, 0, 3, 0))

    # Capturable Golan Field Hospital (West Plateau) & Hermonit Tank Workshop (East)
    m.add_capturable_facility(
        name="Booster Ridge Field Hospital",
        tx=26, ty=16,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=323,
        unit_specs=[("esmguner", 3), ("bazooka", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=18, zone_radius=4, expa=50,
        capture_text="Booster Ridge Hospital is ours! Recovered paratroops & bazooka teams will muster here.",
        lost_text="We lost Booster Ridge Hospital!",
        spawn_text="Golan Hospital: Recovered infantry & AT squad reporting!",
    )
    m.add_capturable_facility(
        name="Hermonit Tank Workshop",
        tx=86, ty=22,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("shot_kal", 1)],
        period_sec=90, first_delay_sec=30, max_alive=6, zone_radius=4, expa=60,
        capture_text="Hermonit Tank Workshop secured! Field mechanics are patching up extra Sho't Kal tanks.",
        lost_text="We lost the Hermonit Tank Workshop!",
        spawn_text="Tank Workshop: Repaired Sho't Kal Centurion returned to the ridge!",
    )

    add_standard_end_triggers(m, 5, 6, sb.c_and(sb.c_cell_eq(0, 1), sb.c_units_of_player_lt(1, 3, utype=3)))
    m.build_ssm(OUT_DIST / "Israel 2 - Valley of Tears 1973.ssm")


# ===========================================================================
# 6. ERITREA 1941 - Battle of Keren: Dongolaas Gorge
# ===========================================================================
def build_eritrea_keren(base_unames, custom_ids, cat, tpl_players):
    terrain = mission_lib.create_desert_terrain(
        GAME_DIR / "maps" / "single" / "Desert.ssm",
        size=128,
        seed=1941,
        ridge_rects=[
            (3, 28, 16, 90), (31, 30, 45, 86),      # Mount Sanchil & inner West Gorge cliffs
            (81, 30, 95, 86), (109, 28, 125, 90),   # East Gorge cliffs & Dologorodoc ridge
            (4, 6, 15, 22), (110, 6, 124, 24),      # North mountain spurs flanking Keren
        ],
        fort_boxes=[(50, 12, 76, 26)],  # Keren town fort at North
        road_corridors=[(46, 6, 80, 122), (10, 88, 118, 122), (10, 6, 118, 28), (18, 28, 30, 90), (96, 28, 108, 90)],
        crater_zones=[(50, 44, 76, 76, 34)],
        road_splines=[
            [(64, 124), (62, 92), (66, 62), (62, 36), (64, 14)],    # Main Dongolaas Gorge highway
            [(58, 96), (36, 92), (24, 78), (25, 44), (24, 14)],     # West Mount Sanchil mountain path
            [(70, 96), (92, 90), (102, 72), (101, 44), (100, 16)],  # East Dologorodoc ridge trail
            [(18, 20), (44, 22), (64, 18), (86, 22), (106, 20)],    # North Keren plateau road
        ],
        extra_doms=[(56, 18), (62, 16), (68, 17), (72, 20), (54, 23), (70, 23)],
    )

    m = mission_lib.MissionAssembler(
        "Eritrea 1941 - Battle of Keren",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="4th & 5th Indian Divs",
            p1_name="Italian East Africa",
            p0_bomber="mk-lv.mosquito",
            p0_fighter="hurricane.mk-l",
            p0_bombs=(2, 2, 220),
        ),
        tpl_players,
    )

    m.briefing = (
        "ERITREA 1941 - BATTLE OF KEREN: DONGOLAAS GORGE (Feb - Mar 1941)\n"
        "East Africa: The 4th ('Red Eagles') and 5th ('Ball of Fire') Indian Divisions\n"
        "must storm the granite ridges flanking Dongolaas Gorge while sappers clear\n"
        "the mined rockfall bottleneck so Matilda II tanks ('Fletcher Force') can burst\n"
        "straight through into Keren!\n\n"
        "Primary Objectives:\n"
        "1. Capture Mount Sanchil (West trail) and Dologorodoc (East trail) to silence\n"
        "   Italian artillery overlooking the gorge.\n"
        "2. Clear the mined Dongolaas Gorge and capture Keren Town in the North.\n"
        "3. Hold the 4th Indian Field Hospital (South Base) & seize Dologorodoc Workshop (East Ridge)."
    )

    m.phrases = {
        0: "DONGOLAAS GORGE, MARCH 1941: The gorge is mined and covered by Alpini & Savoy Grenadiers on the ridges! Send Indian infantry up the side trails and sappers into the pass!",
        1: "SAVOY GRENADIERS COUNTERATTACK! Italian reserves rushing down from Mount Sanchil!",
        2: "GORGE CLEARED - FLETCHER FORCE UNLEASHED! Matilda II tanks and Daimler armored cars charging through the Dongolaas Gorge!",
        3: "KEREN HAS FALLEN! Italian East Africa's main fortress is broken!",
        4: "DEFEAT: The 4th & 5th Indian Divisions were halted before Keren.",
    }

    m.zones.paint_circle(1, 64, 104, 14)  # South Indian base
    m.zones.paint_circle(2, 24, 58, 10)   # Mount Sanchil West trail
    m.zones.paint_circle(3, 102, 58, 10)  # Dologorodoc East trail
    m.zones.paint_circle(4, 64, 20, 14)   # Keren Town North

    m.set_flag(0, 64, 122, owner=16)  # South Fletcher Force entry
    m.set_flag(1, 24, 14, owner=1)    # NW Italian reserve

    # Player 4th/5th Indian assault troops in South
    m.spawn_squad(["assam_rifles"] * 8 + ["gurkha_kukri"] * 6 + ["eguner"] * 6 + ["eminer"] * 5 + ["eofficer"] * 2 + ["cmedic"] * 2, 64, 104, player=0, grp=1, direction=0, expa=45)
    m.spawn_unit("matilda", 58, 110, player=0, grp=1, direction=0, expa=45)
    m.spawn_unit("matilda", 70, 110, player=0, grp=1, direction=0, expa=45)
    m.spawn_unit("daimler.mkl", 64, 112, player=0, grp=1, direction=0)
    m.spawn_unit("25p", 52, 114, player=0, grp=1, direction=0)
    m.spawn_unit("25p", 76, 114, player=0, grp=1, direction=0)
    m.spawn_supply_truck("bedford", 62, 116, player=0, grp=1)

    # Mines sealing Dongolaas Gorge
    m.paint_minefield(48, 52, 78, 66, mine_type=2, density=0.40, seed=41)

    # Italian defenders on ridges & Keren town
    m.spawn_squad(["dguner"] * 8 + ["dsmguner"] * 4 + ["dhmg"] * 2 + ["dofficer"], 24, 56, player=1, grp=10, direction=16, expa=30)
    m.spawn_squad(["dguner"] * 8 + ["dsmguner"] * 4 + ["dhmg"] * 2 + ["dofficer"], 102, 56, player=1, grp=11, direction=16, expa=30)
    m.spawn_unit("feldhaubitze.18", 22, 46, player=1, grp=10, direction=16)
    m.spawn_unit("feldhaubitze.18", 104, 46, player=1, grp=11, direction=16)
    m.spawn_squad(["dguner"] * 8 + ["ionarmor"] * 4 + ["dofficer"], 64, 22, player=1, grp=12, direction=16, expa=30)
    m.spawn_unit("m15.42", 58, 26, player=1, grp=12, direction=16)
    m.spawn_unit("m15.42", 70, 26, player=1, grp=12, direction=16)
    m.spawn_unit("pak38l-60", 64, 34, player=1, grp=12, direction=16)

    # Support waves
    m.add_support_convoy(0, [("dsmguner", 13, 8), ("dguner", 13, 6), ("dofficer", 13, 1)], player=1, expa=35)
    m.add_support_convoy(1, [("matilda", 2, 3), ("daimler.mkl", 2, 3), ("gurkha_kukri", 2, 8)], player=0, expa=50, include_ammo_truck="bedford")

    m.groups = {
        10: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 2, "zone2": 2},
        11: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 3, "zone2": 3},
        12: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 4, "zone2": 4},
        13: {"ai": ssm_tool.AI_SOLD_FOLLOW, "zone1": 2, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 210) + sb.a_start_timer(2, 115))
    sb.add(sb.c_or(sb.c_units_in_loc_player_gt(0, 2, 1), sb.c_timer(2)), sb.a_phrase(1) + sb.a_send_reinf(1, 0, 1, 2, 0))
    # Fletcher Force triggers when player reaches Zone 2 or Zone 3 or at 3:30
    sb.add(
        sb.c_or(sb.c_and(sb.c_units_in_loc_player_gt(0, 2, 2), sb.c_units_in_loc_player_gt(0, 3, 2)), sb.c_timer(1)),
        sb.a_autosave() + sb.a_dialog(2) + sb.a_send_reinf(0, 1, 0, 4, 0),
    )

    # Capturable 4th Indian Field Hospital (South Base) & Dologorodoc Ridge Workshop
    m.add_capturable_facility(
        name="4th Indian Field Hospital",
        tx=54, ty=96,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=323,
        unit_specs=[("assam_rifles", 3), ("gurkha_kukri", 2), ("eminer", 1), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=18, zone_radius=4, expa=45,
        capture_text="Indian Field Hospital operational! Wounded Assam & Gurkha soldiers are returning to the line.",
        lost_text="We lost the 4th Indian Field Hospital!",
        spawn_text="Keren Aid Hospital: Recovered Gurkha & Assam Rifles squad reporting!",
    )
    m.add_capturable_facility(
        name="Dologorodoc Repair Workshop",
        tx=100, ty=62,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        dom_id=448,
        unit_specs=[("matilda", 1), ("daimler.mkl", 1)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=4, expa=50,
        capture_text="Dologorodoc Workshop captured! Mechanics are recovering Matilda II & Daimler armor for the gorge push!",
        lost_text="We lost Dologorodoc Workshop!",
        spawn_text="Dologorodoc Workshop: Repaired Matilda II & Daimler deployed!",
    )

    add_standard_end_triggers(m, 3, 4, sb.c_and(sb.c_units_in_loc_player_gt(0, 4, 3), sb.c_units_of_player_lt(1, 4, utype=3)))
    m.build_ssm(OUT_DIST / "Eritrea 1941 - Battle of Keren.ssm")


# ===========================================================================
# 7. LIBYA 1942 - Fortress Bir Hakeim (Free French)
# ===========================================================================
def build_libya_bir_hakeim(base_unames, custom_ids, cat, tpl_players):
    terrain = mission_lib.create_desert_terrain(
        GAME_DIR / "maps" / "single" / "Desert.ssm",
        size=128,
        seed=1942,
        ridge_rects=[
            (8, 10, 36, 36),    # NW Libyan escarpment
            (92, 10, 120, 36),  # NE rocky hamada
            (92, 82, 116, 98),  # SE wadi bluff
            (46, 96, 56, 118),  # South desert rise
        ],
        fort_boxes=[(48, 48, 80, 80)],
        road_corridors=[(46, 46, 82, 82), (4, 60, 124, 68), (60, 4, 68, 124), (8, 96, 52, 122)],
        crater_zones=[(36, 36, 92, 92, 36), (48, 48, 80, 80, 18)],
        oct_forts=[(64, 64, 15)],
        road_splines=[
            [(6, 64), (32, 62), (64, 64), (96, 66), (122, 64)],      # East-West Axis advance track
            [(64, 6), (62, 32), (64, 64), (66, 92), (64, 122)],      # North-South axis track
            [(16, 110), (36, 94), (50, 78)],                         # SW Breakout escape route
            [(68, 70), (88, 88), (106, 106), (118, 116)],            # SE British 8th Army relief track
        ],
        extra_doms=[(60, 62), (68, 62), (62, 68), (68, 68), (64, 58), (58, 64)],
    )

    m = mission_lib.MissionAssembler(
        "Libya 1942 - Bir Hakeim",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="1st Free French Bde",
            p1_name="Afrika Korps & Trieste",
            p0_fighter="hurricane.mk-l",
            p0_inter=(3, 0, 150),
        ),
        tpl_players,
    )

    m.briefing = (
        "LIBYA 1942 - FORTRESS BIR HAKEIM (27 May - 11 June 1942)\n"
        "Libyan Desert: General Koenig's 4,000 Free French Legionnaires, Pacific\n"
        "and African Colonial troops hold a lonely octagonal fort against Rommel's\n"
        "Afrika Korps and Stuka dive-bombers.\n\n"
        "Primary Objectives:\n"
        "1. Hold Fortress Bir Hakeim through all Axis mechanized waves (5-min defense).\n"
        "2. When breakout orders arrive, smash through to the Southwest extraction zone (Zone 2)\n"
        "   with at least 6 surviving units (or annihilate all besiegers).\n"
        "3. Defend the Fortress Field Hospital (West Bastion) & Armor Workshop (East Bastion)."
    )

    m.phrases = {
        0: "BIR HAKEIM, MAY 1942: Rommel's Panzers are closing from every direction! Hold the desert fort and protect your ammo trucks!",
        1: "AXIS PROBE: German Panzer IIIs and Italian armor probing from North & East!",
        2: "AIR RAID SIREN: Stuka dive-bombers inbound! Man the Bofors AA guns - RAF Hurricanes scrambled!",
        3: "DESERT RESUPPLY: British Crusader tanks & supply trucks fighting in from the Southeast!",
        4: "BREAKOUT ORDER: 8th Army has regrouped! Break out Southwest to Zone 2 - or crush every last Panzer!",
        5: "VIVE LA FRANCE! The Free French garrison broke out of Bir Hakeim with honor!",
        6: "DEFEAT: Fortress Bir Hakeim has been overrun.",
    }

    m.zones.paint_circle(1, 64, 64, 16)   # Bir Hakeim fort
    m.zones.paint_circle(2, 16, 110, 14)  # Southwest Breakout Extraction Zone

    m.set_flag(0, 118, 116, owner=16)  # SE British relief
    m.set_flag(1, 64, 6, owner=1)     # North Rommel entry
    m.set_flag(2, 120, 64, owner=1)   # East Afrika Korps entry
    m.set_flag(3, 6, 64, owner=1)     # West entry

    # Player Free French defenders inside Bir Hakeim
    m.spawn_squad(["eguner"] * 8 + ["esmguner"] * 6 + ["fatg"] * 4 + ["eofficer"] * 2 + ["eminer"] * 2 + ["cmedic"], 64, 64, player=0, grp=1, expa=50)
    m.spawn_unit("25p", 58, 60, player=0, grp=1, direction=0)
    m.spawn_unit("25p", 70, 68, player=0, grp=1, direction=16)
    m.spawn_unit("17p", 64, 54, player=0, grp=1, direction=0)
    m.spawn_unit("17p", 54, 64, player=0, grp=1, direction=24)
    m.spawn_unit("crus_aa.mkll", 66, 66, player=0, grp=1)
    m.spawn_unit("universal.mkll", 62, 72, player=0, grp=1)
    m.spawn_supply_truck("bedford", 64, 64, player=0, grp=1)
    m.spawn_unit("etanker", 60, 66, player=0, grp=1)

    # Outer 360 mine ring
    m.paint_minefield(40, 40, 88, 44, mine_type=2, density=0.30, seed=42)
    m.paint_minefield(40, 84, 88, 88, mine_type=2, density=0.30, seed=43)

    # Initial enemy probes
    m.spawn_unit("pzkpfw.lll", 60, 18, player=1, grp=10, direction=16)
    m.spawn_unit("pzkpfw.lll", 68, 18, player=1, grp=10, direction=16)
    m.spawn_unit("sdkfz.222", 18, 62, player=1, grp=10, direction=8)
    m.spawn_squad(["dguner"] * 8 + ["dsmguner"] * 4, 64, 14, player=1, grp=10, direction=16)

    # Enemy breakout blocking picket in SW
    m.spawn_squad(["dguner"] * 4 + ["pak38l-60"], 26, 98, player=1, grp=11, direction=4)

    m.add_support_convoy(0, [("pzkpfw.lv.f", 12, 3), ("sdkfz.251", 12, 2), ("dsmguner", 12, 8)], player=1, expa=30)
    m.add_support_convoy(1, [("m15.42", 13, 3), ("dguner", 13, 8), ("gats", 13, 2)], player=1, expa=25)
    m.add_support_convoy(2, [("crusader", 2, 3), ("universal.mkll", 2, 2), ("esmguner", 2, 6)], player=0, expa=45, include_ammo_truck="bedford")

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        11: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 2, "zone2": 2},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        13: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_set_cell(0, 0) + sb.a_camera(1) + sb.a_dialog(0) + sb.a_countdown(300) + sb.a_start_timer(1, 60) + sb.a_start_timer(2, 150) + sb.a_start_timer(3, 225) + sb.a_start_timer(4, 300))
    sb.add(sb.c_timer(1), sb.a_phrase(1) + sb.a_send_reinf(1, 1, 2, 1, 0))
    sb.add(sb.c_timer(2), sb.a_phrase(2) + sb.a_send_planes(1, ssm_tool.PLANE_BOMBER, 2, 1, 0) + sb.a_send_planes(0, ssm_tool.PLANE_FIGHTER, 2, 1, 0) + sb.a_send_reinf(1, 0, 3, 1, 0))
    sb.add(sb.c_timer(3), sb.a_phrase(3) + sb.a_send_reinf(0, 2, 0, 1, 0))
    sb.add(sb.c_timer(4), sb.a_autosave() + sb.a_set_cell(0, 1) + sb.a_camera(2) + sb.a_dialog(4))

    win_cond = sb.c_or(
        sb.c_and(sb.c_cell_eq(0, 1), sb.c_units_in_loc_player_gt(0, 2, 5)),
        sb.c_units_of_player_lt(1, 3, utype=3),
    )

    # Capturable Bir Hakeim Fortress Hospital (West) & Desert Workshop (East)
    m.add_capturable_facility(
        name="Bir Hakeim Aid Hospital",
        tx=54, ty=64,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=323,
        unit_specs=[("eguner", 4), ("esmguner", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=20, max_alive=18, zone_radius=4, expa=45,
        capture_text="Bir Hakeim Field Hospital manned! Recovered Foreign Legionnaires will join your garrison.",
        lost_text="Enemy breached Bir Hakeim Field Hospital!",
        spawn_text="Fortress Hospital: Recovered Free French Legionnaires reporting for duty!",
    )
    m.add_capturable_facility(
        name="Bir Hakeim Armor Workshop",
        tx=74, ty=64,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        dom_id=448,
        unit_specs=[("crusader", 1), ("universal.mkll", 1)],
        period_sec=95, first_delay_sec=25, max_alive=8, zone_radius=4, expa=45,
        capture_text="Fortress Workshop active! Repaired Crusaders & Carriers will deploy inside the perimeter.",
        lost_text="Enemy overran the Fortress Workshop!",
        spawn_text="Fortress Workshop: Repaired Crusader tank & Carrier rolled out!",
    )

    add_standard_end_triggers(m, 5, 6, win_cond)
    m.build_ssm(OUT_DIST / "Libya 1942 - Bir Hakeim.ssm")


# ===========================================================================
# 8. FINLAND 1940 - Raate Road: The Motti Trap (Winter Scheme=1)
# ===========================================================================
def build_finland_raate(base_unames, custom_ids, cat, tpl_players):
    terrain = mission_lib.create_winter_terrain(GAME_DIR / "maps" / "single" / "Desert.ssm", size=128, seed=1940)
    m = mission_lib.MissionAssembler(
        "Finland 1940 - Raate Road",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="Finnish 9th Division",
            p1_name="Soviet 44th Division",
            p0_fighter="bf-109",
            p0_bombs=(1, 2, 240),
        ),
        tpl_players,
    )

    m.briefing = (
        "FINLAND 1940 - BATTLE OF THE RAATE ROAD (1 - 7 January 1940)\n"
        "Winter War, Suomussalmi: At -40C, the road-bound Soviet 44th Division\n"
        "stretches down the narrow forest track. Your outnumbered Finnish ski troops\n"
        "and Sissi AT hunters can maneuver through the parallel forest ski trails\n"
        "to slice the column into isolated 'motti' pockets!\n\n"
        "Primary Objectives:\n"
        "1. Ambush the Raate Road at all 3 pockets (West, Haukila Center, East).\n"
        "2. Destroy the immobilized Soviet tanks, artillery, and supply column.\n"
        "3. Capture & hold the Haukila Aid Cabin (North Crossroads) & West Motti Ski Depot (West Track).\n\n"
        "Hint: Vehicles cannot leave the snow-cleared roads; flank through the N/S forest trails!"
    )

    m.phrases = {
        0: "RAATE ROAD, JAN 1940 (-40C): The Soviet 44th Division is trapped on the single forest road! Strike from the North & South ski trails and slice them into mottis!",
        1: "WEST MOTTI ENGAGED! Soviet tanks bogged in deep snow cannot flank!",
        2: "SOVIET RELIEF COLUMN: Heavy T-26 & KV armor trying to force the East road!",
        3: "SISSI REINFORCEMENTS: Fresh Finnish ski hunters and 50mm AT guns arriving on the Northern trail!",
        4: "MOTTI VICTORY! The Soviet 44th Division is shattered along the Raate Road!",
        5: "DEFEAT: Our Finnish detachments were overwhelmed in the snow.",
    }

    m.zones.paint_circle(1, 64, 63, 12)   # Haukila Center Motti
    m.zones.paint_circle(2, 26, 63, 10)   # West Motti
    m.zones.paint_circle(3, 100, 63, 10)  # East Motti

    m.set_flag(0, 64, 24, owner=16)   # North ski trail entry
    m.set_flag(1, 118, 63, owner=1)   # East Soviet entry

    # Player Finnish detachments hidden along North (y=26) & South (y=98) ski trails
    m.spawn_squad(["finn_ski_at"] * 6 + ["dsmguner"] * 6 + ["sniper"] * 3 + ["dofficer"] + ["eminer"] * 2, 26, 26, player=0, grp=1, direction=16, expa=55)
    m.spawn_squad(["finn_ski_at"] * 6 + ["dsmguner"] * 6 + ["sniper"] * 3 + ["dofficer"] + ["cmedic"], 64, 98, player=0, grp=1, direction=0, expa=55)
    m.spawn_unit("8cm.mortar", 62, 104, player=0, grp=1, direction=0)
    m.spawn_unit("pak38l-60", 66, 24, player=0, grp=1, direction=16)
    m.spawn_unit("maultier", 60, 24, player=0, grp=1)
    m.spawn_supply_truck("maultier", 68, 102, player=0, grp=1)

    # Road-bound Soviet 44th Division stretched into 3 mottis along y=63
    for mx, grp_id in [(26, 10), (64, 11), (100, 12)]:
        m.spawn_unit("t-26", mx - 4, 62, player=1, grp=grp_id, direction=24, expa=20)
        m.spawn_unit("t-26", mx + 4, 64, player=1, grp=grp_id, direction=24, expa=20)
        m.spawn_unit("ba64", mx, 60, player=1, grp=grp_id, direction=24)
        m.spawn_unit("zis-5", mx + 2, 66, player=1, grp=grp_id, direction=24)
        m.spawn_unit("53-k", mx - 2, 66, player=1, grp=grp_id, direction=24)
        m.spawn_squad(["rguner"] * 7 + ["rsmguner"] * 3 + ["rofficer"], mx, 63, player=1, grp=grp_id, direction=24, expa=15)

    m.add_support_convoy(0, [("kv", 13, 1), ("t-26", 13, 3), ("rguner", 13, 6)], player=1, expa=25)
    m.add_support_convoy(1, [("finn_ski_at", 2, 6), ("dsmguner", 2, 6), ("sniper", 2, 2), ("pak38l-60", 2, 2)], player=0, expa=60, include_ammo_truck="maultier")

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 2, "zone2": 2},
        11: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 1, "zone2": 1},
        12: {"ai": ssm_tool.AI_TANK_GUARD, "zone1": 3, "zone2": 3},
        13: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 130) + sb.a_start_timer(2, 210))
    sb.add(sb.c_units_in_loc_player_gt(0, 2, 2), sb.a_phrase(1))
    sb.add(sb.c_timer(1), sb.a_phrase(2) + sb.a_send_reinf(1, 0, 1, 3, 0))
    sb.add(sb.c_timer(2), sb.a_autosave() + sb.a_phrase(3) + sb.a_send_reinf(0, 1, 0, 1, 0))

    # Capturable Haukila Aid Cabin (Winter Scheme=1 dom_id=7) & West Ski Depot (dom_id=9)
    m.add_capturable_facility(
        name="Haukila Aid Cabin",
        tx=64, ty=47,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=7,
        unit_specs=[("finn_ski_at", 3), ("sniper", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=18, zone_radius=4, expa=55,
        capture_text="Haukila Field Aid Cabin secured! Recovered Finnish Sissi ski hunters & snipers will muster here.",
        lost_text="We lost the Haukila Aid Cabin!",
        spawn_text="Haukila Aid Cabin: Fresh Finnish Sissi ski hunters ready for ambush!",
    )
    m.add_capturable_facility(
        name="West Motti Supply Cabin",
        tx=27, ty=48,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        dom_id=9,
        unit_specs=[("t-26", 1), ("dsmguner", 3)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=4, expa=50,
        capture_text="West Motti Supply Depot captured! Captured Soviet T-26 light tanks & SMG squads are ours!",
        lost_text="We lost the West Motti Supply Depot!",
        spawn_text="Ski Supply Depot: Captured T-26 light tank & SMG patrol deployed!",
    )

    add_standard_end_triggers(m, 4, 5, sb.c_units_of_player_lt(1, 3, utype=3))
    m.build_ssm(OUT_DIST / "Finland 1940 - Raate Road.ssm")


# ===========================================================================
# 9. CHINA 1942 - Third Battle of Changsha: Magnetic Warfare
# ===========================================================================
def build_china_changsha(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "mplay" / "(2x2) Cross.smm")
    m = mission_lib.MissionAssembler(
        "China 1942 - Changsha",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="NRA 9th War Zone",
            p1_name="Japanese 11th Army",
            p0_fighter="curtiss.warhawk",
            p0_inter=(2, 0, 180),
            p1_bomber="g-3m",
            p1_fighter="a-6m",
        ),
        tpl_players,
    )

    m.briefing = (
        "CHINA 1942 - THIRD BATTLE OF CHANGSHA (24 Dec 1941 - 15 Jan 1942)\n"
        "Hunan Province: Using General Xue Yue's 'Magnetic Warfare', the 10th Corps\n"
        "fortifies Changsha's central river crossroads while drawing the Japanese\n"
        "11th Army deep into an urban trap before flanking armies snap it shut!\n\n"
        "Primary Objectives:\n"
        "1. Hold the central Changsha urban core (Zone 1) until the flanking armies\n"
        "   arrive behind the Japanese advance.\n"
        "2. Encircle and destroy the trapped Japanese 11th Army columns.\n"
        "3. Defend the Changsha West Hospital & South Arsenal Garage for continuous reinforcements."
    )

    m.phrases = {
        0: "CHANGSHA, JAN 1942: General Xue Yue's orders - hold the central urban core! Let the Japanese overextend across the rivers into our trap!",
        1: "THE ENEMY IS INSIDE THE CITY PERIMETER! Hold every street block until the flanking armies close the horseshoe!",
        2: "HORSESHOE CLOSED! Flanking Chinese armies with armor and AT guns are cutting off the Japanese retreat from the North and West!",
        3: "VICTORY AT CHANGSHA! The first major Allied victory in Asia after Pearl Harbor!",
        4: "DEFEAT: Changsha has fallen to the 11th Army.",
    }

    m.zones.paint_circle(1, 80, 162, 18)   # Changsha SW walled city core (verified West continent)
    m.zones.paint_circle(2, 78, 58, 16)    # NW Town highway approach
    m.zones.paint_circle(3, 34, 42, 14)    # NW Japanese Staging Grounds (connected West bank)

    m.set_flag(0, 26, 26, owner=16)    # NW flanking Chinese army
    m.set_flag(1, 26, 224, owner=16)   # SW flanking Chinese army
    m.set_flag(2, 92, 22, owner=1)     # North Japanese pressure
    m.set_flag(3, 36, 94, owner=1)     # West Riverbank Japanese flank wave

    # Player 10th Corps inside SW Changsha walled city (80, 162)
    m.spawn_squad(["china_10corps"] * 12 + ["rhmg"] * 4 + ["rats"] * 4 + ["rofficer"] * 2 + ["eminer"] * 2 + ["cmedic"], 80, 162, player=0, grp=1, expa=45)
    m.spawn_unit("82mm", 74, 158, player=0, grp=1)
    m.spawn_unit("82mm", 86, 166, player=0, grp=1)
    m.spawn_unit("zis-3", 76, 168, player=0, grp=1)
    m.spawn_unit("zis-3", 86, 156, player=0, grp=1)
    m.spawn_unit("t-26", 80, 154, player=0, grp=1)
    m.spawn_supply_truck("zis-5", 78, 162, player=0, grp=1)
    m.spawn_supply_truck("zis-5", 82, 162, player=0, grp=1)

    m.paint_minefield(68, 140, 96, 146, mine_type=1, density=0.25, seed=1942)

    # Japanese 11th Army spearheads pushing from NW highway & Western Staging Road (connected West bank)
    for (jx, jy, gid, d) in [(78, 58, 10, 16), (34, 42, 11, 16)]:
        m.spawn_unit("2597.chi-kha", jx, jy, player=1, grp=gid, direction=d, expa=25)
        m.spawn_unit("type3.chi-noo", jx + 4, jy + 3, player=1, grp=gid, direction=d, expa=25)
        m.spawn_unit("75mount", jx - 3, jy + 4, player=1, grp=gid, direction=d)
        m.spawn_squad(["jguner"] * 10 + ["jsmguner"] * 5 + ["jofficer"], jx, jy, player=1, grp=gid, direction=d, expa=20)

    # Support waves
    m.add_support_convoy(0, [("2597.chi-kha", 12, 3), ("jguner", 12, 10), ("jsmguner", 12, 4)], player=1, expa=25)
    m.add_support_convoy(1, [("china_10corps", 2, 10), ("t-26", 2, 3), ("zis-3", 2, 2), ("rats", 2, 3)], player=0, expa=45, include_ammo_truck="zis-5")
    m.add_support_convoy(2, [("china_10corps", 3, 8), ("t-34", 3, 2), ("rhmg", 3, 2)], player=0, expa=45)

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        11: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 120) + sb.a_start_timer(2, 210))
    sb.add(sb.c_or(sb.c_units_in_loc_player_gt(1, 1, 2), sb.c_timer(1)), sb.a_phrase(1) + sb.a_send_reinf(1, 0, 2, 1, 0))
    sb.add(sb.c_timer(2), sb.a_autosave() + sb.a_dialog(2) + sb.a_send_reinf(0, 1, 0, 1, 0) + sb.a_send_reinf(0, 2, 1, 1, 0))

    # Capturable Changsha West Field Hospital & South Arsenal Garage
    m.add_capturable_facility(
        name="Changsha West Hospital",
        tx=13, ty=155,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        unit_specs=[("china_10corps", 5), ("rhmg", 1), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=20, zone_radius=5, expa=45,
        capture_text="Changsha Field Hospital secured! Recovered 10th Corps defenders are rallying to the city!",
        lost_text="We lost the Changsha West Field Hospital!",
        spawn_text="Changsha Hospital: Recovered 10th Corps riflemen & MG team ready!",
    )
    m.add_capturable_facility(
        name="Changsha South Garage",
        tx=31, ty=228,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        unit_specs=[("t-26", 1), ("rats", 2)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=5, expa=45,
        capture_text="South Arsenal Garage captured! Repaired T-26 light tanks & AT rifles are rolling out.",
        lost_text="We lost the South Arsenal Garage!",
        spawn_text="Arsenal Garage: Repaired T-26 tank & AT rifle team deployed!",
    )

    add_standard_end_triggers(m, 3, 4, sb.c_units_of_player_lt(1, 4, utype=3))
    m.build_ssm(OUT_DIST / "China 1942 - Changsha.ssm")


# ===========================================================================
# 10. NEW GUINEA 1942 - Milne Bay: Mud & Kittyhawks
# ===========================================================================
def build_milne_bay(base_unames, custom_ids, cat, tpl_players):
    terrain = ssm_tool.extract_terrain_chunks(GAME_DIR / "maps" / "single" / "BigLanding.ssm")
    m = mission_lib.MissionAssembler(
        "New Guinea 1942 - Milne Bay",
        terrain,
        base_unames,
        custom_ids,
        cat,
        default_players(
            p0_name="Australian 7th/18th Bde",
            p1_name="Japanese SNLF",
            p0_fighter="curtiss.warhawk",
            p0_inter=(3, 0, 160),
            p0_bombs=(2, 2, 200),
            p1_bomber="g-3m",
            p1_fighter="a-6m",
        ),
        tpl_players,
    )

    m.briefing = (
        "NEW GUINEA 1942 - BATTLE OF MILNE BAY (25 Aug - 7 Sept 1942)\n"
        "Papua New Guinea: Defend the muddy coastal airstrips against Imperial\n"
        "Japanese Special Naval Landing Forces (SNLF) and Type 95 Ha-Go light tanks\n"
        "landing from the eastern coast, then counterattack with the 18th Brigade!\n\n"
        "Primary Objectives:\n"
        "1. Repel the Japanese night banzai assault on Airstrip No. 3.\n"
        "2. Counterattack east with 18th Brigade reinforcements and clear the coast.\n"
        "3. Hold Gili-Gili Airstrip Hospital & West Road Workshop to replace infantry & Stuart losses."
    )

    m.phrases = {
        0: "MILNE BAY, AUG 1942: Japanese SNLF marines and Ha-Go tanks have landed on the eastern beaches! Hold Airstrip No. 3!",
        1: "BANZAI CHARGE! Japanese marines and Type 95 Ha-Go light tanks rushing Airstrip No. 3 in the mud!",
        2: "RAAF KITTYHAWKS SCRAMBLED! Air support strafing the eastern landing barges!",
        3: "18TH BRIGADE ARRIVED! Veteran Australian Diggers & Stuart tanks joining the counterattack - push to the beaches!",
        4: "VICTORY AT MILNE BAY! The first undisputed land defeat of the Japanese Army in WWII!",
        5: "DEFEAT: The Milne Bay airstrips have been lost.",
    }

    m.zones.paint_circle(1, 90, 128, 16)   # Airstrip No. 3 defense line
    m.zones.paint_circle(2, 118, 144, 12)  # Eastern Dry Beachhead
    m.zones.paint_circle(3, 36, 128, 14)   # Western Base

    m.set_flag(0, 16, 128, owner=16)   # West 18th Bde entry
    m.set_flag(1, 122, 158, owner=1)   # East coast beach landing
    m.set_flag(2, 116, 198, owner=1)   # SE beach landing

    # Player Australian 7th Brigade at Airstrip No. 3 (x=90, y=128)
    m.spawn_squad(["aif_jungle"] * 10 + ["eguner"] * 6 + ["piat"] * 3 + ["eofficer"] * 2 + ["eminer"] * 2 + ["cmedic"], 90, 128, player=0, grp=1, direction=8, expa=45)
    m.spawn_unit("25p", 76, 124, player=0, grp=1, direction=8)
    m.spawn_unit("25p", 76, 134, player=0, grp=1, direction=8)
    m.spawn_unit("vickers.f", 98, 120, player=0, grp=1, direction=8)
    m.spawn_unit("vickers.f", 98, 136, player=0, grp=1, direction=8)
    m.spawn_unit("universal.mkll", 86, 128, player=0, grp=1, direction=8)
    m.spawn_supply_truck("bedford", 70, 128, player=0, grp=1)

    m.paint_minefield(104, 114, 110, 142, mine_type=1, density=0.30, seed=1942)

    # Japanese SNLF + Type 95 Ha-Go landing force on verified dry Eastern coast
    m.spawn_unit("2595.kha-go", 116, 140, player=1, grp=10, direction=24, expa=25)
    m.spawn_unit("2595.kha-go", 120, 144, player=1, grp=10, direction=24, expa=25)
    m.spawn_squad(["jguner"] * 10 + ["jsmguner"] * 6 + ["kamikaze"] * 3 + ["jofficer"], 120, 148, player=1, grp=10, direction=24, expa=30)
    m.spawn_squad(["jguner"] * 6 + ["jhmg"] * 2 + ["type.01"], 122, 156, player=1, grp=11, direction=24, expa=25)

    m.add_support_convoy(0, [("jguner", 12, 8), ("jsmguner", 12, 6), ("2595.kha-go", 12, 2)], player=1, expa=25)
    m.add_support_convoy(1, [("aif_jungle", 2, 10), ("stuart", 2, 3), ("25p", 2, 1), ("piat", 2, 3)], player=0, expa=50, include_ammo_truck="bedford")

    m.groups = {
        10: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
        11: {"ai": ssm_tool.AI_SOLD_GUARD, "zone1": 2, "zone2": 2},
        12: {"ai": ssm_tool.AI_TANK_FOLLOW, "zone1": 1, "zone2": 1},
    }

    sb = m.scripts
    sb.add(sb.c_mist(), sb.a_camera(1) + sb.a_dialog(0) + sb.a_start_timer(1, 90) + sb.a_start_timer(2, 150) + sb.a_start_timer(3, 220))
    sb.add(sb.c_timer(1), sb.a_phrase(1) + sb.a_send_reinf(1, 0, 1, 1, 0))
    sb.add(sb.c_timer(2), sb.a_phrase(2) + sb.a_send_planes(0, ssm_tool.PLANE_FIGHTER, 2, 2, 0))
    sb.add(sb.c_timer(3), sb.a_autosave() + sb.a_dialog(3) + sb.a_send_reinf(0, 1, 0, 2, 0))

    # Capturable Gili-Gili Aid Hospital (Pacific dom_id=324) & Milne Bay Road Workshop (dom_id=448)
    m.add_capturable_facility(
        name="Gili-Gili Aid Hospital",
        tx=64, ty=124,
        zone_id=56, flag_id=10, cell_id=60, timer_id=60, grp_id=80,
        dom_id=324,
        unit_specs=[("aif_jungle", 4), ("piat", 2), ("cmedic", 1)],
        period_sec=75, first_delay_sec=25, max_alive=18, zone_radius=4, expa=45,
        capture_text="Gili-Gili Field Hospital active! Recovered Australian Diggers & PIAT teams will bolster Airstrip No. 3.",
        lost_text="We lost Gili-Gili Field Hospital!",
        spawn_text="Milne Bay Hospital: Recovered AIF Jungle Infantry & PIAT team reporting!",
    )
    m.add_capturable_facility(
        name="Milne Bay Repair Workshop",
        tx=44, ty=146,
        zone_id=57, flag_id=11, cell_id=62, timer_id=62, grp_id=81,
        dom_id=448,
        unit_specs=[("stuart", 1), ("universal.mkll", 1)],
        period_sec=95, first_delay_sec=30, max_alive=8, zone_radius=4, expa=50,
        capture_text="Milne Bay Repair Workshop secured! Mechanics are returning M3 Stuarts & Carriers to duty.",
        lost_text="We lost the Milne Bay Repair Workshop!",
        spawn_text="Milne Bay Workshop: Repaired M3 Stuart & Universal Carrier deployed!",
    )

    add_standard_end_triggers(m, 4, 5, sb.c_units_of_player_lt(1, 4, utype=3))
    m.build_ssm(OUT_DIST / "New Guinea 1942 - Milne Bay.ssm")


def build_all() -> None:
    OUT_DIST.mkdir(parents=True, exist_ok=True)
    custom_ids = [spec[0] for spec in build_mod.CUSTOM_UNIT_SPECS]
    cat = mission_lib.load_unit_catalog()

    _, _, one_ch = ssm_tool.load_raw_chunks(GAME_DIR / "maps" / "single" / "OneProblem.ssm")
    base_unames = ssm_tool.parse_unames(one_ch["I-UNAMES"])
    tpl_players = one_ch["I-PLAYERS"]

    builders = [
        build_india_1,
        build_india_2,
        build_india_3,
        build_israel_1,
        build_israel_2,
        build_eritrea_keren,
        build_libya_bir_hakeim,
        build_finland_raate,
        build_china_changsha,
        build_milne_bay,
    ]
    for fn in builders:
        fn(base_unames, custom_ids, cat, tpl_players)
        print(f"Built {fn.__name__}")

    built = sorted(OUT_DIST.glob("*.ssm"))
    print(f"\nSuccessfully generated {len(built)} single-player missions in {OUT_DIST}:")
    for p in built:
        print(f"  {p.name:38s} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_all()
