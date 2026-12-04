# Sudden Strike: Resource War — Forgotten Fronts (10-Mission Extension Pack)

An original community extension pack of **10 Single-Player Missions** for **Sudden Strike: Resource War** (`maps\single\*.ssm`) spotlighting overlooked historical battles from **India**, **Israel**, and **ignored/under-represented nations** across Africa, Europe, East Asia, and the Pacific.

---

## Repository Layout

- `MISSIONS_PLAN.md` — Historical research, tactical design, custom units, and build roadmap for all 10 missions.
- `idea.txt` — Original project notes (plus long-term vision for a standalone browser/mobile RTS).
- `tools/` *(next)* — Python `FZFS` (`.sue`/`.ssx`) packer/unpacker and `.ssm` / `maps.src` mission pipeline.
- `mod_units/` *(next)* — Custom soldiers, vehicles, weapons (`UNITS/`, `SHOTS/`), and localized strings (`desc.lng`).
- `missions/` *(next)* — Mission sources, scripts, briefings, and compiled `.ssm` files for `maps\single\`.
- `temp_repos/` *(gitignored)* — Cloned reference repos (`WarStorm`, `WarMotion`, `WarToolKit`, `WarAction`, `FZFS`, `modding`) used only during development and deleted once finished.

---

## Technical Architecture (Verified Against Local Install)

- **Target Game:** `C:\GOG Games\Sudden Strike Resource War` (`game_exe.exe`, `edit3.exe`, `sudtest.ini`, `Edit3.ini`).
- **Single-Player Discovery:** `sudtest.ini` mounts `[_single\]maps\single\`. Any valid `.ssm` placed in `maps\single\` appears automatically in **Single Player → Single Missions**.
- **Archive Format (`FZFS`):** `.sue` and `.ssx` archives (`desc_common.sue`, `lng.sue`, `game_common.sue`, `addons\russia45.ssx`) are `FZFS` zlib-chunked containers, packable/unpackable cleanly via Python.
- **Custom Units Without Breaking Base Game:** `sudtest.ini` loads semicolon-separated `.sue` archives per scheme (`Scheme1`=Summer, `Scheme2`=Winter, `Scheme3`=Beach, `Scheme4`=Desert). We can layer a custom `mod_desc.sue` + `mod_lng.sue` in front of the base archives (keeping backups of `sudtest.ini`) and reuse existing `.pck/.col/.hot` 32-direction unit sprites while giving new units distinct names, weapons, armor, speed, sight, and tactical roles.
- **Mission Format (`.ssm`):** Gzip-compressed `MS2S` binary containers holding terrain (`P-INFO`, `P-RHOMBS`, `P-FLAGS`, `P-OBJECTS`, `P-MINI`) and mission logic (`I-DESC`, `I-PHRASE2`, `I-UNITS`, `I-SUPPORT`, `I-PLAYERS`, `I-GROUPS`, `I-ZONES`, `I-MINES`, `I-SCRIPTS`).

---

## The 10 Single-Player Missions

| # | Mission Title | Year & Theater | Terrain Scheme | Key Tactical Theme & Dynamic AI |
|---|---|---|---|---|
| 1 | **India 1** — *Kohima: The Tennis Court* | 1944, Northeast India | `Summer` | Siege defense of Garrison Hill, air-supply drops, & 5th Indian Div armored relief |
| 2 | **India 2** — *Asal Uttar: Patton Nagar* | 1965, Punjab, India | `Summer` | Elastic horseshoe trap, flooded cane fields stalling enemy armor, 106mm RCL Jeep ambushes |
| 3 | **India 3** — *Longewala: Hold Until Dawn* | 1971, Thar Desert | `Desert` | 120 defenders stalling an armored regiment all night until dawn IAF Hunter airstrikes |
| 4 | **Israel 1** — *Abu-Ageila: Night Combined Arms* | 1967, Sinai | `Desert` | Helicopter paratroops silencing rear artillery, night mine-clearing, armored rear flank |
| 5 | **Israel 2** — *Valley of Tears: Golan Stand* | 1973, Golan Heights | `Desert` | Outnumbered Centurion Sho't Kal ridge defense, ammo logistics, holding till reserves arrive |
| 6 | **Eritrea 1941** — *Battle of Keren* | 1941, East Africa | `Desert` | 4th & 5th Indian Divisions scaling Mount Sanchil/Dologorodoc to clear Dongolaas Gorge for Matildas |
| 7 | **Libya 1942** — *Fortress Bir Hakeim* | 1942, North Africa | `Desert` | Free French 360° desert perimeter defense against Rommel for 16 days, followed by night breakout |
| 8 | **Finland 1940** — *Raate Road (Motti)* | 1940, Winter War | `Winter` | Fast camouflaged ski-infantry chopping a Soviet mechanized column into isolated *motti* pockets |
| 9 | **China 1942** — *Third Battle of Changsha* | 1941–42, Hunan | `Summer` | "Magnetic Warfare" — fighting retreat over sabotaged roads into urban horseshoe encirclement |
| 10 | **New Guinea 1942** — *Milne Bay* | 1942, Pacific | `Beach` | Australian & Papuan airfield defense in coastal mud against SNLF landings & Type 95 Ha-Go tanks |

*(Future Bonus Backlog: **India Bonus — Zoji La 1948** [Winter high-altitude armor at 11,553 ft], **Brazil 1945 — Monte Castello** [Winter Gothic Line], **Yugoslavia 1943 — Battle of the Neretva** [bridge deception].)*

---

## Detailed Historical & Mission Breakdown

### 1. `India 1` — Kohima: The Tennis Court (April–May 1944)
- **Historical Context:** Operation *U-Go* — the Japanese 15th Army's invasion of India. At Kohima Ridge, a tiny garrison (Assam Rifles, Royal West Kent, Gurkha/Indian detachments) held Garrison Hill and the Deputy Commissioner's tennis court against the Japanese 31st Division until the **5th Indian Division** & British 2nd Division broke through from Dimapur with Lee/Grant tanks hauled up steep mountain tracks.
- **Map & Objectives:**
  - *Primary:* Hold Garrison Hill & the Tennis Court Sector until relief arrives; clear enemy bunker ridges to reopen the Imphal Road.
  - *Secondary:* Protect the C-47 air-supply drop zone; destroy Japanese mountain artillery (`75mount` / `150mm.japanese`) shelling the perimeter.
- **AI & Scripting:**
  - Multi-wave Japanese night/flanking assaults (`AI_SOLD_FOLLOW`, `AIF_domAMBUSH`) targeting weak perimeter corners.
  - Periodic C-47 supply & paratroop drops (`b_c47` / `c47`) triggered while the drop zone stays clear.
  - Phase 2 counter-offensive triggers when armored relief (`india_lee_grant`, Gurkha & Punjab infantry) arrives on the northern road.

### 2. `India 2` — Asal Uttar: Patton Nagar (8–10 September 1965)
- **Historical Context:** In the fields near Khem Karan, Punjab, Indian forces (4th Mountain Division & 2nd Independent Armoured Brigade) broke irrigation canals to flood agricultural land and lured Pakistan's 1st Armoured Division (M47/M48 Pattons) into a U-shaped ambush in tall sugarcane fields, where **CQMH Abdul Hamid** and 106mm RCL jeep crews destroyed multiple tanks at close range.
- **Map & Objectives:**
  - *Primary:* Lure the enemy armored column into the central Horseshoe Zone, breach/flood the canal sluices (scripting muddy impassable/slow traps), and destroy the attacking Patton regiments.
  - *Secondary:* Keep the 106mm RCL ambush teams alive; recapture forward village outposts.
- **AI & Scripting:**
  - Enemy armored vanguard pushes aggressively down the center road; once inside the Horseshoe Zone, script triggers activate flooded mine/mud obstacles (`mines` + chokepoint triggers) while concealed Indian Centurions, AMX-13s, and RCL Jeeps open crossfire from the flanks.

### 3. `India 3` — Longewala: Hold Until Dawn (4–7 December 1971)
- **Historical Context:** A solitary company of ~120 men of the **23rd Battalion, Punjab Regiment** under Maj. Kuldip Singh Chandpuri held the elevated Thar Desert post at Longewala with one jeep-mounted 106mm RCL gun and 81mm mortars against ~40–45 Pakistani T-59/Sherman tanks and an infantry brigade. Sparse decoy barbed wire tricked enemy sappers into halting for hours until dawn, when **IAF Hawker Hunters** from Jaisalmer turned the jammed column into a "turkey shoot."
- **Map & Objectives:**
  - *Primary:* Hold the Longewala dune post until Dawn (countdown timer).
  - *Secondary:* Ambush lead tanks on the narrow desert track to block follow-on vehicles; deploy sappers/wire along the southern flank to delay enemy encirclement.
- **AI & Scripting:**
  - Intense night defense: enemy infantry/armor probe north/east/west approaches in staggered waves.
  - Hitting Dawn triggers **IAF Hawker Hunter air-strike flights** + AMX-13 reinforcement column from the east, switching AI from offensive push to chaotic retreat.

### 4. `Israel 1` — Abu-Ageila: Night Combined Arms (5–6 June 1967)
- **Historical Context:** Maj. Gen. Ariel Sharon's textbook night battle in the Sinai against Egypt's entrenched 2nd Infantry Division at Umm-Katef / Abu-Ageila, combining helicopter-borne paratroops hitting rear artillery, infantry clearing trench lines, sappers opening mine lanes, and Super Sherman / Centurion armor rolling into the enemy rear.
- **Map & Objectives:**
  - *Primary:* Drop paratroops behind the ridge to silence the Egyptian artillery batteries; clear two minefield corridors; capture the central Umm-Katef trench crossroads.
  - *Secondary:* Preserve sapper engineering squads; intercept Egyptian armored counter-reserve (`t-34-85` / `su_100_eg`).
- **AI & Scripting:**
  - Synchronized counter-battery & reserve tank reactions once outer trenches or artillery batteries fall.

### 5. `Israel 2` — Valley of Tears: Golan Stand (6–9 October 1973)
- **Historical Context:** In the northern Golan Heights, outnumbered Centurion ("Sho't Kal") crews of the IDF 7th Armored Brigade (including Lt. Col. Avigdor Kahalani) held fortified volcanic ramparts against massive Syrian T-55/T-62 armored assaults for four grueling days until the Syrian offensive collapsed just as Israeli reserves arrived.
- **Map & Objectives:**
  - *Primary:* Prevent Syrian armor from crossing the Booster / Hermonit ridge defense line until the reserve force reaches the sector.
  - *Secondary:* Protect ammunition supply trucks & repair vehicles (`bedford` / `sdkfz.11`-style recovery) behind the ridge; rescue immobilized tank crews.
- **AI & Scripting:**
  - Relentless multi-echelon Syrian tank + APC + artillery barrages testing hull-down positioning, target priority, and ammunition logistics.

### 6. `Eritrea 1941` — Battle of Keren: Dongolaas Gorge (Feb–Mar 1941)
- **Historical Context:** Often called the "Monte Cassino of East Africa," the **4th and 5th Indian Infantry Divisions** (alongside Free French and British units) assaulted jagged granite peaks (Mount Sanchil & Dologorodoc) defended by Italian Savoy Grenadiers, Alpini, and Eritrean Colonial troops while engineers cleared the dynamited Dongolaas Gorge for Matilda tanks ("Fletcher Force").
- **Map & Objectives:**
  - *Primary:* Seize Mount Sanchil and Fort Dologorodoc; clear the Dongolaas Gorge roadblock with sappers; drive Matilda tanks through into Keren town.
  - *Secondary:* Silence Italian reverse-slope mortar/howitzer batteries.
- **AI & Scripting:**
  - Vigorous Italian hill counter-attacks (`AIF_domAMBUSH`, `AI_SOLD_FOLLOW`) triggered every time a ridge objective is captured.

### 7. `Libya 1942` — Bir Hakeim: 16 Days of Fire (May–June 1942)
- **Historical Context:** 4,000 fighters of the 1st Free French Brigade (Foreign Legion, Pacific & African battalions) under Gen. Kœnig held the desert fort of Bir Hakeim for 16 days against Rommel's Afrika Korps and Italian forces, buying crucial time for the British 8th Army before executing a daring night breakout.
- **Map & Objectives:**
  - *Primary:* Hold the central Bir Hakeim perimeter through 4 escalating Axis mechanized + Stuka air waves; then break out southwest through the encirclement gap with at least 40% of your core force.
  - *Secondary:* Defend the water/ammo supply depot; shoot down Stuka dive-bombers with AA guns.
- **AI & Scripting:**
  - Phase 1: 360-degree probing & armored breaches. Phase 2: Breakout corridor patrol interception once the retreat command triggers.

### 8. `Finland 1940` — Raate Road: The Motti Trap (January 1–7, 1940)
- **Historical Context:** Outnumbered Finnish 9th Division ski troops cut the road-bound Soviet 44th Division along the snowbound Raate forest track into isolated pockets (*mottis*), paralyzed armor with roadblocks and AT teams, and annihilated the column in -40°C sub-arctic conditions.
- **Map & Objectives:**
  - *Primary:* Cut the Raate Road at 3 chokepoints to split the Soviet column; eliminate all 3 *motti* pockets; capture/hold the Haukila crossroads.
  - *Secondary:* Capture intact Soviet supply trucks & artillery before the enemy destroys them.
- **AI & Scripting:**
  - Road-bound Soviet column with scripted panic/breakout attempts once pockets are severed; Finnish ambush patrols appearing from flanking forest trails.

### 9. `China 1942` — Third Battle of Changsha (Dec 1941 – Jan 1942)
- **Historical Context:** The first major Allied land victory in the Pacific War following Pearl Harbor. Gen. Xue Yue's "Magnetic Warfare" sabotaged roads, evacuated supplies, let the Japanese 11th Army push into fortified Changsha city blocks held by the 10th Corps, and then closed a massive multi-army encirclement around their exhausted retreat.
- **Map & Objectives:**
  - *Primary:* Delay and draw the Japanese vanguard across the river into Changsha's inner urban box; hold the city core until flanking armies arrive; crush the trapped Japanese column.
  - *Secondary:* Blow up river bridges/supply depots ahead of the Japanese advance.
- **AI & Scripting:**
  - Aggressive Japanese initial push toward the city center; when Japanese units enter the urban trap and timer expires, flanking Chinese forces enter behind them and Japanese AI shifts to desperate breakout toward the northern river.

### 10. `New Guinea 1942` — Milne Bay: Mud & Kittyhawks (Aug–Sep 1942)
- **Historical Context:** First undisputed land defeat of Imperial Japanese forces in WWII. Australian 7th & 18th Brigades, Papuan scouts, and RAAF P-40 Kittyhawks defended three muddy coastal airstrips against Japanese SNLF night landings and Type 95 Ha-Go light tanks.
- **Map & Objectives:**
  - *Primary:* Repel the Japanese night landings and hold Airstrip No. 3; counterattack east along the coast to clear the landing beaches.
  - *Secondary:* Keep Airstrip No. 1 intact to retain RAAF P-40 Kittyhawk strafing support; disable the two Japanese Ha-Go tanks.
- **AI & Scripting:**
  - Amphibious night waves landing east of the strips (`japan.landing`), banzai charges across open runway zones, followed by coastal retreat defense.

---

## Custom Soldiers, Vehicles & Weapons Plan (`mod_units/`)

To keep development fast and compatible with `edit3.exe` and `game_exe.exe`, new units reuse existing `game_common.sue` 32-direction `.pck/.col/.hot` sprites while receiving **brand-new `UNITS\` definitions, weapon `SHOTS\`, and `desc.lng` names**:

| Custom Unit ID | Display Name | Used In | Base Sprite Reference | Custom Tactical Role |
|---|---|---|---|---|
| `assam_rifles` | Assam Rifles / Indian Infantry | India 1, Eritrea | `eguner` | Jungle/mountain light rifleman, high stealth & sight |
| `gurkha_kukri` | Gurkha Shock Trooper | India 1, Eritrea | `commando` | Elite close-combat/SMG & grenade shock infantry |
| `india_lee_grant` | M3 Lee / Grant (14th Army) | India 1 | `churchill` / `sherman.lll` | Heavy bunker-buster infantry support tank |
| `centurion_mk7` | Centurion Mk.7 (20-pdr/105mm) | India 2, Israel 1 | `comet` | Heavy armor, high accuracy, strong frontal protection |
| `amx_13_in` | AMX-13 Light Tank | India 2, India 3 | `chaffee` | Fast flanking autoloader light tank |
| `rcl_jeep_106` | 106mm RCL Anti-Tank Jeep | India 2, India 3 | `wyllis.mb.jeep` | Fast fragile ambush AT jeep with lethal HEAT round |
| `m48_patton` | M48 Patton | India 2 | `pershing` | Heavy opponent tank with 90mm long-range gun |
| `punjab_rifle` | 23 Punjab Infantry | India 3 | `eguner` | Fortified desert infantry with AT grenade/mortar support |
| `iaf_hunter` | IAF Hawker Hunter | India 3 | `spitfire.mk-xvl` | Fast ground-attack fighter-bomber |
| `type_59` | Type-59 Medium Tank | India 3 | `t-34-85` | Post-war medium tank |
| `super_sherman` | IDF M-51 Super Sherman | Israel 1 | `sherman.v` | Up-gunned 105mm tank killer |
| `shot_kal` | IDF Centurion Sho't Kal | Israel 2 | `comet` | Long-range hull-down sniper tank with high optics |
| `t55_sy` | T-55 Medium Tank | Israel 2 | `t-34-85` | Fast Soviet-bloc medium tank |
| `finn_ski_at` | Finnish Sissi Ski / AT Hunter | Finland 1940 | `sniper` / `rats` | High-speed snow stealth + close-range AT ambush |
| `china_10corps` | NRA 10th Corps Defender | China 1942 | `jguner` / `rguner` | Stubborn urban defense infantry |
| `aif_jungle` | Australian 18th Bde Diggers | New Guinea 1942 | `esmguner` | Bren/SMG jungle specialists + Boys AT rifle |

---

## Next Development Phases

1. **Phase A — Build `tools/` (`sue_tool.py` & `ssm_tool.py`)**:
   - Pack/unpack `FZFS` `.sue` archives (`desc_common.sue`, `lng.sue`) cleanly.
   - Inspect, clone, and modify `.ssm` terrain templates & mission chunks (`I-DESC`, `I-PHRASE2`, `I-UNITS`, `I-SUPPORT`, `I-PLAYERS`, `I-GROUPS`, `I-ZONES`, `I-SCRIPTS`).
2. **Phase B — Build Custom Units Pack (`mod_units/`)**:
   - Generate `mod_desc.sue` & `mod_lng.sue` overlay (plus safe `sudtest.ini` switcher).
3. **Phase C — Build & Playtest Mission Batch 1 (`India 1`, `India 2`, `India 3`)**:
   - Build terrain, place units/zones, script AI & story, deploy to `maps\single\`, and test live in `game_exe.exe`!
4. **Phase D — Build & Playtest Missions 4–10 (`Israel 1`, `Israel 2`, `Keren`, `Bir Hakeim`, `Raate Road`, `Changsha`, `Milne Bay`)**:
   - Complete all 10 single-player missions, balance AI difficulty, and prepare final git release.
