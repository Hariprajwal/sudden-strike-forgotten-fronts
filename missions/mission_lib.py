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
sys.path.insert(0, str(ROOT / "tools"))

import ssm_tool
import sue_tool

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
        self.terrain = dict(terrain)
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

    def is_passable(self, tx: int, ty: int) -> bool:
        if tx < 3 or ty < 3 or tx >= self.w - 3 or ty >= self.h - 3:
            return False
        obs = struct.unpack_from("<H", self.terrain["P-OBSTACLES"], (ty * self.w + tx) * 2)[0]
        return obs == 15

    def find_passable(self, tx: int, ty: int, max_radius: int = 20, allow_occupied: bool = False) -> Tuple[int, int]:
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
        # Fallback: force clear a tile if radius search somehow failed
        ssm_tool.clear_obstacles_rect(self.terrain, tx - 1, ty - 1, tx + 1, ty + 1)
        return tx, ty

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
        ptx, pty = self.find_passable(tx, ty, max_radius=8, allow_occupied=True)
        # Keep flags slightly inset from border so reinforcement convoys enter cleanly
        ptx = max(3, min(self.w - 4, ptx))
        pty = max(3, min(self.h - 4, pty))
        ssm_tool.clear_obstacles_rect(self.terrain, ptx - 2, pty - 2, ptx + 2, pty + 2)
        self.flags[flag_id] = (ptx, pty, owner)
        return ptx, pty

    def paint_minefield(self, x0: int, y0: int, x1: int, y1: int, mine_type: int = 1, density: float = 0.35, seed: int = 42) -> None:
        rng = random.Random(seed)
        for y in range(max(2, y0), min(self.h - 2, y1 + 1)):
            for x in range(max(2, x0), min(self.w - 2, x1 + 1)):
                if self.is_passable(x, y) and rng.random() < density:
                    self.mines[y * self.w + x] = mine_type

    def build_ssm(self, out_path: Path) -> None:
        # Refresh P-MINI if terrain was modified
        self.terrain["P-MINI"] = ssm_tool.synthesize_minimap(
            self.terrain["P-RHOMBS"], self.terrain["P-OBSTACLES"], self.w, self.h, self.scheme
        )
        chunks = dict(self.terrain)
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


def create_desert_terrain(
    desert_ssm_path: Path,
    size: int = 128,
    seed: int = 100,
    ridge_rects: Sequence[Tuple[int, int, int, int]] = (),
    fort_boxes: Sequence[Tuple[int, int, int, int]] = (),
    road_corridors: Sequence[Tuple[int, int, int, int]] = (),
    crater_zones: Sequence[Tuple[int, int, int, int, int]] = (),
) -> Dict[str, bytes]:
    """
    Build a distinct 128x128 Desert (scheme=3) battlefield using verified Desert.ssm
    flat sand tiles (0..9), sculpted elevation ridges, obstacle walls, buildings, and craters.
    """
    rng = random.Random(seed)
    _, _, des = ssm_tool.load_raw_chunks(desert_ssm_path)
    palette = harvest_desert_object_palette(desert_ssm_path)

    n = size * size
    rhombs = bytearray(n * 4)
    flags = bytearray(n * 4)
    flags2 = bytearray(n)
    obstacles = bytearray(n * 2)

    for i in range(n):
        tile = rng.randint(0, 9)
        elev = 16
        struct.pack_into("<I", rhombs, i * 4, (elev << 16) | tile)
        struct.pack_into("<I", flags, i * 4, 32768)
        struct.pack_into("<H", obstacles, i * 2, 15)

    pobj = bytearray()

    def add_raw_obj(px: int, py: int, layer: int, tmpl: Tuple[int, int, int, int, int]) -> None:
        if 16 <= px < size * 32 - 16 and 16 <= py < size * 32 - 16:
            pobj.extend(struct.pack("<HHBBBBBB", px, py, layer, *tmpl))

    # Ground foliage/pebble variation (layer 5 trop & layer 1)
    if 5 in palette:
        for _ in range(260):
            tx, ty = rng.randint(4, size - 5), rng.randint(4, size - 5)
            add_raw_obj(tx * 32 + 16, ty * 32 + 16, 5, rng.choice(palette[5]))

    # Sculpt rocky ridges / gorges (elevated terrain + blocked cliff flanks + rocks)
    rock_tmpls = palette.get(3, [(0, 179, 0, 179, 0)])
    tree_tmpls = palette.get(4, [])
    for rx0, ry0, rx1, ry1 in ridge_rects:
        for y in range(max(0, ry0), min(size, ry1 + 1)):
            for x in range(max(0, rx0), min(size, rx1 + 1)):
                idx = y * size + x
                tile = rng.randint(0, 9)
                struct.pack_into("<I", rhombs, idx * 4, (21 << 16) | tile)
                struct.pack_into("<H", obstacles, idx * 2, 240)
                if rng.random() < 0.22:
                    add_raw_obj(x * 32 + 16, y * 32 + 16, 3, rng.choice(rock_tmpls))

    # Fortified buildings / desert bunkers / perimeter walls
    dom_tmpls = [t for t in palette.get(6, []) if t[4] == 0] or palette.get(6, [])
    zabor_tmpls = palette.get(7, [])
    for fx0, fy0, fx1, fy1 in fort_boxes:
        if dom_tmpls:
            cx, cy = (fx0 + fx1) // 2, (fy0 + fy1) // 2
            for bx, by in [(cx - 4, cy - 3), (cx + 4, cy - 3), (cx - 4, cy + 3), (cx + 4, cy + 3)]:
                add_raw_obj(bx * 32, by * 32, 6, rng.choice(dom_tmpls))
        if zabor_tmpls:
            # Perimeter fence markers with openings at N/S/E/W
            for x in range(fx0, fx1 + 1, 2):
                if abs(x - (fx0 + fx1) // 2) > 3:
                    add_raw_obj(x * 32, fy0 * 32, 7, rng.choice(zabor_tmpls))
                    add_raw_obj(x * 32, fy1 * 32, 7, rng.choice(zabor_tmpls))
            for y in range(fy0, fy1 + 1, 2):
                if abs(y - (fy0 + fy1) // 2) > 3:
                    add_raw_obj(fx0 * 32, y * 32, 7, rng.choice(zabor_tmpls))
                    add_raw_obj(fx1 * 32, y * 32, 7, rng.choice(zabor_tmpls))
        if tree_tmpls:
            for _ in range(14):
                tx = rng.randint(max(2, fx0 - 6), min(size - 3, fx1 + 6))
                ty = rng.randint(max(2, fy0 - 6), min(size - 3, fy1 + 6))
                add_raw_obj(tx * 32 + 16, ty * 32 + 16, 4, rng.choice(tree_tmpls))

    # Craters (layer 9 vor)
    vor_tmpls = palette.get(9, [])
    if vor_tmpls:
        for cx0, cy0, cx1, cy1, cnt in crater_zones:
            for _ in range(cnt):
                tx, ty = rng.randint(cx0, cx1), rng.randint(cy0, cy1)
                add_raw_obj(tx * 32 + 16, ty * 32 + 16, 9, rng.choice(vor_tmpls))

    # Ensure road corridors are 100% passable & flat
    for cx0, cy0, cx1, cy1 in road_corridors:
        for y in range(max(0, cy0), min(size, cy1 + 1)):
            for x in range(max(0, cx0), min(size, cx1 + 1)):
                idx = y * size + x
                tile = rng.randint(0, 9)
                struct.pack_into("<I", rhombs, idx * 4, (16 << 16) | tile)
                struct.pack_into("<H", obstacles, idx * 2, 15)

    return {
        "P-INFO": struct.pack("<3I", 3, size, size),
        "P-MINI": ssm_tool.synthesize_minimap(bytes(rhombs), bytes(obstacles), size, size, 3),
        "P-LNAMES": des["P-LNAMES"],
        "P-RHOMBS": bytes(rhombs),
        "P-FLAGS": bytes(flags),
        "P-FLAGS2": bytes(flags2),
        "P-OBSTACLES": bytes(obstacles),
        "P-AIRFIELDS": b"\x00" * 3456,
        "P-OBJECTS": bytes(pobj),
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

    # Start with snow-covered taiga; block heavy vehicles off-road
    for y in range(size):
        for x in range(size):
            idx = y * size + x
            tile = rng.randint(0, 7)
            elev = 16 if road_y0 <= y <= road_y1 else rng.choice((16, 17, 18))
            struct.pack_into("<I", rhombs, idx * 4, (elev << 16) | tile)
            struct.pack_into("<I", flags, idx * 4, 32768)
            # Vehicles stuck off-road unless in road corridor or north/south ski trails or central Haukila clearing
            in_road = (road_y0 <= y <= road_y1)
            in_north_trail = (20 <= y <= 34 and 10 <= x <= size - 10)
            in_south_trail = (92 <= y <= 106 and 10 <= x <= size - 10)
            in_cross = (56 <= x <= 74 and 18 <= y <= 110) or (94 <= x <= 110 and 18 <= y <= 110) or (20 <= x <= 34 and 18 <= y <= 110)
            passable = in_road or in_north_trail or in_south_trail or in_cross
            struct.pack_into("<H", obstacles, idx * 2, 15 if passable else 240)

    pobj = bytearray()
    # Valid Winter trees from desc_scheme2/land/TREE intersected with game_scheme2/tree.res
    winter_trees = [0, 1, 2, 8, 9, 10]
    winter_craters = [0, 1, 8, 9, 16, 17]
    winter_doms = [2, 3, 6, 7, 8, 9]

    for y in range(4, size - 4, 2):
        for x in range(4, size - 4, 2):
            obs = struct.unpack_from("<H", obstacles, (y * size + x) * 2)[0]
            if obs != 15 and rng.random() < 0.30:
                tid = rng.choice(winter_trees)
                pobj.extend(struct.pack("<HHBBBBBB", x * 32 + 16, y * 32 + 16, 4, 0, 179, 0, tid, 0))

    # Haukila crossroads log cabins (near x=64, y=48..52 and y=74..78)
    for bx, by in [(58, 49), (66, 49), (58, 76), (68, 76), (26, 51), (98, 51)]:
        did = rng.choice(winter_doms)
        pobj.extend(struct.pack("<HHBBBBBB", bx * 32, by * 32, 6, 0, 179, 0, did, 0))

    # Shell craters along Raate Road chokepoints
    for cx in [30, 62, 95]:
        for _ in range(8):
            tx = cx + rng.randint(-5, 5)
            ty = rng.randint(road_y0 + 1, road_y1 - 1)
            vid = rng.choice(winter_craters)
            pobj.extend(struct.pack("<HHBBBBBB", tx * 32 + 16, ty * 32 + 16, 9, 179, 179, 0, vid, 0))

    return {
        "P-INFO": struct.pack("<3I", 1, size, size),
        "P-MINI": ssm_tool.synthesize_minimap(bytes(rhombs), bytes(obstacles), size, size, 1),
        "P-LNAMES": des["P-LNAMES"],
        "P-RHOMBS": bytes(rhombs),
        "P-FLAGS": bytes(flags),
        "P-FLAGS2": bytes(flags2),
        "P-OBSTACLES": bytes(obstacles),
        "P-AIRFIELDS": b"\x00" * 3456,
        "P-OBJECTS": bytes(pobj),
    }
