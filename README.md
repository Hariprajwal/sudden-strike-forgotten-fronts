# Sudden Strike: Resource War — Forgotten Fronts (10-Mission Pack)

An unofficial **10-mission single-player extension pack**, **16 custom historical units**, **capturable Hospitals & Repair Workshops**, and **pure-Python `.sue` / `.ssm` modding toolkit** for Fireglow Games' **Sudden Strike: Resource War**.

Designed so **any player can download the ZIP and play immediately** with one click (no Python needed), while giving modders full source scripts and automated map validators.

---

## Highlights

- **10 Complete Single-Player Missions (`maps\single\*.ssm`):** Historically researched battles across **India**, **Israel**, **East & North Africa**, **Finland**, **China**, and **New Guinea** — featuring countdown timers, air drops, flooded canal ambushes, convoy escapes, mine warfare, and multi-wave AI.
- **16 Custom Historical Soldiers, Vehicles & Aircraft (`mod_desc.sue` + `mod_lng.sue`):** Assam Rifles, Gurkha Shock Troopers, 23 Punjab Infantry, 106mm RCL Anti-Tank Jeeps, Centurion Mk.7, AMX-13, M48 Patton, Type-59, IAF Hawker Hunter, Sho't Kal, M-51 Super Sherman, T-55, M3 Lee/Grant, Finnish Sissi Ski Hunters, Chinese 10th Corps Defenders, and Australian 18th Brigade Diggers.
- **Working Capturable Hospitals & Repair Workshops in Every Mission:** Capture and hold Field Hospitals (`I-ZONES` + repeating `CAOF` triggers) to muster recovered infantry/AT squads, or capture Garages & Repair Workshops to receive repaired tanks and armored cars.
- **Tiny Download Size:** Entire repository is **~1.78 MB unpacked (~1.5 MB GitHub ZIP)**.
- **Safe & Reversible Install:** Automatic `sudtest.ini.bak` backup, non-destructive layered `mod_*.sue` archives, and 1-click uninstall.

<img width="1280" height="960" alt="WhatsApp Image 2026-12-05 at 1 12 50 AM" src="https://github.com/user-attachments/assets/6589ef8c-7b1e-47a9-b884-ec9b4d1381d8" />


---

## Quick Start for Players (Download ZIP & Play)

> **Important:** Like other Resource War mods, copying only the `.ssm` files into `maps\single\` without activating `mod_desc.sue` and `mod_lng.sue` will trigger `"Unknown unit"` errors because the missions use custom units (`centurion_mk7`, `rcl_jeep_106`, `gurkha_kukri`, etc.). Use the included 1-click installer or follow the 3-step manual install below!

### Option A — 1-Click Windows Installer (No Python Required)

1. Click **Code -> Download ZIP** on GitHub and extract the archive anywhere.
2. Double-click **`install.bat`** — it scans all drives (`C:` through `Z:`) for GOG, GOG Galaxy, Steam, or custom installs, and lets you press **Enter** on the detected folder, pick **`[B]` Browse**, or enter **`[P]` any custom drive/path** *(no Python required)*.
3. Launch **Sudden Strike: Resource War** -> **Single Player -> Single Missions** and pick any mission!

To cleanly revert everything back to stock at any time, double-click **`uninstall.bat`**.

### Option B — Manual Copy-Paste (3 Steps)

If you prefer installing by hand into your `<GameDir>` (e.g., `C:\GOG Games\Sudden Strike Resource War`):

1. **Copy all 10 missions** from `missions\dist\*.ssm` into `<GameDir>\maps\single\`.
2. **Copy the custom unit archives** `mod_units\dist\mod_desc.sue` and `mod_units\dist\mod_lng.sue` into `<GameDir>\`.
3. **Back up** `<GameDir>\sudtest.ini` and prepend `mod_lng.sue;` / `mod_desc.sue;` under `[Data]`:
   ```ini
   [Data]
   Common=mod_lng.sue;lng.sue;[_single\]maps\single\
   Menu=mod_lng.sue;lng.sue;menu_common.sue
   Game=mod_desc.sue;game_common.sue
   ```

### Option C — Python CLI Installer (Developers)

```powershell
# Auto-detects install folder, or specify --game-dir "D:\Games\Sudden Strike Resource War"
python tools/install_mod.py

# Revert cleanly using sudtest.ini.bak
python tools/install_mod.py --uninstall
```

---

## Included 10 Single-Player Missions

| # | Mission File | Conflict & Year | Terrain | Featured Custom Units & Capturable Facilities |
|---|---|---|---|---|
| 1 | `India 1 - Kohima 1944.ssm` | Kohima: The Tennis Court (1944) | Pacific / Jungle | `assam_rifles`, `gurkha_kukri`, `india_lee_grant`; Kohima Aid Hospital + Dimapur Workshop |
| 2 | `India 2 - Asal Uttar 1965.ssm` | Asal Uttar: "Patton Nagar" (1965) | Summer | `centurion_mk7`, `amx_13_in`, `rcl_jeep_106`, `punjab_rifle`, `m48_patton`; Field Hospital + Chima Workshop |
| 3 | `India 3 - Longewala 1971.ssm` | Longewala: Hold Until Dawn (1971) | Desert | `punjab_rifle`, `rcl_jeep_106`, `amx_13_in`, `iaf_hunter`, `type_59`; Longewala Hospital + North Workshop |
| 4 | `Israel 1 - Abu-Ageila 1967.ssm` | Abu-Ageila: Night Combined Arms (1967) | Desert | `super_sherman`, `centurion_mk7`; Umm-Katef Field Hospital + Negev Workshop |
| 5 | `Israel 2 - Valley of Tears 1973.ssm` | Golan Heights: Valley of Tears (1973) | Desert *(custom)* | `shot_kal`, `super_sherman`, `t55_sy`; Booster Ridge Hospital + Hermonit Tank Workshop |
| 6 | `Eritrea 1941 - Battle of Keren.ssm` | Battle of Keren: Dongolaas Gorge (1941) | Desert *(custom)* | `assam_rifles`, `gurkha_kukri`; 4th Indian Field Hospital + Dologorodoc Workshop |
| 7 | `Libya 1942 - Bir Hakeim.ssm` | Fortress Bir Hakeim (1942) | Desert *(custom)* | Free French Garrison defense & southwest breakout; Fortress Hospital + Armor Workshop |
| 8 | `Finland 1940 - Raate Road.ssm` | Raate Road: The Motti Trap (1940) | Winter *(custom)* | `finn_ski_at`; Haukila Aid Cabin + West Motti Supply Cabin |
| 9 | `China 1942 - Changsha.ssm` | Third Battle of Changsha (1941-42) | Summer | `china_10corps`; Changsha West Field Hospital + South Arsenal Garage |
| 10 | `New Guinea 1942 - Milne Bay.ssm` | Battle of Milne Bay (1942) | Pacific / Beach | `aif_jungle`; Gili-Gili Airstrip Hospital + Milne Bay Repair Workshop |

See [MISSIONS_PLAN.md](MISSIONS_PLAN.md) for historical background, tactical design notes, and the full 16-unit specification table.

---

## How Capturable Hospitals & Workshops Work

In *Sudden Strike: Resource War*, each mission pairs an on-map facility building (`I-ZONES` zones `56` & `57`) with an interior dry spawn flag (`I-FLAGS` `10` & `11`) and a 3-trigger repeating `CAOF` state machine:
- **Capture:** Move at least 1 friendly unit next to a Hospital or Repair Workshop with no enemies inside to capture it.
- **Reinforce:** While held (until enemy troops enter the zone), the facility periodically spawns recovered infantry squads or repaired tanks under your direct control, capped per facility group (`OP_UG`) so late-game unit counts stay clean.

---

## Repository Structure & Size (~1.78 MB Total)

| Path | Size | Purpose |
|---|---:|---|
| `missions/dist/*.ssm` | ~1.55 MB | Ready-to-play gzip-compressed `MS2S` single-player missions |
| `mod_units/dist/` | ~30 KB | Prebuilt `mod_desc.sue` (16 custom units) & `mod_lng.sue` (names) |
| `mod_units/desc_src/`, `lng_src/` | ~103 KB | Human-readable unit & localization source files |
| `tools/` | ~58 KB | Pure-Python `sue_tool.py`, `ssm_tool.py` (`CAOF` bytecode & minimaps), `install_mod.py` |
| `missions/` | ~120 KB | `mission_lib.py` terrain/script builders & `build_missions.py` |
| `tests/` | ~27 KB | Binary integrity, `OP_UP`/script checks & bridge-aware BFS reachability tests |
| `install.bat`, `uninstall.bat` | ~5 KB | Zero-dependency Windows 10/11 installer & uninstaller |

---

## Building from Source & Running Tests (Modders)

Requires Python 3.10+ and an installed copy of *Sudden Strike: Resource War*:

```powershell
# 1. Rebuild custom unit archives (mod_desc.sue & mod_lng.sue)
python mod_units/build_mod.py

# 2. Regenerate all 10 single-player missions (.ssm)
python missions/build_missions.py

# 3. Validate binary formats, water/bridge reachability, scripts, and installed files
python -m unittest discover -s tests -p "*.py" -v

# 4. Install into game folder
python tools/install_mod.py
```

---

## Acknowledgements & Community Resources

Format research (`FZFS` `.sue` archive structure, `MS2S` `.ssm` chunk layouts, `CAD` schemes, and Resource War scripting references) benefited greatly from open-source *Sudden Strike* preservation projects by [Americus Maximus](https://github.com/americusmaximus):
- [WarMotion](https://github.com/americusmaximus/WarMotion) — *Sudden Strike: Resource War* re-engineering
- [WarStorm](https://github.com/americusmaximus/WarStorm) — *Sudden Strike II* re-engineering
- [WarAction](https://github.com/americusmaximus/WarAction) — *Sudden Strike* re-engineering
- [WarToolKit](https://github.com/americusmaximus/WarToolKit) & [FZFS](https://github.com/americusmaximus/FZFS) — `.sue` / `.pck` format documentation

---

## Legal & Disclaimer

1. **Not a Complete Game:** This repository contains **no** copyrighted game executables (`game_exe.exe`), DLLs, `.wav` sound files, or `.pck`/`.col`/`.hot` graphics packages. Please purchase a legitimate copy of **Sudden Strike: Resource War** (for example via [GOG.com](https://www.gog.com/)) in order to play.
2. **License:** All original Python tools, mission scripts, custom unit definitions, batch installers, tests, and documentation in this repository are released under the **MIT License** — see [LICENSE](LICENSE). Base-game compatibility descriptors (`UNITS/`, `desc.lng`) and mission terrain references remain the property of their original owners and are used strictly for single-player interoperability within a legitimately owned game installation.
3. **Trademarks:** *Sudden Strike*, *Sudden Strike II*, *Sudden Strike: Resource War*, *Fireglow Games*, *CDV*, and *GOG.com* are trademarks or registered trademarks of their respective owners.
