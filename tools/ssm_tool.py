#!/usr/bin/env python3
"""
ssm_tool.py — Read, modify, build, and verify Sudden Strike: Resource War .ssm mission files.

Verified against all 10 stock single-player .ssm files (MS2S), .smm multiplayer maps (MM2S),
and .ssc campaign maps (P2SS) in C:\\GOG Games\\Sudden Strike Resource War.
"""

from __future__ import annotations

import gzip
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

MS2S_MAGIC = b"MS2S"
MS2S_VERSION = 0x0225  # 549

CHUNK_ORDER = [
    "P-INFO",
    "P-MINI",
    "P-LNAMES",
    "P-RHOMBS",
    "P-FLAGS",
    "P-FLAGS2",
    "P-OBSTACLES",
    "P-AIRFIELDS",
    "P-OBJECTS",
    "I-DESC",
    "I-UNAMES",
    "I-UNITS",
    "I-SUPPORT",
    "I-PLAYERS",
    "I-GROUPS",
    "I-ZONES",
    "I-MINES",
    "I-PHRASE2",
    "I-FLAGS",
    "I-OBJECTS",
    "I-WOOFERS",
    "I-SCRIPTS",
    "I-MISXINF",
    "I-JPG1024",
    "I-BRF1DAT",
    "I-BRF1OFF",
    "I-BRF2DAT",
    "I-BRF2OFF",
    "I-BRF3DAT",
    "I-BRF3OFF",
    "I-BRF4DAT",
    "I-BRF4OFF",
    "I-BRF-SND",
    "I-BRF1SND",
    "I-BRF2SND",
    "I-BRF3SND",
    "I-BRF4SND",
]

# Unused internal train/ship rotation slots inside the 345-slot I-UNAMES table
# that can safely host custom mod units without shifting any playable unit index.
REPLACEABLE_UNAME_SLOTS = [
    160,  # tankwagon.cw3
    163,  # tm3_12.cw9
    164,  # tm3_12.cw6
    165,  # tm3_12.cw3
    166,  # tm1.cw3
    168,  # steyerzug1.cw3
    170,  # steyerzug.cw3
    172,  # ship_v186.cw9
    173,  # ship_v186.cw6
    174,  # ship_v186.cw3
    176,  # ship_l.cw9
    177,  # ship_l.cw6
    178,  # ship_l.cw3
    180,  # ship_j.cw9
    181,  # ship_j.cw6
    182,  # ship_j.cw3
    184,  # ship_e.cw9
    185,  # ship_e.cw6
    186,  # ship_e.cw3
    188,  # ramp.cw9
    189,  # ramp.cw6
    190,  # ramp.cw3
    192,  # mbv2.cw3
    194,  # m1.t-34.cw3
    196,  # m1.87.cw3
    198,  # locomotive2.cw9
    199,  # locomotive2.cw6
    200,  # locomotive2.cw3
    202,  # locomotive.cw9
    203,  # locomotive.cw6
    204,  # locomotive.cw3
]

# AI behavior constants verified against Desert.ssm / OneProblem.ssm / BigLanding.ssm
AI_NONE = 0x00
AI_RECON = 0x01
AI_SOLD_GUARD = 0x02
AI_SOLD_FOLLOW = 0x04
AI_SOLD_ART = 0x09
AI_TANK_GUARD = 0x0B
AI_TANK_FOLLOW = 0x12
AI_TANK_PURSUE = 0x15  # common tank guard/follow variant in Desert/OneProblem

# Script comparison modes
CMP_EQ = 0
CMP_GT = 1
CMP_LT = 2

# Script unit-attr IDs for safuig (OP 89)
ATTR_HP = 0
ATTR_AMMO = 1
ATTR_FUEL = 2

# Script plane types for sppl (OP 8), app (OP 24), afp (OP 25)
PLANE_BOMBER = 0
PLANE_SPY = 1
PLANE_TRANSPORT = 2
PLANE_SUPPLY = 3
PLANE_FIGHTER = 4

# Script CAOF opcodes (verified across all 10 stock single missions)
OP_AND = 1
OP_OR = 2
OP_UG = 3
OP_UP = 4
OP_UGL = 5
OP_UPL = 6
OP_ETC = 7
OP_SPPL = 8
OP_NOOP_11 = 11
OP_STRT = 12
OP_STPT = 13
OP_MSTL = 14
OP_SP = 15
OP_SCD = 16
OP_TM = 18
OP_SGB = 19
OP_SGL1 = 20
OP_SGL2 = 21
OP_APP = 24
OP_AFP = 25
OP_TE = 27
OP_TMS = 29
OP_SRFS = 40
OP_LCCV = 47
OP_VIC = 50
OP_MIST = 51
OP_DGP = 58
OP_SPER = 76
OP_SMD = 87
OP_SAFUIG = 89
OP_NOT = 96
OP_AUTOS = 102


# ---------------------------------------------------------------------------
# Low-level chunk container (MS2S / MM2S / P2SS)
# ---------------------------------------------------------------------------

def load_raw_chunks(path: Path) -> Tuple[bytes, int, Dict[str, bytes]]:
    dec = gzip.decompress(path.read_bytes())
    magic = dec[:4]
    ver = struct.unpack_from("<I", dec, 4)[0]
    pos = 8
    chunks: Dict[str, bytes] = {}
    while pos + 16 <= len(dec):
        name = dec[pos : pos + 12].decode("ascii", errors="replace").strip()
        length = struct.unpack_from("<I", dec, pos + 12)[0]
        chunks[name] = dec[pos + 16 : pos + 16 + length]
        pos += 16 + length
    if pos != len(dec):
        raise ValueError(f"{path}: trailing bytes {len(dec) - pos}")
    return magic, ver, chunks


def save_ssm_chunks(chunks: Dict[str, bytes], out_path: Path, magic: bytes = MS2S_MAGIC, ver: int = MS2S_VERSION) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    buf = bytearray(struct.pack("<4sI", magic, ver))
    written = set()
    for name in CHUNK_ORDER:
        payload = chunks.get(name, b"")
        tag = name.ljust(12).encode("ascii")
        buf.extend(tag)
        buf.extend(struct.pack("<I", len(payload)))
        buf.extend(payload)
        written.add(name)
    for name, payload in chunks.items():
        if name not in written and not name.startswith("P-MINI") and name not in ("I-GUID", "I-LIMITS", "I-MINIFLG"):
            tag = name.ljust(12).encode("ascii")
            buf.extend(tag)
            buf.extend(struct.pack("<I", len(payload)))
            buf.extend(payload)
    # Write deterministic gzip
    compressed = gzip.compress(bytes(buf), compresslevel=6, mtime=0)
    out_path.write_bytes(compressed)


# ---------------------------------------------------------------------------
# I-UNAMES (345 x 16 = 5520 bytes)
# ---------------------------------------------------------------------------

def parse_unames(raw: bytes) -> List[str]:
    if len(raw) % 16 != 0:
        raise ValueError(f"I-UNAMES length {len(raw)} not divisible by 16")
    out = []
    for i in range(len(raw) // 16):
        slot = raw[i * 16 : (i + 1) * 16]
        out.append(slot.split(b"\x00", 1)[0].decode("cp1252", errors="replace"))
    return out


def serialize_unames(names: Sequence[str]) -> bytes:
    buf = bytearray()
    for nm in names:
        enc = nm.encode("cp1252", errors="replace")[:15]
        buf.extend(enc + b"\x00" * (16 - len(enc)))
    return bytes(buf)


def build_modded_unames(base_unames: Sequence[str], custom_ids: Sequence[str]) -> Tuple[List[str], Dict[str, int]]:
    """
    Replace unused internal .cw3/.cw6/.cw9 slots with custom_ids while keeping
    exactly 345 slots (5520 bytes) and preserving every playable base unit index.
    """
    names = list(base_unames)
    if len(custom_ids) > len(REPLACEABLE_UNAME_SLOTS):
        raise ValueError(f"Too many custom units ({len(custom_ids)} > {len(REPLACEABLE_UNAME_SLOTS)})")
    for slot_idx, cid in zip(REPLACEABLE_UNAME_SLOTS, custom_ids):
        if len(cid) > 15:
            raise ValueError(f"Unit ID {cid!r} exceeds 15 chars limit in I-UNAMES")
        names[slot_idx] = cid
    index_map = {nm: idx for idx, nm in enumerate(names) if nm}
    return names, index_map


# ---------------------------------------------------------------------------
# I-UNITS & I-SUPPORT
# ---------------------------------------------------------------------------

@dataclass
class SubUnit:
    uid: str
    grp: int = 0
    hp: int = 100
    ammo: int = 100
    expa: int = 0
    lives: int = 0
    morale: int = 50
    fuel: int = 100
    flags_lo: int = 0
    flags_hi: int = 0


@dataclass
class MapUnit:
    uid: str
    x: int
    y: int
    player: int = 0  # 0=Player, 1=Enemy, 2=Ally, 3=Neutral
    direction: int = 0  # 0..31
    grp: int = 0
    hp: int = 100
    ammo: int = 100
    expa: int = 0
    lives: int = 0
    morale: int = 50
    fuel: int = 100
    unk: int = 0
    passengers: List[SubUnit] = field(default_factory=list)
    crew: List[SubUnit] = field(default_factory=list)


@dataclass
class SupportUnit:
    uid: str
    grp: int = 0
    hp: int = 100
    ammo: int = 100
    expa: int = 0
    lives: int = 0
    morale: int = 50
    fuel: int = 100
    unk: int = 0
    passengers: List[SubUnit] = field(default_factory=list)
    crew: List[SubUnit] = field(default_factory=list)


def parse_units(raw: bytes, uname_list: Sequence[str]) -> List[MapUnit]:
    count = struct.unpack_from("<I", raw, 0)[0]
    pos = 4
    out: List[MapUnit] = []
    for _ in range(count):
        grp, hp, ammo, expa, lives, mor, fuel, uidx, unk, pcnt, ccnt, x, y, dp = struct.unpack_from(
            "<BBBBBBBHHBBHHH", raw, pos
        )
        pos += 19
        subs: List[SubUnit] = []
        for _ in range(pcnt + ccnt):
            sgrp, shp, sammo, sexpa, slives, smor, sfuel, suidx, flo, fhi = struct.unpack_from(
                "<BBBBBBBHBB", raw, pos
            )
            pos += 11
            subs.append(SubUnit(uname_list[suidx], sgrp, shp, sammo, sexpa, slives, smor, sfuel, flo, fhi))
        out.append(
            MapUnit(
                uid=uname_list[uidx],
                x=x,
                y=y,
                player=(dp >> 8) & 0xFF,
                direction=dp & 0xFF,
                grp=grp,
                hp=hp,
                ammo=ammo,
                expa=expa,
                lives=lives,
                morale=mor,
                fuel=fuel,
                unk=unk,
                crew=subs[:ccnt],
                passengers=subs[ccnt:],
            )
        )
    if pos != len(raw):
        raise ValueError(f"I-UNITS pos {pos} != {len(raw)}")
    return out


def serialize_units(units: Sequence[MapUnit], uid_map: Dict[str, int]) -> bytes:
    buf = bytearray(struct.pack("<I", len(units)))
    for u in units:
        uidx = uid_map[u.uid]
        dp = ((u.player & 0xFF) << 8) | (u.direction & 0xFF)
        buf.extend(
            struct.pack(
                "<BBBBBBBHHBBHHH",
                u.grp, u.hp, u.ammo, u.expa, u.lives, u.morale, u.fuel,
                uidx, u.unk, len(u.passengers), len(u.crew), u.x, u.y, dp,
            )
        )
        for s in list(u.crew) + list(u.passengers):
            suidx = uid_map[s.uid]
            buf.extend(
                struct.pack(
                    "<BBBBBBBHBB",
                    s.grp, s.hp, s.ammo, s.expa, s.lives, s.morale, s.fuel,
                    suidx, s.flags_lo, s.flags_hi,
                )
            )
    return bytes(buf)


def parse_support(raw: bytes, uname_list: Sequence[str]) -> List[List[SupportUnit]]:
    pos = 0
    blocks: List[List[SupportUnit]] = []
    while pos < len(raw):
        ucnt = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        blk: List[SupportUnit] = []
        for _ in range(ucnt):
            grp, hp, ammo, expa, lives, mor, fuel, uidx, unk, pcnt, ccnt = struct.unpack_from(
                "<BBBBBBBHHBB", raw, pos
            )
            pos += 13
            subs: List[SubUnit] = []
            for _ in range(pcnt + ccnt):
                sgrp, shp, sammo, sexpa, slives, smor, sfuel, suidx, flo, fhi = struct.unpack_from(
                    "<BBBBBBBHBB", raw, pos
                )
                pos += 11
                subs.append(SubUnit(uname_list[suidx], sgrp, shp, sammo, sexpa, slives, smor, sfuel, flo, fhi))
            blk.append(
                SupportUnit(
                    uid=uname_list[uidx],
                    grp=grp, hp=hp, ammo=ammo, expa=expa, lives=lives, morale=mor, fuel=fuel,
                    unk=unk, crew=subs[:ccnt], passengers=subs[ccnt:],
                )
            )
        blocks.append(blk)
    if pos != len(raw):
        raise ValueError(f"I-SUPPORT pos {pos} != {len(raw)}")
    return blocks


def serialize_support(blocks: Sequence[Sequence[SupportUnit]], uid_map: Dict[str, int]) -> bytes:
    padded = list(blocks) + [[] for _ in range(max(0, 64 - len(blocks)))]
    buf = bytearray()
    for blk in padded[:64]:
        buf.extend(struct.pack("<I", len(blk)))
        for u in blk:
            uidx = uid_map[u.uid]
            buf.extend(
                struct.pack(
                    "<BBBBBBBHHBB",
                    u.grp, u.hp, u.ammo, u.expa, u.lives, u.morale, u.fuel,
                    uidx, u.unk, len(u.passengers), len(u.crew),
                )
            )
            for s in list(u.crew) + list(u.passengers):
                suidx = uid_map[s.uid]
                buf.extend(
                    struct.pack(
                        "<BBBBBBBHBB",
                        s.grp, s.hp, s.ammo, s.expa, s.lives, s.morale, s.fuel,
                        suidx, s.flags_lo, s.flags_hi,
                    )
                )
    return bytes(buf)


# ---------------------------------------------------------------------------
# I-PLAYERS (4 x 397 + 4 = 1592 bytes)
# ---------------------------------------------------------------------------

@dataclass
class PlaneSlot:
    uid: str = ""
    number: int = 0
    bombs: int = 0
    reload_sec: int = 300


@dataclass
class DescentSlot:
    group: int = 0
    expa: int = 50
    units: List[Tuple[str, int]] = field(default_factory=list)


@dataclass
class PlayerConfig:
    name: str
    team: int
    color_rgb565: int
    nation: int = 0
    air_flag: int = 0
    bomber: PlaneSlot = field(default_factory=lambda: PlaneSlot("b-17c", 0, 2, 300))
    spy: PlaneSlot = field(default_factory=lambda: PlaneSlot("audax", 0, 2, 180))
    transport: PlaneSlot = field(default_factory=lambda: PlaneSlot("c47", 0, 0, 180))
    boxer: PlaneSlot = field(default_factory=lambda: PlaneSlot("b_c47", 0, 0, 180))
    interceptor: PlaneSlot = field(default_factory=lambda: PlaneSlot("spitfire.mk-xvl", 0, 0, 180))
    descent_units: List[Tuple[str, int]] = field(default_factory=list)  # up to 4 (uid, count)
    cargo_units: List[Tuple[str, int]] = field(default_factory=list)    # up to 4 (uid, count)
    raw_tail: bytes = b""

    def to_bytes(self) -> bytes:
        # Start with a clean 397-byte buffer; copy tail if available for exactness
        buf = bytearray(397)
        if len(self.raw_tail) == 397:
            buf[:] = self.raw_tail
        nm_b = self.name.encode("cp1252", errors="replace")[:31]
        buf[0:32] = nm_b + b"\x00" * (32 - len(nm_b))
        struct.pack_into("<BHBB", buf, 32, self.team, self.color_rgb565, self.nation, self.air_flag)
        # 5 plane slots at offsets 37, 81, 125, 169, 213 (each 44 bytes: 32-byte name + 3x uint32)
        for idx, ps in enumerate((self.bomber, self.spy, self.transport, self.boxer, self.interceptor)):
            base = 37 + idx * 44
            pb = ps.uid.encode("cp1252", errors="replace")[:31]
            buf[base : base + 32] = pb + b"\x00" * (32 - len(pb))
            struct.pack_into("<III", buf, base + 32, ps.number, ps.bombs, ps.reload_sec)

        def write_slot_group(base_off: int, items: List[Tuple[str, int]]) -> None:
            buf[base_off : base_off + 70] = b"\x00" * 70
            for slot_i, (uid, cnt) in enumerate(items[:4]):
                ub = uid.encode("cp1252", errors="replace")[:15]
                str_off = base_off + 2 + slot_i * 16
                buf[str_off : str_off + 16] = ub + b"\x00" * (16 - len(ub))
                buf[base_off + 66 + slot_i] = cnt & 0xFF

        if self.descent_units:
            write_slot_group(257, self.descent_units)
        if self.cargo_units:
            write_slot_group(327, self.cargo_units)
        return bytes(buf)


def build_players_chunk(players: Sequence[PlayerConfig], template_raw: Optional[bytes] = None) -> bytes:
    out = bytearray(struct.pack("<I", len(players)))
    for i, p in enumerate(players):
        if not p.raw_tail and template_raw and len(template_raw) >= 4 + (i + 1) * 397:
            p.raw_tail = template_raw[4 + i * 397 : 4 + (i + 1) * 397]
        out.extend(p.to_bytes())
    return bytes(out)


# ---------------------------------------------------------------------------
# I-GROUPS (100 x 29 = 2900 bytes)
# ---------------------------------------------------------------------------

DEFAULT_GROUP_REC = bytes.fromhex("0000000000000000106400000000ffffff7f0000ffffff7f6464003264")


def build_groups_chunk(group_defs: Dict[int, dict]) -> bytes:
    """
    Build 2900-byte I-GROUPS chunk.
    Each entry in group_defs maps group_id (0..99) -> dict with optional keys:
      ai (int), aiflags (int, 3-byte mask), zone1 (int), zone2 (int),
      group1 (int), group2 (int), hp, ammo, expa, morale, fuel.
    """
    buf = bytearray()
    for g in range(100):
        rec = bytearray(DEFAULT_GROUP_REC)
        if g in group_defs:
            cfg = group_defs[g]
            ai = cfg.get("ai", AI_NONE)
            aiflags = cfg.get("aiflags", 0)
            rec[0] = ai & 0xFF
            rec[1] = aiflags & 0xFF
            rec[2] = (aiflags >> 8) & 0xFF
            rec[3] = (aiflags >> 16) & 0xFF
            rec[4] = cfg.get("zone1", 0) & 0xFF
            rec[5] = cfg.get("zone2", 0) & 0xFF
            rec[6] = cfg.get("group1", g) & 0xFF
            rec[7] = cfg.get("group2", g) & 0xFF
            rec[24] = cfg.get("hp", 100) & 0xFF
            rec[25] = cfg.get("ammo", 100) & 0xFF
            rec[26] = cfg.get("expa", 0) & 0xFF
            rec[27] = cfg.get("morale", 50) & 0xFF
            rec[28] = cfg.get("fuel", 100) & 0xFF
        buf.extend(rec)
    return bytes(buf)


# ---------------------------------------------------------------------------
# I-PHRASE2, I-FLAGS, I-OBJECTS, I-ZONES, I-MINES
# ---------------------------------------------------------------------------

def build_phrases_chunk(phrases: Dict[int, str], count: int = 100) -> bytes:
    buf = bytearray(struct.pack("<I", count))
    for i in range(count):
        txt = phrases.get(i, "")
        enc = (txt.replace("\n", "\r\n").replace("\r\r\n", "\r\n")).encode("cp1252", errors="replace") + b"\x00"
        buf.extend(struct.pack("<II", 0, len(enc)))
        buf.extend(enc)
    return bytes(buf)


def build_flags_chunk(flags: Dict[int, Tuple[int, int, int]]) -> bytes:
    """Build 520-byte I-FLAGS chunk (26 flags x 5 int32: x, y, -189, -45, owner)."""
    buf = bytearray()
    for i in range(26):
        if i in flags:
            x, y, owner = flags[i]
            buf.extend(struct.pack("<5i", x, y, -189, -45, owner))
        else:
            buf.extend(struct.pack("<5i", -189, -45, -189, -45, 0))
    return bytes(buf)


def build_objects_chunk(objs: Dict[int, Tuple[int, int]]) -> bytes:
    """Build 400-byte I-OBJECTS chunk (100 slots x 2 uint16: x, y)."""
    buf = bytearray()
    for i in range(100):
        x, y = objs.get(i, (0, 0))
        buf.extend(struct.pack("<HH", x, y))
    return bytes(buf)


class ZoneGrid:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.data = bytearray(width * height)

    def paint_rect(self, zone_id: int, x0: int, y0: int, x1: int, y1: int) -> None:
        x0c, x1c = max(0, min(x0, x1)), min(self.width - 1, max(x0, x1))
        y0c, y1c = max(0, min(y0, y1)), min(self.height - 1, max(y0, y1))
        for y in range(y0c, y1c + 1):
            row_off = y * self.width
            for x in range(x0c, x1c + 1):
                self.data[row_off + x] = zone_id

    def paint_circle(self, zone_id: int, cx: int, cy: int, radius: int) -> None:
        r2 = radius * radius
        for y in range(max(0, cy - radius), min(self.height, cy + radius + 1)):
            dy = y - cy
            row_off = y * self.width
            for x in range(max(0, cx - radius), min(self.width, cx + radius + 1)):
                dx = x - cx
                if dx * dx + dy * dy <= r2:
                    self.data[row_off + x] = zone_id

    def to_bytes(self) -> bytes:
        return bytes(self.data)


# ---------------------------------------------------------------------------
# I-SCRIPTS (CAOF RPN Bytecode Compiler)
# ---------------------------------------------------------------------------

def lit(val: int) -> int:
    """Encode an integer literal for CAOF bytecode (31-bit signed with 0x80000000 flag)."""
    if val < 0:
        return (val & 0x7FFFFFFF) | 0x80000000
    return (val & 0x7FFFFFFF) | 0x80000000


def cell(idx: int) -> int:
    """Encode script memory cell index (cell 0 == -256 == 0x7FFFFF00 | 0x80000000)."""
    return lit(-256 + idx)


class ScriptBuilder:
    """Builds verified CAOF bytecode blocks for I-SCRIPTS."""

    def __init__(self) -> None:
        self.blocks: List[bytes] = []

    def add(self, cond_toks: Sequence[int], act_toks: Sequence[int], once: bool = True) -> None:
        toks: List[int] = list(cond_toks)
        if once:
            toks.append(OP_ETC)
        toks.append(OP_NOOP_11)
        toks.extend(act_toks)
        toks.append(0x7FFFFFFF)
        raw = b"CAOF" + b"".join(struct.pack("<I", t) for t in toks)
        self.blocks.append(raw)

    # Condition builders
    @staticmethod
    def c_mist() -> List[int]:
        return [OP_MIST]

    @staticmethod
    def c_timer(timer_id: int) -> List[int]:
        return [lit(timer_id), OP_TE]

    @staticmethod
    def c_time_gt(seconds: int) -> List[int]:
        return [lit(CMP_GT), lit(seconds), OP_TMS]

    @staticmethod
    def c_time_lt(seconds: int) -> List[int]:
        return [lit(CMP_LT), lit(seconds), OP_TMS]

    @staticmethod
    def c_units_in_group_lt(grp: int, count: int) -> List[int]:
        return [lit(1), lit(grp), lit(CMP_LT), lit(count), OP_UG]

    @staticmethod
    def c_units_in_group_gt(grp: int, count: int) -> List[int]:
        return [lit(1), lit(grp), lit(CMP_GT), lit(count), OP_UG]

    @staticmethod
    def c_units_of_player_lt(player: int, count: int, utype: int = 3) -> List[int]:
        """Stock CAOF UP opcode order verified from Desert.ssm / DesertEndeavour.ssm: (utype, player, cmp, count)."""
        return [lit(utype), lit(player), lit(CMP_LT), lit(count), OP_UP]

    @staticmethod
    def c_units_of_player_gt(player: int, count: int, utype: int = 3) -> List[int]:
        return [lit(utype), lit(player), lit(CMP_GT), lit(count), OP_UP]

    @staticmethod
    def c_units_in_loc_player_gt(player: int, loc: int, count: int = 0) -> List[int]:
        return [lit(CMP_GT), lit(count), lit(player), lit(loc), OP_UPL]

    @staticmethod
    def c_units_in_loc_group_gt(grp: int, loc: int, count: int = 0) -> List[int]:
        return [lit(CMP_GT), lit(count), lit(grp), lit(loc), OP_UGL]

    @staticmethod
    def c_cell_eq(cell_idx: int, val: int) -> List[int]:
        return [cell(cell_idx), lit(CMP_EQ), lit(val), OP_VIC]

    @staticmethod
    def c_and(a: Sequence[int], b: Sequence[int]) -> List[int]:
        return list(a) + list(b) + [OP_AND]

    @staticmethod
    def c_or(a: Sequence[int], b: Sequence[int]) -> List[int]:
        return list(a) + list(b) + [OP_OR]

    @staticmethod
    def c_not(a: Sequence[int]) -> List[int]:
        return list(a) + [OP_NOT]

    # Action builders
    @staticmethod
    def a_start_timer(timer_id: int, seconds: int) -> List[int]:
        return [lit(timer_id), lit(seconds), OP_STRT]

    @staticmethod
    def a_set_timer_period(timer_id: int, seconds: int) -> List[int]:
        return [lit(timer_id), lit(seconds), OP_SPER]

    @staticmethod
    def a_stop_timer(timer_id: int) -> List[int]:
        return [lit(timer_id), OP_STPT]

    @staticmethod
    def a_countdown(seconds: int) -> List[int]:
        return [lit(seconds), OP_SCD]

    @staticmethod
    def a_camera(loc_id: int) -> List[int]:
        return [lit(loc_id), OP_MSTL]

    @staticmethod
    def a_phrase(phrase_id: int) -> List[int]:
        return [lit(phrase_id), OP_SP]

    @staticmethod
    def a_dialog(phrase_id: int) -> List[int]:
        return [lit(phrase_id), OP_SMD]

    @staticmethod
    def a_victory() -> List[int]:
        return [lit(1), OP_TM]

    @staticmethod
    def a_defeat() -> List[int]:
        return [lit(2), OP_TM]

    @staticmethod
    def a_set_cell(cell_idx: int, val: int) -> List[int]:
        return [cell(cell_idx), lit(val), OP_LCCV]

    @staticmethod
    def a_send_reinf(player: int, reinf_block: int, flag_id: int, zone_id: int, delay_sec: int = 0) -> List[int]:
        return [lit(player), lit(reinf_block), lit(flag_id), lit(zone_id), lit(delay_sec), OP_SRFS]

    @staticmethod
    def a_set_ai(grp: int, ai_type: int, loc1: Optional[int] = None, loc2: Optional[int] = None) -> List[int]:
        out = [lit(grp), lit(ai_type), OP_SGB]
        if loc1 is not None:
            out.extend([lit(grp), lit(loc1), OP_SGL1])
        if loc2 is not None:
            out.extend([lit(grp), lit(loc2), OP_SGL2])
        return out

    @staticmethod
    def a_send_planes(player: int, plane_type: int, count: int, loc_id: int, airfield: int = 0) -> List[int]:
        return [lit(player), lit(plane_type), lit(count), lit(loc_id), lit(airfield), OP_SPPL]

    @staticmethod
    def a_add_planes(player: int, plane_type: int, count: int) -> List[int]:
        return [lit(player), lit(plane_type), lit(count), OP_APP]

    @staticmethod
    def a_add_flights(player: int, plane_type: int, count: int) -> List[int]:
        return [lit(player), lit(plane_type), lit(count), OP_AFP]

    @staticmethod
    def a_deliver_group(grp: int, player: int = 0) -> List[int]:
        return [lit(grp), lit(player), OP_DGP]

    @staticmethod
    def a_set_group_attr(grp: int, pct: int, attr_id: int) -> List[int]:
        return [lit(grp), lit(pct), lit(attr_id), OP_SAFUIG]

    @staticmethod
    def a_autosave() -> List[int]:
        return [OP_AUTOS]

    def to_bytes(self) -> bytes:
        buf = bytearray(struct.pack("<I", len(self.blocks)))
        for b in self.blocks:
            buf.extend(struct.pack("<I", len(b)))
            buf.extend(b)
        return bytes(buf)


# ---------------------------------------------------------------------------
# Terrain Extraction / Cropping / Procedural Helpers
# ---------------------------------------------------------------------------

def extract_terrain_chunks(src_map_path: Path, crop_x: int = 0, crop_y: int = 0, target_size: Optional[int] = None) -> Dict[str, bytes]:
    """
    Extract P-* terrain chunks from any .ssm, .smm, or P2SS .ssc map.
    Supports optional square cropping (e.g. 256x256 from a 384x384 or 512x512 campaign map)
    and synthesizing P-MINI + I-JPG1024 consistently.
    """
    magic, _ver, src = load_raw_chunks(src_map_path)
    scheme, w, h = struct.unpack("<3I", src["P-INFO"])
    tw = target_size or w
    th = target_size or h

    if tw == w and th == h and crop_x == 0 and crop_y == 0:
        out = {
            "P-INFO": src["P-INFO"],
            "P-MINI": src["P-MINI"] if "P-MINI" in src else (src.get("P-MINI1", b"\x00" * 32768)[:32768]),
            "P-LNAMES": src["P-LNAMES"],
            "P-RHOMBS": src["P-RHOMBS"],
            "P-FLAGS": src["P-FLAGS"],
            "P-FLAGS2": src["P-FLAGS2"],
            "P-OBSTACLES": src["P-OBSTACLES"],
            "P-AIRFIELDS": src["P-AIRFIELDS"],
            "P-OBJECTS": src["P-OBJECTS"],
        }
        if "I-JPG1024" in src:
            out["I-JPG1024"] = src["I-JPG1024"]
        return out

    if crop_x + tw > w or crop_y + th > h:
        raise ValueError(f"Crop ({crop_x},{crop_y})+{tw} exceeds {w}x{h}")

    def crop_grid(raw: bytes, elem_size: int) -> bytes:
        buf = bytearray()
        for y in range(crop_y, crop_y + th):
            start = (y * w + crop_x) * elem_size
            buf.extend(raw[start : start + tw * elem_size])
        return bytes(buf)

    # Filter P-OBJECTS inside cropped pixel bounds and shift coordinates
    px_x0, px_y0 = crop_x * 32, crop_y * 32
    px_x1, px_y1 = (crop_x + tw) * 32, (crop_y + th) * 32
    pobj_src = src["P-OBJECTS"]
    pobj_dst = bytearray()
    for off in range(0, len(pobj_src), 10):
        ox, oy, layer, oid, b7, b8, b9 = struct.unpack_from("<HHBHBBB", pobj_src, off)
        if px_x0 <= ox < px_x1 and px_y0 <= oy < px_y1:
            pobj_dst.extend(struct.pack("<HHBHBBB", ox - px_x0, oy - px_y0, layer, oid, b7, b8, b9))

    rhombs = crop_grid(src["P-RHOMBS"], 4)
    flags = crop_grid(src["P-FLAGS"], 4)
    flags2 = crop_grid(src["P-FLAGS2"], 1)
    obstacles = crop_grid(src["P-OBSTACLES"], 2)

    return {
        "P-INFO": struct.pack("<3I", scheme, tw, th),
        "P-MINI": synthesize_minimap(
            rhombs, obstacles, tw, th, scheme, flags=flags, objects=bytes(pobj_dst)
        ),
        "P-LNAMES": src["P-LNAMES"],
        "P-RHOMBS": rhombs,
        "P-FLAGS": flags,
        "P-FLAGS2": flags2,
        "P-OBSTACLES": obstacles,
        "P-AIRFIELDS": b"\x00" * 3456,
        "P-OBJECTS": bytes(pobj_dst),
    }


def _pack_rgb565(r: float, g: float, b: float) -> int:
    ri = max(0, min(31, int(round(max(0.0, min(255.0, r)) * 31.0 / 255.0))))
    gi = max(0, min(63, int(round(max(0.0, min(255.0, g)) * 63.0 / 255.0))))
    bi = max(0, min(31, int(round(max(0.0, min(255.0, b)) * 31.0 / 255.0))))
    return (ri << 11) | (gi << 5) | bi


def _hash_noise(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _smooth_noise(x: float, y: float, scale: float, seed: int) -> float:
    sx, sy = (x + 2048.0) / scale, (y + 2048.0) / scale
    ix, iy = int(sx), int(sy)
    fx, fy = sx - ix, sy - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    n00 = _hash_noise(ix, iy, seed)
    n10 = _hash_noise(ix + 1, iy, seed)
    n01 = _hash_noise(ix, iy + 1, seed)
    n11 = _hash_noise(ix + 1, iy + 1, seed)
    nx0 = n00 + (n10 - n00) * ux
    nx1 = n01 + (n11 - n01) * ux
    return nx0 + (nx1 - nx0) * uy


def _fbm_noise(x: int, y: int, seed: int) -> float:
    return (
        0.55 * _smooth_noise(x, y, 16.0, seed)
        + 0.30 * _smooth_noise(x, y, 6.0, seed + 17)
        + 0.15 * _smooth_noise(x, y, 2.2, seed + 53)
    ) - 0.5


def synthesize_minimap(
    rhombs: bytes,
    obstacles: bytes,
    w: int,
    h: int,
    scheme: int,
    flags: Optional[bytes] = None,
    objects: Optional[bytes] = None,
    roads: Optional[Sequence[Tuple[int, int, int, int]]] = None,
    road_splines: Optional[Sequence[Sequence[Tuple[int, int]]]] = None,
) -> bytes:
    """
    Render a high-detail 128x128 RGB565 tactical minimap (32768 bytes) combining:
      - Scheme-authentic base ground tones with coherent multi-octave micro-terrain & dune/snowdrift shading
      - Directional NW hillshading from P-RHOMBS elevation contours
      - Coherent pine-forest / jungle canopy masses & granite cliff scarps from P-OBSTACLES & P-FLAGS
      - Natural meandering roads/trails and P-OBJECTS trees, rocks, buildings, walls, and shell craters
    """
    rh_vals = struct.unpack_from(f"<{w * h}I", rhombs, 0)
    ob_vals = struct.unpack_from(f"<{w * h}H", obstacles, 0)
    fl_vals = struct.unpack_from(f"<{w * h}I", flags, 0) if flags and len(flags) >= w * h * 4 else None

    # Compute smooth per-pixel distance field to meandering road centerlines (in minimap pixel coords)
    road_dist_px: Optional[List[float]] = None
    segments: List[Tuple[float, float, float, float]] = []
    scale_x, scale_y = 128.0 / w, 128.0 / h
    if road_splines:
        for poly in road_splines:
            for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
                segments.append((x0 * scale_x, y0 * scale_y, x1 * scale_x, y1 * scale_y))
    elif roads:
        for rx0, ry0, rx1, ry1 in roads:
            rw, rh_b = abs(rx1 - rx0), abs(ry1 - ry0)
            if min(rw, rh_b) <= 22:
                if rw >= rh_b:
                    ym = (ry0 + ry1) * 0.5
                    segments.append((rx0 * scale_x, ym * scale_y, rx1 * scale_x, ym * scale_y))
                else:
                    xm = (rx0 + rx1) * 0.5
                    segments.append((xm * scale_x, ry0 * scale_y, xm * scale_x, ry1 * scale_y))

    if segments:
        road_dist_px = [99.0] * (128 * 128)
        for my in range(128):
            for mx in range(128):
                # Subtly organic road meander so tracks never look ruler-straight
                wx = mx + _fbm_noise(mx * 2, my * 2, 701 + scheme) * 1.4
                wy = my + _fbm_noise(mx * 2, my * 2, 733 + scheme) * 1.4
                best_d2 = 9999.0
                for x0, y0, x1, y1 in segments:
                    dx, dy = x1 - x0, y1 - y0
                    l2 = dx * dx + dy * dy
                    if l2 < 1e-6:
                        d2 = (wx - x0) ** 2 + (wy - y0) ** 2
                    else:
                        t = max(0.0, min(1.0, ((wx - x0) * dx + (wy - y0) * dy) / l2))
                        px, py = x0 + t * dx, y0 + t * dy
                        d2 = (wx - px) ** 2 + (wy - py) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                road_dist_px[my * 128 + mx] = best_d2 ** 0.5

    sx, sy = w / 128.0, h / 128.0
    buf: List[List[float]] = [[0.0, 0.0, 0.0] for _ in range(128 * 128)]

    def elev_at(gx: int, gy: int) -> int:
        gx = max(0, min(w - 1, gx))
        gy = max(0, min(h - 1, gy))
        return (rh_vals[gy * w + gx] >> 16) & 0xFFFF

    def obs_at(gx: int, gy: int) -> int:
        gx = max(0, min(w - 1, gx))
        gy = max(0, min(h - 1, gy))
        return ob_vals[gy * w + gx]

    for my in range(128):
        gy = min(h - 1, int((my + 0.5) * sy))
        for mx in range(128):
            gx = min(w - 1, int((mx + 0.5) * sx))
            idx = gy * w + gx
            obs = ob_vals[idx]
            rh = rh_vals[idx]
            tid = rh & 0xFFFF
            hi = (rh >> 16) & 0xFFFF
            fl = fl_vals[idx] & 0xFFFF if fl_vals is not None else 0x8000

            n_broad = _fbm_noise(mx * 0.45, my * 0.45, 41 + scheme * 19)
            n_coarse = _fbm_noise(mx, my, 101 + scheme * 31)
            n_canopy = _fbm_noise(mx * 2.2, my * 2.2, 509 + scheme * 17)
            n_fine = (_hash_noise(mx, my, 911 + scheme) - 0.5) * 1.0
            # Diagonal dune/drift wind ripples
            ripple = _smooth_noise(mx * 0.9 + my * 0.45, my * 0.9 - mx * 0.45, 5.5, 809 + scheme) - 0.5
            tile_var = ((tid % 7) - 3) * 1.8

            # Directional NW sun hillshade from neighboring elevations
            dhx = elev_at(gx + 1, gy) - elev_at(gx - 1, gy)
            dhy = elev_at(gx, gy + 1) - elev_at(gx, gy - 1)
            slope_shade = -(dhx + dhy) * 5.8 + (hi - 16) * 2.8

            # Boundary transition detection for crisp cliffs, shorelines, and forest edges
            adj_diff = sum(
                1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if (obs_at(gx + dx, gy + dy) == 15) != (obs == 15)
            )
            rdist = road_dist_px[my * 128 + mx] if road_dist_px is not None else 99.0

            if obs == 3840:  # Deep water / frozen bog / chasm
                if scheme in (0, 2):
                    r, g, b = 12.0 + n_coarse * 16.0, 56.0 + n_coarse * 20.0, 126.0 + n_coarse * 28.0
                elif scheme == 1:  # Frozen Karelia lake ice + frost rim
                    r, g, b = 52.0 + n_coarse * 20.0, 90.0 + n_coarse * 24.0, 126.0 + n_coarse * 28.0
                    if adj_diff:
                        r += 48.0; g += 44.0; b += 36.0
                else:
                    r, g, b = 26.0 + n_coarse * 16.0, 44.0 + n_coarse * 16.0, 62.0 + n_coarse * 20.0
                if adj_diff and scheme != 1:
                    r -= 12.0; g -= 12.0; b -= 14.0
            elif obs != 15:  # Rocky ridge / cliff / dense frozen taiga / jungle obstacle
                if scheme == 1:  # Deep snow forest taiga: coherent evergreen canopy clumps over shaded snow
                    canopy = n_canopy + n_broad * 0.45
                    if canopy > -0.02:
                        depth = max(0.0, min(1.0, (canopy + 0.02) * 3.2))
                        r = 58.0 - depth * 24.0 + n_fine * 8.0 + slope_shade * 0.4
                        g = 86.0 - depth * 22.0 + n_fine * 10.0 + slope_shade * 0.5
                        b = 64.0 - depth * 26.0 + n_fine * 6.0 + slope_shade * 0.3
                    else:
                        r = 126.0 + n_coarse * 26.0 + n_fine * 6.0 + slope_shade * 0.9
                        g = 144.0 + n_coarse * 24.0 + n_fine * 6.0 + slope_shade * 0.9
                        b = 156.0 + n_coarse * 22.0 + n_fine * 6.0 + slope_shade * 0.8
                    if adj_diff:
                        r *= 0.84; g *= 0.86; b *= 0.88
                elif scheme == 3:  # Desert granite/volcanic ridge with lit spurs & crags
                    spur = n_canopy * 18.0
                    r = 76.0 + n_broad * 26.0 + n_coarse * 24.0 + spur + n_fine * 8.0 + slope_shade * 1.15
                    g = 58.0 + n_broad * 20.0 + n_coarse * 20.0 + spur * 0.8 + n_fine * 6.0 + slope_shade * 0.95
                    b = 26.0 + n_broad * 10.0 + n_coarse * 10.0 + spur * 0.4 + n_fine * 4.0 + slope_shade * 0.55
                    if adj_diff:  # Crisp shadowed scarp base
                        r *= 0.66; g *= 0.64; b *= 0.64
                elif scheme == 2:  # Dense tropical canopy
                    r, g, b = 20.0 + n_coarse * 18.0, 42.0 + n_coarse * 24.0 + slope_shade * 0.6, 6.0 + n_coarse * 8.0
                else:  # Summer forest / stone ridge
                    r, g, b = 28.0 + n_coarse * 18.0, 48.0 + n_coarse * 24.0 + slope_shade * 0.6, 10.0 + n_coarse * 10.0
            else:  # Passable ground / road / slope
                road_w = max(0.0, min(1.0, (1.65 - rdist) / 1.15))
                if (fl & 0x0F00) in (0x0400, 0x0500, 0x0700):
                    road_w = max(road_w, 0.75)

                if scheme == 3:  # Desert sun-swept dunes, ochre gravel & convoy trails
                    r = 114.0 + n_broad * 30.0 + n_coarse * 22.0 + ripple * 24.0 + n_fine * 7.0 + tile_var + slope_shade
                    g = 96.0 + n_broad * 24.0 + n_coarse * 18.0 + ripple * 20.0 + n_fine * 6.0 + tile_var * 0.8 + slope_shade * 0.88
                    b = 26.0 + n_broad * 10.0 + n_coarse * 8.0 + ripple * 8.0 + n_fine * 4.0 + slope_shade * 0.42
                    if road_w > 0.0:
                        # Hard-packed pale caravan/tank track with slight warm brown edge
                        r = r * (1.0 - road_w * 0.65) + 146.0 * (road_w * 0.65)
                        g = g * (1.0 - road_w * 0.65) + 128.0 * (road_w * 0.65)
                        b = b * (1.0 - road_w * 0.65) + 60.0 * (road_w * 0.65)
                elif scheme == 1:  # Winter glistening snow clearing & churned brown-grey Raate track
                    r = 186.0 + n_broad * 24.0 + ripple * 18.0 + n_fine * 5.0 + slope_shade * 1.1
                    g = 196.0 + n_broad * 22.0 + ripple * 18.0 + n_fine * 5.0 + slope_shade * 1.1
                    b = 206.0 + n_broad * 18.0 + ripple * 16.0 + n_fine * 5.0 + slope_shade * 0.95
                    if road_w > 0.0:
                        r = r * (1.0 - road_w * 0.82) + 114.0 * (road_w * 0.82)
                        g = g * (1.0 - road_w * 0.82) + 104.0 * (road_w * 0.82)
                        b = b * (1.0 - road_w * 0.82) + 86.0 * (road_w * 0.82)
                elif scheme == 2:  # Tropical meadow / beach
                    r = 46.0 + n_broad * 22.0 + n_coarse * 16.0 + n_fine * 7.0 + slope_shade * 0.8
                    g = 66.0 + n_broad * 24.0 + n_coarse * 18.0 + n_fine * 7.0 + slope_shade * 0.9
                    b = 8.0 + n_coarse * 10.0 + slope_shade * 0.3
                    if road_w > 0.0:
                        r += 38.0 * road_w; g += 32.0 * road_w; b += 16.0 * road_w
                else:  # Summer steppe / meadow
                    r = 52.0 + n_broad * 22.0 + n_coarse * 16.0 + n_fine * 7.0 + slope_shade * 0.8
                    g = 72.0 + n_broad * 24.0 + n_coarse * 18.0 + n_fine * 7.0 + slope_shade * 0.9
                    b = 10.0 + n_coarse * 10.0 + slope_shade * 0.3
                    if road_w > 0.0:
                        r += 32.0 * road_w; g += 22.0 * road_w; b += 14.0 * road_w

                if adj_diff:  # Subtle cliff/forest margin ambient occlusion
                    r *= 0.86; g *= 0.86; b *= 0.86

            p = buf[my * 128 + mx]
            p[0], p[1], p[2] = r, g, b

    # Splat P-OBJECTS (rocks, palms/trees, scrub, buildings, fences, craters)
    if objects:
        def blend(mx_i: int, my_i: int, cr: float, cg: float, cb: float, alpha: float) -> None:
            if 0 <= mx_i < 128 and 0 <= my_i < 128:
                p = buf[my_i * 128 + mx_i]
                inv = 1.0 - alpha
                p[0] = p[0] * inv + cr * alpha
                p[1] = p[1] * inv + cg * alpha
                p[2] = p[2] * inv + cb * alpha

        px_w, px_h = float(w * 32), float(h * 32)
        for off in range(0, len(objects) - 9, 10):
            ox, oy, layer = struct.unpack_from("<HHB", objects, off)
            mx = min(127, max(0, int(ox * 128.0 / px_w)))
            my = min(127, max(0, int(oy * 128.0 / px_h)))
            if layer == 5:  # Ground scrub / gravel / lichen
                blend(mx, my, 82.0 if scheme == 3 else 58.0, 74.0 if scheme == 3 else 76.0, 28.0, 0.38)
            elif layer == 3:  # Boulders / rocks
                blend(mx + 1, my + 1, 24.0, 20.0, 14.0, 0.45)
                blend(mx, my, 52.0 if scheme != 1 else 86.0, 44.0 if scheme != 1 else 86.0, 32.0 if scheme != 1 else 90.0, 0.80)
            elif layer == 4:  # Trees / palms / winter spruces
                blend(mx + 1, my + 1, 14.0, 18.0, 10.0, 0.42)
                if scheme == 1:
                    tc = (26.0, 56.0, 28.0)
                elif scheme == 3:
                    tc = (38.0, 68.0, 22.0)
                else:
                    tc = (22.0, 52.0, 10.0)
                blend(mx, my, *tc, 0.82)
            elif layer == 7:  # Fences / fort parapet walls
                blend(mx, my, 108.0, 86.0, 56.0, 0.72)
            elif layer == 9:  # Shell craters
                blend(mx, my, 52.0 if scheme == 3 else 68.0, 42.0 if scheme == 3 else 60.0, 26.0 if scheme == 3 else 50.0, 0.72)
            elif layer == 6:  # Buildings / cabins / bunkers (2x2 footprint + SE drop shadow)
                blend(mx + 1, my + 1, 24.0, 18.0, 12.0, 0.55)
                blend(mx + 2, my + 1, 24.0, 18.0, 12.0, 0.40)
                if scheme == 1:
                    rc = (140.0, 92.0, 58.0)
                elif scheme == 3:
                    rc = (164.0, 108.0, 60.0)
                else:
                    rc = (150.0, 76.0, 48.0)
                for dx, dy in ((0, 0), (1, 0), (0, 1)):
                    blend(mx + dx, my + dy, *rc, 0.90)
                blend(mx + 1, my + 1, rc[0] * 0.82, rc[1] * 0.82, rc[2] * 0.82, 0.85)

    out = bytearray(128 * 128 * 2)
    for i, (r, g, b) in enumerate(buf):
        struct.pack_into("<H", out, i * 2, _pack_rgb565(r, g, b))
    return bytes(out)


def clear_obstacles_rect(terrain: Dict[str, bytes], x0: int, y0: int, x1: int, y1: int) -> None:
    """Ensure dry land cells in rect are passable without EVER clearing water or aquatic shoreline tiles."""
    _scheme, w, h = struct.unpack("<3I", terrain["P-INFO"])
    obs = bytearray(terrain["P-OBSTACLES"])
    fl = bytearray(terrain["P-FLAGS"])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            idx = y * w + x
            cur_obs = struct.unpack_from("<H", obs, idx * 2)[0]
            cur_fl = struct.unpack_from("<I", fl, idx * 4)[0]
            if cur_obs == 3840 or (cur_fl & 0x0FF0) == 0x06F0 or (cur_obs != 15 and cur_obs != 240):
                continue
            struct.pack_into("<H", obs, idx * 2, 15)
    terrain["P-OBSTACLES"] = bytes(obs)
    terrain["P-FLAGS"] = bytes(fl)


def set_obstacles_rect(terrain: Dict[str, bytes], x0: int, y0: int, x1: int, y1: int, obs_val: int = 240) -> None:
    """Mark a rectangular region impassable for vehicles (240) or all (3840)."""
    _scheme, w, h = struct.unpack("<3I", terrain["P-INFO"])
    obs = bytearray(terrain["P-OBSTACLES"])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            struct.pack_into("<H", obs, (y * w + x) * 2, obs_val)
    terrain["P-OBSTACLES"] = bytes(obs)


def add_terrain_objects(terrain: Dict[str, bytes], objects: Sequence[Tuple[int, int, int, int, int]]) -> None:
    """Append (x_px, y_px, layer, obj_id, hp_hi) visual objects to P-OBJECTS."""
    buf = bytearray(terrain["P-OBJECTS"])
    for x_px, y_px, layer, obj_id, hp_hi in objects:
        oid_lo = obj_id & 0xFF
        oid_hi = (obj_id >> 8) & 0xFF
        buf.extend(struct.pack("<HHBHBBB", x_px, y_px, layer, 45824, 0, oid_lo, oid_hi))
    terrain["P-OBJECTS"] = bytes(buf)
