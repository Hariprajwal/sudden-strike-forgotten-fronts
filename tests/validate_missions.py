#!/usr/bin/env python3
"""
validate_missions.py — Rigorous QA validation suite for all 10 custom .ssm missions
and mod_desc.sue / mod_lng.sue archives.
"""

from collections import deque
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from missions import mission_lib
from mod_units import build_mod
from tools import ssm_tool, sue_tool

GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")
MISSIONS_DIR = ROOT / "missions" / "dist"
MOD_DESC_SUE = ROOT / "mod_units" / "dist" / "mod_desc.sue"
MOD_LNG_SUE = ROOT / "mod_units" / "dist" / "mod_lng.sue"


class TestForgottenFrontsPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ssm_files = sorted(MISSIONS_DIR.glob("*.ssm"))
        try:
            cls.stock_desc = sue_tool.extract_all(GAME_DIR / "desc_common.sue")
            cls.catalog = mission_lib.load_unit_catalog()
            cls.has_game = True
        except PermissionError:
            cls.has_game = False

        cls.mod_desc = sue_tool.extract_all(MOD_DESC_SUE)
        cls.mod_lng = sue_tool.extract_all(MOD_LNG_SUE)
        if "UNITS\\UNITS" in cls.mod_desc:
            cls.units_registry = {
                parts[1].lower()
                for ln in cls.mod_desc["UNITS\\UNITS"].decode("cp1252").splitlines()
                if len(parts := ln.split()) >= 2
            }
        else:
            cls.units_registry = set()
        if "AVIA\\AVIA" in cls.mod_desc:
            cls.avia_registry = {
                parts[1].lower()
                for ln in cls.mod_desc["AVIA\\AVIA"].decode("cp1252").splitlines()
                if len(parts := ln.split()) >= 2
            }
        else:
            cls.avia_registry = set()

    def test_exact_10_missions_exist(self):
        names = [p.name for p in self.ssm_files]
        self.assertEqual(len(names), 10, f"Expected 10 missions, got {names}")
        self.assertIn("India 1 - Kohima 1944.ssm", names)
        self.assertIn("India 2 - Asal Uttar 1965.ssm", names)
        self.assertIn("India 3 - Longewala 1971.ssm", names)

    def test_mod_archives_integrity(self):
        self.assertIn("UNITS\\UNITS", self.mod_desc)
        self.assertIn("AVIA\\AVIA", self.mod_desc)
        for uid, _, _, _ in build_mod.CUSTOM_UNIT_SPECS:
            self.assertIn(f"UNITS\\{uid}", self.mod_desc)
            self.assertIn(uid.lower(), self.units_registry, f"{uid} missing from UNITS\\UNITS")
        self.assertIn("AVIA\\iaf_hunter", self.mod_desc)
        self.assertIn("iaf_hunter", self.avia_registry, "iaf_hunter missing from AVIA\\AVIA")
        self.assertIn("desc.lng", self.mod_lng)
        desc_lng_txt = self.mod_lng["desc.lng"].decode("cp1252")
        for uid, _, disp, _ in build_mod.CUSTOM_UNIT_SPECS:
            entry = f"UNIT_{uid.upper()}_NAME\t{disp}"
            self.assertIn(entry, desc_lng_txt)
            self.assertTrue(all(ord(ch) < 128 for ch in entry), f"Non-ASCII in desc.lng: {entry}")
        if self.has_game:
            ref_errors = build_mod.validate_descriptor_refs(self.mod_desc, self.stock_desc)
            self.assertEqual(ref_errors, [], f"Invalid descriptor references: {ref_errors}")

    def test_every_mission_binary_and_gameplay_integrity(self):
        for p in self.ssm_files:
            with self.subTest(mission=p.name):
                magic, ver, ch = ssm_tool.load_raw_chunks(p)
                self.assertEqual(magic, ssm_tool.MS2S_MAGIC)
                self.assertEqual(ver, ssm_tool.MS2S_VERSION)

                scheme, w, h = struct.unpack("<3I", ch["P-INFO"])
                self.assertIn(scheme, (0, 1, 2, 3))
                self.assertIn(w, (128, 256, 384, 512))
                self.assertEqual(w, h)
                self.assertEqual(len(ch["P-RHOMBS"]), w * h * 4)
                self.assertEqual(len(ch["P-OBSTACLES"]), w * h * 2)
                self.assertEqual(len(ch["P-MINI"]), 32768)
                mini_px = struct.unpack_from("<16384H", ch["P-MINI"])
                self.assertGreaterEqual(
                    len(set(mini_px)),
                    120,
                    f"{p.name}: P-MINI lacks terrain detail (only {len(set(mini_px))} colors)",
                )
                self.assertEqual(len(ch["I-ZONES"]), w * h)
                self.assertEqual(len(ch["I-MINES"]), w * h)
                self.assertEqual(len(ch["I-FLAGS"]), 520)
                self.assertEqual(len(ch["I-GROUPS"]), 2900)
                self.assertEqual(len(ch["I-PLAYERS"]), 1592)
                self.assertEqual(len(ch["I-MISXINF"]), 392)
                self.assertGreater(len(ch["I-DESC"]), 150)
                self.assertTrue(
                    all(b < 128 for b in ch["I-DESC"]),
                    f"{p.name}: I-DESC contains >=0x80 bytes that halt n2Menu AcquireUnicode",
                )

                unames = ssm_tool.parse_unames(ch["I-UNAMES"])
                self.assertEqual(len(unames), 345)
                uid_map = {nm: i for i, nm in enumerate(unames) if nm}
                for nm in uid_map:
                    self.assertIn(nm.lower(), self.units_registry, f"{p.name}: {nm} missing from UNITS\\UNITS")

                units = ssm_tool.parse_units(ch["I-UNITS"], unames)
                self.assertGreater(len(units), 20, "Mission has too few units")

                # Check player has generous forces & enemies exist
                p0_cnt = sum(1 for u in units if u.player == 0)
                p1_cnt = sum(1 for u in units if u.player == 1)
                self.assertGreaterEqual(p0_cnt, 10, f"{p.name}: too few player units")
                self.assertGreaterEqual(p1_cnt, 10, f"{p.name}: too few enemy units")

                # Check every unit is on dry passable ground (never water!), valid uid, and properly crewed
                seen_coords = set()
                obs = ch["P-OBSTACLES"]
                fl_chunk = ch["P-FLAGS"]
                tpl_paths = {
                    "India 1 - Kohima 1944.ssm": GAME_DIR / "maps" / "mplay" / "(2x2) Jungles.smm",
                    "India 2 - Asal Uttar 1965.ssm": GAME_DIR / "maps" / "mplay" / "(2x2) Two Rivers.smm",
                    "India 3 - Longewala 1971.ssm": GAME_DIR / "maps" / "single" / "Desert.ssm",
                    "Israel 1 - Abu-Ageila 1967.ssm": GAME_DIR / "maps" / "single" / "DesertEndeavour.ssm",
                    "China 1942 - Changsha.ssm": GAME_DIR / "maps" / "mplay" / "(2x2) Cross.smm",
                    "New Guinea 1942 - Milne Bay.ssm": GAME_DIR / "maps" / "single" / "BigLanding.ssm",
                }
                orig_obs = orig_fl = None
                if self.has_game and p.name in tpl_paths and tpl_paths[p.name].is_file():
                    _, _, tch = ssm_tool.load_raw_chunks(tpl_paths[p.name])
                    orig_obs = tch["P-OBSTACLES"]
                    orig_fl = tch["P-FLAGS"]
                for u in units:
                    self.assertIn(u.uid, uid_map)
                    if self.has_game:
                        self.assertIn(u.uid, self.catalog)
                        spec = self.catalog[u.uid]
                        if spec.crew_number > 0:
                            self.assertEqual(len(u.crew), spec.crew_number, f"{p.name}: {u.uid} crew mismatch")
                    tx, ty = u.x // 32, u.y // 32
                    self.assertTrue(2 <= tx < w - 2 and 2 <= ty < h - 2, f"{p.name}: {u.uid} out of bounds ({tx},{ty})")
                    tile_idx = ty * w + tx
                    tile_obs = struct.unpack_from("<H", obs, tile_idx * 2)[0]
                    tile_fl = struct.unpack_from("<I", fl_chunk, tile_idx * 4)[0]
                    self.assertEqual(tile_obs, 15, f"{p.name}: {u.uid} spawned on impassable tile ({tx},{ty}) obs={tile_obs}")
                    self.assertNotEqual(tile_fl & 0x0FF0, 0x06F0, f"{p.name}: {u.uid} spawned on water flag ({tx},{ty}) fl={tile_fl:#x}")
                    if orig_obs is not None and orig_fl is not None:
                        o_obs = struct.unpack_from("<H", orig_obs, tile_idx * 2)[0]
                        o_fl = struct.unpack_from("<I", orig_fl, tile_idx * 4)[0]
                        self.assertEqual(o_obs, 15, f"{p.name}: {u.uid} on original non-dry tile ({tx},{ty}) orig_obs={o_obs}")
                        self.assertNotEqual(o_fl & 0x0FF0, 0x06F0, f"{p.name}: {u.uid} on original water ({tx},{ty})")
                    self.assertNotIn((u.x, u.y), seen_coords, f"{p.name}: stacked unit at ({u.x},{u.y})")
                    seen_coords.add((u.x, u.y))

                # Ensure no stock deep-water tile (obs==3840) was turned into walkable ground
                if orig_obs is not None:
                    for idx_c in range(w * h):
                        if struct.unpack_from("<H", orig_obs, idx_c * 2)[0] == 3840:
                            self.assertEqual(
                                struct.unpack_from("<H", obs, idx_c * 2)[0],
                                3840,
                                f"{p.name}: stock deep water tile cleared at idx={idx_c}",
                            )

                # Check I-SUPPORT, aviation slots, & descent/cargo unit IDs in I-PLAYERS
                supp = ssm_tool.parse_support(ch["I-SUPPORT"], unames)
                self.assertEqual(len(supp), 64)
                pl_raw = ch["I-PLAYERS"]
                pl_cnt = struct.unpack_from("<I", pl_raw, 0)[0]
                for pi in range(pl_cnt):
                    p_off = 4 + pi * 397
                    for slot_i in range(5):
                        av_off = p_off + 37 + slot_i * 44
                        raw_av = pl_raw[av_off : av_off + 32].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                        if raw_av:
                            self.assertIn(raw_av.lower(), self.avia_registry, f"{p.name}: player[{pi}] plane {raw_av} missing from AVIA\\AVIA")
                    for grp_off in (257, 327):
                        for si in range(4):
                            so = p_off + grp_off + 2 + si * 16
                            uid_s = pl_raw[so : so + 16].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
                            if uid_s:
                                self.assertIn(uid_s.lower(), self.units_registry, f"{p.name}: player[{pi}] drop unit {uid_s} missing from UNITS\\UNITS")

                # Parse phrases
                ip2 = ch["I-PHRASE2"]
                p2_cnt = struct.unpack_from("<I", ip2, 0)[0]
                pos = 4
                phrases = {}
                for idx in range(p2_cnt):
                    _fl, plen = struct.unpack_from("<II", ip2, pos)
                    pos += 8
                    raw_p = ip2[pos : pos + plen].rstrip(b"\x00")
                    self.assertTrue(
                        all(b < 128 for b in raw_p),
                        f"{p.name}: phrase[{idx}] contains >=0x80 byte",
                    )
                    phrases[idx] = raw_p.decode("ascii")
                    pos += plen

                # Painted zones set
                painted_zones = set(ch["I-ZONES"]) - {0}
                flags_pos = {}
                for fi in range(26):
                    fx, fy, _, _, fo = struct.unpack_from("<5i", ch["I-FLAGS"], fi * 20)
                    if fx >= 0 and fy >= 0:
                        flags_pos[fi] = (fx, fy, fo)
                        f_obs = struct.unpack_from("<H", obs, (fy * w + fx) * 2)[0]
                        f_fl = struct.unpack_from("<I", fl_chunk, (fy * w + fx) * 4)[0]
                        self.assertEqual(f_obs, 15, f"{p.name}: flag {fi} on impassable tile ({fx},{fy}) obs={f_obs}")
                        self.assertNotEqual(f_fl & 0x0FF0, 0x06F0, f"{p.name}: flag {fi} on water ({fx},{fy})")

                # Verify capturable Hospital (zone 56, flag 10) & Workshop (zone 57, flag 11)
                zones_bytes = ch["I-ZONES"]
                for fid_fac, zid_fac in ((10, 56), (11, 57)):
                    self.assertIn(zid_fac, painted_zones, f"{p.name}: missing facility zone {zid_fac}")
                    self.assertIn(fid_fac, flags_pos, f"{p.name}: missing facility flag {fid_fac}")
                    fx, fy, fo = flags_pos[fid_fac]
                    self.assertEqual(fo, 1, f"{p.name}: facility flag {fid_fac} should use interior owner=1 (got {fo})")
                    self.assertEqual(zones_bytes[fy * w + fx], zid_fac, f"{p.name}: facility flag {fid_fac} not inside zone {zid_fac}")

                # Bridge-aware BFS reachability from Player 0 start units to all Player 1 units and facilities
                p0_starts = [(u.x // 32, u.y // 32) for u in units if u.player == 0]
                p1_starts = [(u.x // 32, u.y // 32) for u in units if u.player == 1]
                self.assertGreater(len(p0_starts), 0, f"{p.name}: no player 0 units")
                self.assertGreater(len(p1_starts), 0, f"{p.name}: no player 1 units")
                vis = bytearray(w * h)
                bfs_q = deque()
                for sx, sy in p0_starts:
                    sidx = sy * w + sx
                    if not vis[sidx]:
                        vis[sidx] = 1
                        bfs_q.append((sx, sy))
                while bfs_q:
                    bx, by = bfs_q.popleft()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = bx + dx, by + dy
                        if 0 <= nx < w and 0 <= ny < h:
                            nidx = ny * w + nx
                            if vis[nidx]:
                                continue
                            no = struct.unpack_from("<H", obs, nidx * 2)[0]
                            nf = struct.unpack_from("<I", fl_chunk, nidx * 4)[0]
                            if no == 3840 or (nf & 0x0FF0) == 0x06F0:
                                continue
                            if no == 15 or (nf & 0x0FF0) == 0x00F0:
                                vis[nidx] = 1
                                bfs_q.append((nx, ny))
                unreachable_p1 = [(tx, ty) for tx, ty in p1_starts if not vis[ty * w + tx]]
                self.assertEqual(unreachable_p1, [], f"{p.name}: unreachable enemy units from P0: {unreachable_p1[:5]}")
                for fid_fac in (10, 11):
                    fx, fy, _ = flags_pos[fid_fac]
                    self.assertTrue(vis[fy * w + fx], f"{p.name}: facility flag {fid_fac}@({fx},{fy}) unreachable from P0")

                # Validate I-SCRIPTS CAOF structure & references
                isc = ch["I-SCRIPTS"]
                scnt = struct.unpack_from("<I", isc, 0)[0]
                self.assertGreaterEqual(scnt, 10)
                spos = 4
                has_victory = False
                has_defeat = False
                repeating_fac_zones = set()
                for _ in range(scnt):
                    blen = struct.unpack_from("<I", isc, spos)[0]
                    blk = isc[spos + 4 : spos + 4 + blen]
                    spos += 4 + blen
                    self.assertEqual(blk[:4], b"CAOF")
                    toks = [struct.unpack_from("<I", blk, k)[0] for k in range(4, len(blk), 4)]
                    self.assertEqual(toks[-1], 0x7FFFFFFF)
                    self.assertIn(ssm_tool.OP_ETC, toks, f"{p.name}: trigger missing OP_ETC")
                    # Check phrase/srfs/tm references
                    for ti, t in enumerate(toks):
                        if t == ssm_tool.OP_TM and ti >= 1:
                            res = toks[ti - 1] & 0x7FFFFFFF
                            if res == 1:
                                has_victory = True
                            elif res == 2:
                                has_defeat = True
                        elif t in (ssm_tool.OP_SP, ssm_tool.OP_SMD) and ti >= 1:
                            pid = toks[ti - 1] & 0x7FFFFFFF
                            self.assertTrue(phrases.get(pid, ""), f"{p.name}: empty phrase[{pid}]")
                        elif t == ssm_tool.OP_SRFS and ti >= 5:
                            blk_idx = toks[ti - 4] & 0x7FFFFFFF
                            flag_id = toks[ti - 3] & 0x7FFFFFFF
                            zone_id = toks[ti - 2] & 0x7FFFFFFF
                            self.assertGreater(len(supp[blk_idx]), 0, f"{p.name}: empty srfs block {blk_idx}")
                            self.assertIn(flag_id, flags_pos, f"{p.name}: missing flag {flag_id}")
                            self.assertIn(zone_id, painted_zones, f"{p.name}: unpainted zone {zone_id}")
                            if ssm_tool.OP_NOOP_11 not in toks and zone_id in (56, 57):
                                repeating_fac_zones.add(zone_id)
                        elif t in (ssm_tool.OP_UPL, ssm_tool.OP_UGL) and ti >= 1:
                            zone_id = toks[ti - 1] & 0x7FFFFFFF
                            self.assertIn(zone_id, painted_zones, f"{p.name}: unpainted loc {zone_id}")
                        elif t == ssm_tool.OP_UP and ti >= 4:
                            up_utype = toks[ti - 4] & 0x7FFFFFFF
                            up_player = toks[ti - 3] & 0x7FFFFFFF
                            self.assertIn(up_utype, (1, 3, 9, 11, 15), f"{p.name}: invalid OP_UP utype={up_utype}")
                            self.assertIn(up_player, (0, 1, 2, 3), f"{p.name}: invalid OP_UP player={up_player}")
                self.assertEqual(spos, len(isc))
                self.assertEqual(repeating_fac_zones, {56, 57}, f"{p.name}: missing repeating facility SRFS triggers: {repeating_fac_zones}")
                self.assertTrue(has_victory, f"{p.name}: missing Victory script")
                self.assertTrue(has_defeat, f"{p.name}: missing Defeat script")


if __name__ == "__main__":
    unittest.main()
