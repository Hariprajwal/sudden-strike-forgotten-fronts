#!/usr/bin/env python3
"""
mission_lib.py — Clean, verified mission construction library for Sudden Strike: Resource War.

Handles:
- Loading stock + custom unit crew/ammo metadata so vehicles never spawn unmanned.
- Snapping all coordinates onto guaranteed passable (P-OBSTACLES == 15) terrain cells.
- Sculpting custom Desert (scheme=3) and Winter (scheme=1) battlefields with verified objects.
- Assembling complete MS2S .ssm single-player missions.
"""

from __future__ import annotations

import random
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import ssm_tool, sue_tool

GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")


@dataclass
class UnitSpec:
    uid: str
    crew_unit: str = ""
    crew_number: int = 0
    is_mech: bool = False


def load_unit_catalog() -> Dict[str, UnitSpec]:
    """Read stock desc_common.sue + custom mod_units/desc_src to know every unit's crew reqs."""
    raw_items = sue_tool.extract_all(GAME_DIR / "desc_common.sue")
    mod_dir = ROOT / "mod_units" / "desc_src" / "UNITS"
    if mod_dir.is_dir():
        for p in mod_dir.iterdir():
            if p.is_file():
                raw_items[f"UNITS\\{p.name}"] = p.read_bytes()

    cat: Dict[str, UnitSpec] = {}
    for k, raw in raw_items.items():
        if not k.startswith("UNITS\\"):
            continue
        uid = k.split("\\", 1)[1]
        txt = raw.decode("cp1252", errors="replace")
        cu = ""
        cn = 0
        mech = False
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith("crew_unit "):
                cu = s.split(None, 1)[1].strip()
            elif s.startswith("crew_number "):
                try:
                    cn = int(s.split(None, 1)[1].strip())
                except ValueError:
                    cn = 0
            elif s.startswith("mech "):
                mech = s.split(None, 1)[1].strip() == "1"
        cat[uid] = UnitSpec(uid=uid, crew_unit=cu, crew_number=cn, is_mech=mech)
    return cat


_ASCII_TRANS = str.maketrans(
    {
        "\u2014": " - ",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
    }
)


def to_engine_ascii(text: str) -> str:
    """Normalize text to strict 7-bit ASCII because n2Menu AcquireUnicode halts on >=0x80 bytes."""
    cleaned = text.translate(_ASCII_TRANS)
    cleaned.encode("ascii")
    return cleaned


class MissionAssembler:
    """High-level builder for a single Sudden Strike: Resource War .ssm mission."""

    def __init__(
        self,
        title: str,
        terrain: Dict[str, bytes],
        base_unames: Sequence[str],
        custom_ids: Sequence[str],
        catalog: Dict[str, UnitSpec],
        players: Sequence[ssm_tool.PlayerConfig],
        template_players_raw: Optional[bytes] = None,
    ) -> None:
        self.title = title
        self.terrain = {k: v for k, v in terrain.items() if not k.startswith("_")}
        self._is_custom_terrain = bool(terrain.get("_CUSTOM_TERRAIN", False))
        self._road_corridors = tuple(terrain.get("_ROADS", ()))
        self._road_splines = tuple(terrain.get("_ROAD_SPLINES", ()))
        self._orig_mini = self.terrain.get("P-MINI")
        self._orig_obs = self.terrain.get("P-OBSTACLES")
        self._orig_flags = self.terrain.get("P-FLAGS")
        self.scheme, self.w, self.h = struct.unpack("<3I", self.terrain["P-INFO"])
        self.catalog = catalog
        self.unames, self.uid_map = ssm_tool.build_modded_unames(base_unames, custom_ids)
        self.players = list(players)
        self.template_players_raw = template_players_raw

        self.briefing = ""
        self.phrases: Dict[int, str] = {}
        self.units: List[ssm_tool.MapUnit] = []
        self.support: List[List[ssm_tool.SupportUnit]] = [[] for _ in range(64)]
        self.groups: Dict[int, dict] = {}
        self.flags: Dict[int, Tuple[int, int, int]] = {}
        self.objects: Dict[int, Tuple[int, int]] = {}
        self.zones = ssm_tool.ZoneGrid(self.w, self.h)
        self.mines = bytearray(self.w * self.h)
        self.scripts = ssm_tool.ScriptBuilder()
        self._occupied: set[Tuple[int, int]] = set()
        self.facilities: List[dict] = []

    def is_passable(self, tx: int, ty: int) -> bool:
        if tx < 3 or ty < 3 or tx >= self.w - 3 or ty >= self.h - 3:
            return False
        idx = ty * self.w + tx
        obs = struct.unpack_from("<H", self.terrain["P-OBSTACLES"], idx * 2)[0]
        fl = struct.unpack_from("<I", self.terrain["P-FLAGS"], idx * 4)[0]
        return obs == 15 and (fl & 0x0FF0) != 0x06F0

    def find_passable(self, tx: int, ty: int, max_radius: int = 28, allow_occupied: bool = False) -> Tuple[int, int]:
        tx = max(3, min(self.w - 4, tx))
        ty = max(3, min(self.h - 4, ty))
        for r in range(max_radius + 1):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if abs(dx) != r and abs(dy) != r:
                        continue
                    nx, ny = tx + dx, ty + dy
                    if self.is_passable(nx, ny):
                        if allow_occupied or (nx, ny) not in self._occupied:
                            return nx, ny
        raise ValueError(f"{self.title}: no dry passable tile near ({tx},{ty}) within r={max_radius}")

    def make_crew(self, uid: str, player: int, grp: int, expa: int = 20) -> List[ssm_tool.SubUnit]:
        spec = self.catalog.get(uid)
        if not spec or spec.crew_number <= 0 or not spec.crew_unit:
            return []
        cu = spec.crew_unit
        if cu not in self.uid_map:
            cu = {0: "etankist", 1: "dtankist", 2: "etankist"}.get(player, "etankist")
        return [
            ssm_tool.SubUnit(uid=cu, grp=grp, hp=100, ammo=100, expa=expa, morale=50, fuel=100)
            for _ in range(spec.crew_number)
        ]

    def spawn_unit(
        self,
        uid: str,
        tx: int,
        ty: int,
        player: int = 0,
        grp: int = 0,
        direction: int = 0,
        hp: int = 100,
        ammo: int = 100,
        expa: int = 20,
        passengers: Optional[List[ssm_tool.SubUnit]] = None,
        lives: int = 0,
    ) -> ssm_tool.MapUnit:
        if uid not in self.uid_map:
            raise KeyError(f"Unit {uid!r} not in I-UNAMES")
        ptx, pty = self.find_passable(tx, ty)
        self._occupied.add((ptx, pty))
        crew = self.make_crew(uid, player, grp, expa=expa)
        u = ssm_tool.MapUnit(
            uid=uid,
            x=ptx * 32 + 16,
            y=pty * 32 + 16,
            player=player,
            direction=direction & 31,
            grp=grp,
            hp=hp,
            ammo=ammo,
            expa=expa,
            lives=lives,
            morale=60,
            fuel=100,
            crew=crew,
            passengers=list(passengers) if passengers else [],
        )
        self.units.append(u)
        return u

    def spawn_squad(
        self,
        uids: Sequence[str],
        cx: int,
        cy: int,
        player: int = 0,
        grp: int = 0,
        direction: int = 0,
        expa: int = 20,
        spread: int = 2,
    ) -> None:
        for i, uid in enumerate(uids):
            ox = ((i % 4) - 1) * spread
            oy = ((i // 4) - 1) * spread
            self.spawn_unit(uid, cx + ox, cy + oy, player=player, grp=grp, direction=direction, expa=expa)

    def spawn_supply_truck(self, uid: str, tx: int, ty: int, player: int = 0, grp: int = 0, direction: int = 0) -> None:
        cargo = [ssm_tool.SubUnit(uid="ammo.box", grp=grp, hp=100, ammo=100, expa=0, morale=50, fuel=100) for _ in range(8)]
        cargo += [ssm_tool.SubUnit(uid="spare.parts", grp=grp, hp=100, ammo=100, expa=0, morale=50, fuel=100) for _ in range(2)]
        self.spawn_unit(uid, tx, ty, player=player, grp=grp, direction=direction, passengers=cargo)

    def add_support_convoy(
        self,
        block_idx: int,
        unit_defs: Sequence[Tuple[str, int, int]],
        player: int = 0,
        expa: int = 25,
        include_ammo_truck: Optional[str] = None,
    ) -> None:
        """
        Populate I-SUPPORT[block_idx].
        unit_defs: sequence of (uid, grp, count).
        """
        blk: List[ssm_tool.SupportUnit] = []
        for uid, grp, count in unit_defs:
            if uid not in self.uid_map:
                raise KeyError(f"Support unit {uid!r} not in I-UNAMES")
            for _ in range(count):
                crew = self.make_crew(uid, player, grp, expa=expa)
                blk.append(
                    ssm_tool.SupportUnit(
                        uid=uid, grp=grp, hp=100, ammo=100, expa=expa,
                        lives=0, morale=60, fuel=100, crew=crew,
                    )
                )
        if include_ammo_truck:
            grp0 = unit_defs[0][1] if unit_defs else 0
            crew = self.make_crew(include_ammo_truck, player, grp0, expa=expa)
            cargo = [ssm_tool.SubUnit(uid="ammo.box", grp=grp0) for _ in range(8)]
            blk.append(
                ssm_tool.SupportUnit(
                    uid=include_ammo_truck, grp=grp0, hp=100, ammo=100, expa=expa,
                    lives=0, morale=60, fuel=100, crew=crew, passengers=cargo,
                )
            )
        self.support[block_idx] = blk

    def set_flag(self, flag_id: int, tx: int, ty: int, owner: int = 16) -> Tuple[int, int]:
        ptx, pty = self.find_passable(tx, ty, max_radius=14, allow_occupied=True)
        # Keep flags slightly inset from border so reinforcement convoys enter cleanly
        ptx = max(3, min(self.w - 4, ptx))
        pty = max(3, min(self.h - 4, pty))
        ssm_tool.clear_obstacles_rect(self.terrain, ptx - 1, pty - 1, ptx + 1, pty + 1)
        self.flags[flag_id] = (ptx, pty, owner)
        return ptx, pty

    def next_free_support_block(self) -> int:
        """Return the lowest unused I-SUPPORT block index (0..63)."""
        for idx, blk in enumerate(self.support):
            if not blk:
                return idx
        raise RuntimeError("No free I-SUPPORT block slots remaining (all 64 used)")

    def alloc_phrase(self, text: str, start_from: int = 40) -> int:
        """Store a radio phrase in an unused I-PHRASE2 slot and return its index."""
        idx = max(start_from, (max(self.phrases) + 1) if self.phrases else start_from)
        while idx in self.phrases:
            idx += 1
        if idx >= 100:
            # Fallback: pack into earliest unused slot >= 0
            for candidate in range(100):
                if candidate not in self.phrases:
                    idx = candidate
                    break
            else:
                raise RuntimeError("No free I-PHRASE2 slots remaining (0..99 all used)")
        self.phrases[idx] = text
        return idx

    def find_dry_door_tile(self, tx: int, ty: int, max_radius: int = 6) -> Tuple[int, int]:
        """Find a dry passable yard tile just outside a building center (tx, ty)."""
        for r in range(2, max_radius + 1):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    nx = max(3, min(self.w - 4, tx + dx))
                    ny = max(3, min(self.h - 4, ty + dy))
                    if self.is_passable(nx, ny):
                        return nx, ny
        return self.find_passable(tx, ty, max_radius=max(max_radius, 12), allow_occupied=True)

    def place_dom_building(self, tx: int, ty: int, dom_id: int, clear_r: int = 3) -> None:
        """
        Place a verified scheme-appropriate DOM building visual in P-OBJECTS and clear
        surrounding land obstacles (never touching water tiles).
        """
        ptx, pty = self.find_passable(tx, ty, max_radius=8, allow_occupied=True)
        ssm_tool.clear_obstacles_rect(self.terrain, ptx - clear_r, pty - clear_r, ptx + clear_r, pty + clear_r)
        ssm_tool.add_terrain_objects(self.terrain, [(ptx * 32, pty * 32, 6, dom_id, 0)])

    def add_capturable_facility(
        self,
        *,
        name: str,
        tx: int,
        ty: int,
        zone_id: int,
        flag_id: int,
        cell_id: int,
        timer_id: int,
        grp_id: int,
        unit_specs: Sequence[Tuple[str, int]],
        capture_text: str,
        lost_text: str,
        spawn_text: str,
        period_sec: int = 85,
        first_delay_sec: int = 25,
        max_alive: int = 16,
        zone_radius: int = 5,
        expa: int = 40,
        dom_id: Optional[int] = None,
        include_ammo_truck: Optional[str] = None,
    ) -> dict:
        """
        Wire a genuine Sudden Strike: Resource War capturable Hospital or Workshop/Factory.

        Matches stock SSRW missions (OneProblem.ssm / tutorial.ssm):
        - Paints a capture perimeter zone around (tx, ty)
        - Places an interior spawn flag (owner=1) on an open dry yard tile inside the zone
        - Adds a periodic I-SUPPORT block under player=0 direct control (group=grp_id)
        - Compiles a repeating (once=False) CELL + SPER/STRT/STPT + UPL + UG + SRFS
          state machine so holding or recapturing the facility yields troops or repaired armor.
        """
        if flag_id in self.flags:
            raise ValueError(f"Facility flag_id={flag_id} already in use")
        if dom_id is not None:
            self.place_dom_building(tx, ty, dom_id, clear_r=max(3, zone_radius - 1))

        # Paint capture zone around the facility yard without touching deep water
        r = max(3, zone_radius)
        for y in range(max(2, ty - r), min(self.h - 2, ty + r + 1)):
            for x in range(max(2, tx - r), min(self.w - 2, tx + r + 1)):
                if (x - tx) ** 2 + (y - ty) ** 2 <= r * r:
                    idx = y * self.w + x
                    obs = struct.unpack_from("<H", self.terrain["P-OBSTACLES"], idx * 2)[0]
                    fl = struct.unpack_from("<I", self.terrain["P-FLAGS"], idx * 4)[0]
                    if obs != 3840 and (fl & 0x0FF0) != 0x06F0:
                        self.zones.paint_rect(zone_id, x, y, x, y)

        fx, fy = self.find_dry_door_tile(tx, ty, max_radius=max(3, r - 1))
        # Ensure flag stays inside the facility capture zone
        self.zones.paint_rect(zone_id, max(2, fx - 1), max(2, fy - 1), min(self.w - 3, fx + 1), min(self.h - 3, fy + 1))
        self.set_flag(flag_id, fx, fy, owner=1)

        block_idx = self.next_free_support_block()
        self.add_support_convoy(
            block_idx,
            [(uid, grp_id, cnt) for uid, cnt in unit_specs],
            player=0,
            expa=expa,
            include_ammo_truck=include_ammo_truck,
        )

        p_cap = self.alloc_phrase(capture_text)
        p_lost = self.alloc_phrase(lost_text)
        p_spawn = self.alloc_phrase(spawn_text)

        sb = self.scripts
        sb.add(sb.c_mist(), sb.a_set_cell(cell_id, 0), once=True)

        # Capture when player >= 1 unit inside zone & 0 enemy units contesting (repeats whenever lost & retaken)
        cap_cond = sb.c_and(
            sb.c_cell_eq(cell_id, 0),
            sb.c_and(
                sb.c_units_in_loc_player_gt(0, zone_id, 0),
                sb.c_not(sb.c_units_in_loc_player_gt(1, zone_id, 0)),
            ),
        )
        cap_act = (
            sb.a_set_cell(cell_id, 2)
            + sb.a_phrase(p_cap)
            + sb.a_set_timer_period(timer_id, period_sec)
            + sb.a_start_timer(timer_id, first_delay_sec)
        )
        sb.add(cap_cond, cap_act, once=False)

        # Enemy incursion or loss pauses production and resets state to 0
        lost_cond = sb.c_and(sb.c_cell_eq(cell_id, 2), sb.c_units_in_loc_player_gt(1, zone_id, 0))
        lost_act = sb.a_stop_timer(timer_id) + sb.a_set_cell(cell_id, 0) + sb.a_phrase(p_lost)
        sb.add(lost_cond, lost_act, once=False)

        # Periodic production while controlled and garrison group is under pop cap
        prod_cond = sb.c_and(
            sb.c_and(sb.c_timer(timer_id), sb.c_cell_eq(cell_id, 2)),
            sb.c_units_in_group_lt(grp_id, max_alive, utype=3),
        )
        prod_act = sb.a_send_reinf(0, block_idx, flag_id, zone_id, 0) + sb.a_phrase(p_spawn)
        sb.add(prod_cond, prod_act, once=False)

        info = {
            "name": name,
            "tx": tx,
            "ty": ty,
            "flag_id": flag_id,
            "flag_xy": (fx, fy),
            "zone_id": zone_id,
            "cell_id": cell_id,
            "timer_id": timer_id,
            "grp_id": grp_id,
            "block_idx": block_idx,
            "dom_id": dom_id,
        }
        self.facilities.append(info)
        return info

    def paint_minefield(self, x0: int, y0: int, x1: int, y1: int, mine_type: int = 1, density: float = 0.35, seed: int = 42) -> None:
        rng = random.Random(seed)
        for y in range(max(2, y0), min(self.h - 2, y1 + 1)):
            for x in range(max(2, x0), min(self.w - 2, x1 + 1)):
                if self.is_passable(x, y) and rng.random() < density:
                    self.mines[y * self.w + x] = mine_type

    def build_ssm(self, out_path: Path) -> None:
        # Preserve authentic high-detail Fireglow P-MINI on stock template maps;
        # always re-render full layered tactical minimap for procedural custom terrain.
        if self._is_custom_terrain or "P-MINI" not in self.terrain or len(self.terrain["P-MINI"]) != 32768:
            self.terrain["P-MINI"] = ssm_tool.synthesize_minimap(
                self.terrain["P-RHOMBS"],
                self.terrain["P-OBSTACLES"],
                self.w,
                self.h,
                self.scheme,
                flags=self.terrain.get("P-FLAGS"),
                objects=self.terrain.get("P-OBJECTS"),
                roads=self._road_corridors,
                road_splines=self._road_splines,
            )
        chunks = {k: v for k, v in self.terrain.items() if not k.startswith("_")}
        clean_briefing = to_engine_ascii(self.briefing)
        clean_phrases = {k: to_engine_ascii(v) for k, v in self.phrases.items()}
        chunks["I-DESC"] = (
            clean_briefing.replace("\n", "\r\n").replace("\r\r\n", "\r\n")
        ).encode("ascii")
        chunks["I-UNAMES"] = ssm_tool.serialize_unames(self.unames)
        chunks["I-UNITS"] = ssm_tool.serialize_units(self.units, self.uid_map)
        chunks["I-SUPPORT"] = ssm_tool.serialize_support(self.support, self.uid_map)
        chunks["I-PLAYERS"] = ssm_tool.build_players_chunk(self.players, self.template_players_raw)
        chunks["I-GROUPS"] = ssm_tool.build_groups_chunk(self.groups)
        chunks["I-ZONES"] = self.zones.to_bytes()
        chunks["I-MINES"] = bytes(self.mines)
        chunks["I-PHRASE2"] = ssm_tool.build_phrases_chunk(clean_phrases, 100)
        chunks["I-FLAGS"] = ssm_tool.build_flags_chunk(self.flags)
        chunks["I-OBJECTS"] = ssm_tool.build_objects_chunk(self.objects)
        chunks["I-WOOFERS"] = b"\x00\x00\x00\x00"
        chunks["I-SCRIPTS"] = self.scripts.to_bytes()
        chunks["I-MISXINF"] = b"\x00" * 392
        if "I-JPG1024" not in chunks:
            chunks["I-JPG1024"] = b""
        for bname in ssm_tool.CHUNK_ORDER:
            if bname.startswith("I-BRF"):
                chunks.setdefault(bname, b"")
        ssm_tool.save_ssm_chunks(chunks, out_path)


# ---------------------------------------------------------------------------
# Custom Terrain Generators (Desert & Winter)
# ---------------------------------------------------------------------------

def harvest_desert_object_palette(desert_ssm_path: Path) -> Dict[int, List[Tuple[int, int, int, int, int]]]:
    """Extract verified (b5, b6, b7, b8, b9) object templates by layer from Desert.ssm."""
    _, _, ch = ssm_tool.load_raw_chunks(desert_ssm_path)
    po = ch["P-OBJECTS"]
    by_layer: Dict[int, set] = {}
    for i in range(len(po) // 10):
        _x, _y, layer, b5, b6, b7, b8, b9 = struct.unpack_from("<HHBBBBBB", po, i * 10)
        by_layer.setdefault(layer, set()).add((b5, b6, b7, b8, b9))
    return {k: sorted(v) for k, v in by_layer.items()}


def _dune_height(x: int, y: int, seed: int, base: int = 16, amp: float = 2.0) -> int:
    """Deterministic multi-octave organic dune/drift height field."""
    n = ssm_tool._fbm_noise(x, y, seed)
    n2 = ssm_tool._fbm_noise(x * 2, y * 2, seed + 97) * 0.5
    return max(8, min(26, int(round(base + (n + n2) * amp * 2.0))))


def create_desert_terrain(
    desert_ssm_path: Path,
    size: int = 128,
    seed: int = 100,
    ridge_rects: Sequence[Tuple[int, int, int, int]] = (),
    fort_boxes: Sequence[Tuple[int, int, int, int]] = (),
    road_corridors: Sequence[Tuple[int, int, int, int]] = (),
    crater_zones: Sequence[Tuple[int, int, int, int, int]] = (),
    road_splines: Sequence[Sequence[Tuple[int, int]]] = (),
    oct_forts: Sequence[Tuple[int, int, int]] = (),
    extra_doms: Sequence[Tuple[int, int]] = (),
) -> Dict[str, bytes]:
    """
    Build a distinct 128x128 Desert (scheme=3) battlefield using verified Desert.ssm
    flat sand tiles (0..9), rolling dune contours, FBM-sculpted granite ridges, oasis groves,
    fortified compounds, and curved desert tracks.
    """
    rng = random.Random(seed)
    _, _, des = ssm_tool.load_raw_chunks(desert_ssm_path)
    palette = harvest_desert_object_palette(desert_ssm_path)

    n = size * size
    rhombs = bytearray(n * 4)
    flags = bytearray(n * 4)
    flags2 = bytearray(n)
    obstacles = bytearray(n * 2)

    # Organic sweeping desert dunes & undulating wadis across open terrain
    heights = [_dune_height(x, y, seed + 11, base=16, amp=2.8) for y in range(size) for x in range(size)]
    obs_grid = [15] * n

    pobj = bytearray()

    def add_raw_obj(px: int, py: int, layer: int, tmpl: Tuple[int, int, int, int, int]) -> None:
        if 16 <= px < size * 32 - 16 and 16 <= py < size * 32 - 16:
            pobj.extend(struct.pack("<HHBBBBBB", px, py, layer, *tmpl))

    # Rich ground scrub/pebble variation (layer 5 trop)
    if 5 in palette:
        for _ in range(480):
            tx, ty = rng.randint(3, size - 4), rng.randint(3, size - 4)
            add_raw_obj(tx * 32 + 16, ty * 32 + 16, 5, rng.choice(palette[5]))

    # Sculpt asymmetric jagged geological rocky massifs inside each ridge_rect silhouette
    import math
    rock_tmpls = palette.get(3, [(0, 179, 0, 179, 0)])
    tree_tmpls = palette.get(4, [])
    for ri, (rx0, ry0, rx1, ry1) in enumerate(ridge_rects):
        cx, cy = (rx0 + rx1) * 0.5, (ry0 + ry1) * 0.5
        hx, hy = max(1.0, (rx1 - rx0) * 0.5), max(1.0, (ry1 - ry0) * 0.5)
        ang = (ri * 0.87 + seed * 0.13) % 3.14
        ca, sa = math.cos(ang), math.sin(ang)
        for y in range(max(0, ry0), min(size, ry1 + 1)):
            for x in range(max(0, rx0), min(size, rx1 + 1)):
                dxn = (x - cx) / hx
                dyn = (y - cy) / hy
                # Skew slightly per ridge index so parallel cliffs look geological, not mirrored
                rxn = dxn * ca - dyn * sa * 0.35
                ryn = dxn * sa * 0.35 + dyn * ca
                ell = (rxn * rxn * 0.78 + ryn * ryn * 0.78) ** 0.5
                wobble = (
                    ssm_tool._fbm_noise(x * 1.1, y * 1.1, seed + 303 + ri * 41) * 0.58
                    + ssm_tool._fbm_noise(x * 2.7, y * 2.7, seed + 709 + ri * 17) * 0.28
                )
                if ell + wobble > 0.94:
                    # Rocky scree apron on eroded edges: elevated but passable!
                    idx = y * size + x
                    heights[idx] = max(heights[idx], 18)
                    if rng.random() < 0.14:
                        add_raw_obj(x * 32 + 16, y * 32 + 16, 3, rng.choice(rock_tmpls))
                    continue
                idx = y * size + x
                core = max(0.0, 1.0 - (ell + wobble * 0.45))
                heights[idx] = max(heights[idx], min(27, int(round(19.0 + core * 8.0))))
                obs_grid[idx] = 240
                if rng.random() < 0.34:
                    add_raw_obj(x * 32 + 16, y * 32 + 16, 3, rng.choice(rock_tmpls))

    # Smooth talus foothill slopes outside impassable crags
    for y in range(1, size - 1):
        for x in range(1, size - 1):
            idx = y * size + x
            if obs_grid[idx] == 15:
                if any(obs_grid[(y + dy) * size + (x + dx)] != 15 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    heights[idx] = max(heights[idx], 18)
                    if rng.random() < 0.18:
                        add_raw_obj(x * 32 + 16, y * 32 + 16, 3, rng.choice(rock_tmpls))

    # Fortified compounds, villages, perimeter walls & oasis palms
    dom_tmpls = [t for t in palette.get(6, []) if t[4] == 0] or palette.get(6, [])
    zabor_tmpls = palette.get(7, [])
    for fx0, fy0, fx1, fy1 in fort_boxes:
        if dom_tmpls:
            cx, cy = (fx0 + fx1) // 2, (fy0 + fy1) // 2
            for bx, by in [
                (cx - 5, cy - 3), (cx + 5, cy - 3), (cx - 5, cy + 3), (cx + 5, cy + 3),
                (cx, cy - 4), (cx, cy + 4),
            ]:
                add_raw_obj(bx * 32, by * 32, 6, rng.choice(dom_tmpls))
        if zabor_tmpls:
            for x in range(fx0, fx1 + 1, 2):
                if abs(x - (fx0 + fx1) // 2) > 3:
                    add_raw_obj(x * 32, fy0 * 32, 7, rng.choice(zabor_tmpls))
                    add_raw_obj(x * 32, fy1 * 32, 7, rng.choice(zabor_tmpls))
            for y in range(fy0, fy1 + 1, 2):
                if abs(y - (fy0 + fy1) // 2) > 3:
                    add_raw_obj(fx0 * 32, y * 32, 7, rng.choice(zabor_tmpls))
                    add_raw_obj(fx1 * 32, y * 32, 7, rng.choice(zabor_tmpls))
        if tree_tmpls:
            for _ in range(32):
                tx = rng.randint(max(3, fx0 - 8), min(size - 4, fx1 + 8))
                ty = rng.randint(max(3, fy0 - 8), min(size - 4, fy1 + 8))
                add_raw_obj(tx * 32 + 16, ty * 32 + 16, 4, rng.choice(tree_tmpls))

    # Optional octagonal perimeter earthworks / fortress ring (e.g. Bir Hakeim)
    if zabor_tmpls:
        import math
        for ocx, ocy, orad in oct_forts:
            for deg in range(0, 360, 7):
                # Leave crisp N/S/E/W convoy gates open
                if min(deg % 90, 90 - (deg % 90)) < 12:
                    continue
                rad = math.radians(deg)
                wx = int(round(ocx + math.cos(rad) * orad))
                wy = int(round(ocy + math.sin(rad) * orad))
                add_raw_obj(wx * 32, wy * 32, 7, rng.choice(zabor_tmpls))

    if dom_tmpls:
        for bx, by in extra_doms:
            add_raw_obj(bx * 32, by * 32, 6, rng.choice(dom_tmpls))

    # Additional scattered desert palm groves / wadi scrub copses
    if tree_tmpls:
        for _ in range(24):
            gx, gy = rng.randint(8, size - 9), rng.randint(8, size - 9)
            if obs_grid[gy * size + gx] == 15:
                for _ in range(rng.randint(3, 7)):
                    tx = max(3, min(size - 4, gx + rng.randint(-3, 3)))
                    ty = max(3, min(size - 4, gy + rng.randint(-3, 3)))
                    add_raw_obj(tx * 32 + 16, ty * 32 + 16, 4, rng.choice(tree_tmpls))

    # Craters (layer 9 vor)
    vor_tmpls = palette.get(9, [])
    if vor_tmpls:
        for cx0, cy0, cx1, cy1, cnt in crater_zones:
            for _ in range(cnt):
                tx, ty = rng.randint(cx0, cx1), rng.randint(cy0, cy1)
                add_raw_obj(tx * 32 + 16, ty * 32 + 16, 9, rng.choice(vor_tmpls))

    # Ensure road corridors are 100% passable & smoothly graded
    for cx0, cy0, cx1, cy1 in road_corridors:
        for y in range(max(0, cy0), min(size, cy1 + 1)):
            for x in range(max(0, cx0), min(size, cx1 + 1)):
                idx = y * size + x
                heights[idx] = 16
                obs_grid[idx] = 15

    for idx in range(n):
        tile = rng.randint(0, 9)
        struct.pack_into("<I", rhombs, idx * 4, (heights[idx] << 16) | tile)
        struct.pack_into("<I", flags, idx * 4, 32768)
        struct.pack_into("<H", obstacles, idx * 2, obs_grid[idx])

    splines = list(road_splines)
    return {
        "P-INFO": struct.pack("<3I", 3, size, size),
        "P-MINI": ssm_tool.synthesize_minimap(
            bytes(rhombs), bytes(obstacles), size, size, 3,
            flags=bytes(flags), objects=bytes(pobj), roads=road_corridors, road_splines=splines,
        ),
        "P-LNAMES": des["P-LNAMES"],
        "P-RHOMBS": bytes(rhombs),
        "P-FLAGS": bytes(flags),
        "P-FLAGS2": bytes(flags2),
        "P-OBSTACLES": bytes(obstacles),
        "P-AIRFIELDS": b"\x00" * 3456,
        "P-OBJECTS": bytes(pobj),
        "_CUSTOM_TERRAIN": True,
        "_ROADS": list(road_corridors),
        "_ROAD_SPLINES": splines,
    }


def create_winter_terrain(
    desert_ssm_path: Path,
    size: int = 128,
    seed: int = 1940,
    road_y0: int = 56,
    road_y1: int = 70,
) -> Dict[str, bytes]:
    """
    Build a genuine Winter (scheme=1) 128x128 snow-forest battlefield (Raate Road)
    using verified Winter tile IDs (0..7) and validated Winter tree/vor/dom IDs.
    Off-road deep taiga snow blocks vehicles (obs=240) except along Raate Road and ski trails!
    """
    rng = random.Random(seed)
    _, _, des = ssm_tool.load_raw_chunks(desert_ssm_path)  # for identical P-LNAMES header

    n = size * size
    rhombs = bytearray(n * 4)
    flags = bytearray(n * 4)
    flags2 = bytearray(n)
    obstacles = bytearray(n * 2)

    road_corridors = [
        (0, road_y0, size - 1, road_y1),           # Main E-W Raate Road
        (10, 20, size - 10, 34),                 # North forest ski trail
        (10, 92, size - 10, 106),                # South forest ski trail
        (20, 18, 34, 110),                       # West cross track
        (56, 18, 74, 110),                       # Haukila crossroads track
        (94, 18, 110, 110),                      # East cross track
    ]

    # Winding Karelian forest roads & ski trails traced gracefully inside the corridors
    road_splines = [
        [(0, 63), (26, 62), (48, 65), (65, 63), (88, 61), (104, 64), (127, 63)],  # Raate Road
        [(12, 27), (35, 25), (64, 27), (95, 29), (116, 26)],                      # North ski trail
        [(12, 99), (38, 101), (64, 98), (90, 97), (116, 100)],                    # South ski trail
        [(27, 20), (28, 42), (26, 63), (27, 82), (28, 106)],                      # West flank trail
        [(65, 20), (63, 42), (65, 63), (66, 82), (64, 106)],                      # Haukila track
        [(102, 20), (103, 42), (101, 64), (102, 82), (101, 106)],                 # East trail
    ]

    # Rolling sub-arctic taiga hills rising outside cleared corridors + frozen Suomussalmi lakes
    for y in range(size):
        for x in range(size):
            idx = y * size + x
            tile = rng.randint(0, 7)
            in_road = (road_y0 <= y <= road_y1)
            in_north_trail = (20 <= y <= 34 and 10 <= x <= size - 10)
            in_south_trail = (92 <= y <= 106 and 10 <= x <= size - 10)
            in_cross = (56 <= x <= 74 and 18 <= y <= 110) or (94 <= x <= 110 and 18 <= y <= 110) or (20 <= x <= 34 and 18 <= y <= 110)
            core_passable = in_road or in_north_trail or in_south_trail or in_cross

            # Organic snow glades / meadow fingers branching out from corridors so forest edges
            # look natural rather than ruler-straight, while never blocking any road or trail!
            edge_dist = min(
                abs(y - (road_y0 + road_y1) * 0.5) - (road_y1 - road_y0) * 0.5,
                abs(y - 27.0) - 7.0 if 10 <= x <= size - 10 else 99.0,
                abs(y - 99.0) - 7.0 if 10 <= x <= size - 10 else 99.0,
                abs(x - 27.0) - 7.0 if 18 <= y <= 110 else 99.0,
                abs(x - 65.0) - 9.0 if 18 <= y <= 110 else 99.0,
                abs(x - 102.0) - 8.0 if 18 <= y <= 110 else 99.0,
            )
            glade_noise = ssm_tool._fbm_noise(x * 0.85, y * 0.85, seed + 511)
            natural_glade = (edge_dist < 8.5 and (glade_noise - edge_dist * 0.042) > -0.10) or (glade_noise > 0.16)
            passable = core_passable or natural_glade

            # Frozen taiga lakes tucked cleanly inside locked pine islands away from all passable corridors
            lake1 = ((x - 45) / 7.5) ** 2 + ((y - 44) / 5.5) ** 2 + ssm_tool._fbm_noise(x * 2, y * 2, 11) * 0.45
            lake2 = ((x - 84) / 8.0) ** 2 + ((y - 81) / 5.5) ** 2 + ssm_tool._fbm_noise(x * 2, y * 2, 22) * 0.45
            lake3 = ((x - 45) / 6.5) ** 2 + ((y - 80) / 5.0) ** 2 + ssm_tool._fbm_noise(x * 2, y * 2, 33) * 0.45
            in_lake = (not core_passable) and (lake1 < 0.9 or lake2 < 0.9 or lake3 < 0.9)

            if in_lake:
                elev = 12
                obs_v = 3840
            elif in_road:
                elev = 15
                obs_v = 15
            elif passable:
                elev = _dune_height(x, y, seed + 7, base=16, amp=1.1)
                obs_v = 15
            else:
                elev = _dune_height(x, y, seed + 29, base=19, amp=2.8)
                obs_v = 240

            struct.pack_into("<I", rhombs, idx * 4, (elev << 16) | tile)
            struct.pack_into("<I", flags, idx * 4, 32768)
            struct.pack_into("<H", obstacles, idx * 2, obs_v)

    pobj = bytearray()
    winter_trees = [0, 1, 2, 8, 9, 10]
    winter_craters = [0, 1, 8, 9, 16, 17]
    winter_doms = [2, 3, 6, 7, 8, 9]

    for y in range(3, size - 3, 2):
        for x in range(3, size - 3, 2):
            obs = struct.unpack_from("<H", obstacles, (y * size + x) * 2)[0]
            if obs == 240 and rng.random() < 0.48:
                tid = rng.choice(winter_trees)
                ox = x * 32 + rng.randint(6, 26)
                oy = y * 32 + rng.randint(6, 26)
                pobj.extend(struct.pack("<HHBBBBBB", ox, oy, 4, 0, 179, 0, tid, 0))

    # Haukila crossroads & East/West log cabins flanking Raate Road
    for bx, by in [
        (58, 49), (66, 49), (58, 76), (68, 76), (62, 51), (69, 75),
        (24, 51), (31, 51), (26, 75), (96, 51), (104, 51), (99, 75),
        (46, 53), (49, 74), (80, 53), (84, 73),
    ]:
        did = rng.choice(winter_doms)
        pobj.extend(struct.pack("<HHBBBBBB", bx * 32, by * 32, 6, 0, 179, 0, did, 0))

    # Shell craters along Raate Road chokepoints
    for cx in [30, 62, 95]:
        for _ in range(10):
            tx = cx + rng.randint(-6, 6)
            ty = rng.randint(road_y0 + 1, road_y1 - 1)
            vid = rng.choice(winter_craters)
            pobj.extend(struct.pack("<HHBBBBBB", tx * 32 + 16, ty * 32 + 16, 9, 179, 179, 0, vid, 0))

    return {
        "P-INFO": struct.pack("<3I", 1, size, size),
        "P-MINI": ssm_tool.synthesize_minimap(
            bytes(rhombs), bytes(obstacles), size, size, 1,
            flags=bytes(flags), objects=bytes(pobj), roads=road_corridors, road_splines=road_splines,
        ),
        "P-LNAMES": des["P-LNAMES"],
        "P-RHOMBS": bytes(rhombs),
        "P-FLAGS": bytes(flags),
        "P-FLAGS2": bytes(flags2),
        "P-OBSTACLES": bytes(obstacles),
        "P-AIRFIELDS": b"\x00" * 3456,
        "P-OBJECTS": bytes(pobj),
        "_CUSTOM_TERRAIN": True,
        "_ROADS": road_corridors,
        "_ROAD_SPLINES": road_splines,
    }
