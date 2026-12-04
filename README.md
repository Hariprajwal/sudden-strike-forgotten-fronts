# Sudden Strike: Resource War — Forgotten Fronts Extension Pack

A 10-mission single-player extension pack (plus custom soldiers, vehicles, weapons, and dynamic AI triggers) for **Sudden Strike: Resource War**, spotlighting overlooked historical battles from **India**, **Israel**, and ignored global theaters.

See [MISSIONS_PLAN.md](MISSIONS_PLAN.md) for the complete historical study, 10-mission design breakdown, custom unit roster, and technical build plan.

See [idea.txt](idea.txt) for the original research notes and long-term standalone browser/mobile RTS vision.

## Included Single-Player Missions

1. `India 1 - Kohima 1944.ssm` (Summer) — Garrison Hill & Tennis Court siege defense, C-47 air-supply drops, and 5th Indian Div relief.
2. `India 2 - Asal Uttar 1965.ssm` (Summer) — Punjab horseshoe trap, canal flooding triggers, and 106mm RCL Jeep ambushes.
3. `India 3 - Longewala 1971.ssm` (Desert) — Night perimeter stand in the Thar Desert until dawn IAF Hawker Hunter air strikes.
4. `Israel 1 - Abu-Ageila 1967.ssm` (Desert) — Night Sinai combined arms, rear heliborne/paratroop drops, and mine-lane breaches.
5. `Israel 2 - Valley of Tears 1973.ssm` (Desert) — Outnumbered Golan volcanic ridge stand with Sho't Kal Centurions and resupply defense.
6. `Eritrea 1941 - Battle of Keren.ssm` (Desert) — 4th & 5th Indian Divisions storming mountain ridges and Dongolaas Gorge for Matildas.
7. `Libya 1942 - Bir Hakeim.ssm` (Desert) — Free French 360-degree desert fortress hold followed by a southwest night breakout.
8. `Finland 1940 - Raate Road.ssm` (Winter) — Winter taiga ambush slicing a Soviet mechanized column into isolated *motti* pockets.
9. `China 1942 - Changsha.ssm` (Summer) — Sabotaged road fighting retreat into Xue Yue's urban horseshoe encirclement.
10. `New Guinea 1942 - Milne Bay.ssm` (Beach) — Australian & Papuan airstrip defense in coastal mud and counter-assault.

## Build, Verify & Install

```powershell
# 1. Build custom unit descriptions (mod_desc.sue) and localization (mod_lng.sue)
python mod_units/build_mod.py

# 2. Generate all 10 single-player missions (.ssm)
python missions/build_missions.py

# 3. Run full validation suite
python -m unittest discover -s tests -p "*.py" -v

# 4. Install extension pack safely into C:\GOG Games\Sudden Strike Resource War
python tools/install_mod.py

# Optional: cleanly revert game files using sudtest.ini.bak
python tools/install_mod.py --uninstall
```

To play: launch **Sudden Strike: Resource War**, open **Single Player -> Single Missions**, and select any of the 10 missions.
