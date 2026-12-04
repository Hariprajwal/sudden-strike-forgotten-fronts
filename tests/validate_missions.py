#!/usr/bin/env python3
"""
validate_missions.py — Rigorous QA validation suite for all 10 custom .ssm missions
and mod_desc.sue / mod_lng.sue archives.
"""

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "missions"))
sys.path.insert(0, str(ROOT / "mod_units"))

import build_mod
import mission_lib
import ssm_tool
import sue_tool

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

    def test_exact_10_missions_exist(self):
        names = [p.name for p in self.ssm_files]
        self.assertEqual(len(names), 10, f"Expected 10 missions, got {names}")
        self.assertIn("India 1 - Kohima 1944.ssm", names)
        self.assertIn("India 2 - Asal Uttar 1965.ssm", names)
        self.assertIn("India 3 - Longewala 1971.ssm", names)

    def test_mod_archives_integrity(self):
        for uid, _, _, _ in build_mod.CUSTOM_UNIT_SPECS:
            self.assertIn(f"UNITS\\{uid}", self.mod_desc)
        self.assertIn("AVIA\\iaf_hunter", self.mod_desc)
        self.assertIn("desc.lng", self.mod_lng)
        desc_lng_txt = self.mod_lng["desc.lng"].decode("cp1252")
        for uid, _, disp, _ in build_mod.CUSTOM_UNIT_SPECS:
            self.assertIn(f"UNIT_{uid.upper()}_NAME\t{disp}", desc_lng_txt)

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
                self.assertEqual(len(ch["I-ZONES"]), w * h)
                self.assertEqual(len(ch["I-MINES"]), w * h)
                self.assertEqual(len(ch["I-FLAGS"]), 520)
                self.assertEqual(len(ch["I-GROUPS"]), 2900)
                self.assertEqual(len(ch["I-PLAYERS"]), 1592)
                self.assertEqual(len(ch["I-MISXINF"]), 392)
                self.assertGreater(len(ch["I-DESC"]), 80)

                unames = ssm_tool.parse_unames(ch["I-UNAMES"])
                self.assertEqual(len(unames), 345)
                uid_map = {nm: i for i, nm in enumerate(unames) if nm}

                units = ssm_tool.parse_units(ch["I-UNITS"], unames)
                self.assertGreater(len(units), 20, "Mission has too few units")

                # Check player has generous forces & enemies exist
                p0_cnt = sum(1 for u in units if u.player == 0)
                p1_cnt = sum(1 for u in units if u.player == 1)
                self.assertGreaterEqual(p0_cnt, 10, f"{p.name}: too few player units")
                self.assertGreaterEqual(p1_cnt, 10, f"{p.name}: too few enemy units")

                # Check every unit is on passable ground, valid uid, and properly crewed
                seen_coords = set()
                obs = ch["P-OBSTACLES"]
                for u in units:
                    self.assertIn(u.uid, uid_map)
                    if self.has_game:
                        self.assertIn(u.uid, self.catalog)
                        spec = self.catalog[u.uid]
                        if spec.crew_number > 0:
                            self.assertEqual(len(u.crew), spec.crew_number, f"{p.name}: {u.uid} crew mismatch")
                    tx, ty = u.x // 32, u.y // 32
                    self.assertTrue(2 <= tx < w - 2 and 2 <= ty < h - 2, f"{p.name}: {u.uid} out of bounds ({tx},{ty})")
                    tile_obs = struct.unpack_from("<H", obs, (ty * w + tx) * 2)[0]
                    self.assertEqual(tile_obs, 15, f"{p.name}: {u.uid} spawned on impassable tile ({tx},{ty}) obs={tile_obs}")
                    self.assertNotIn((u.x, u.y), seen_coords, f"{p.name}: stacked unit at ({u.x},{u.y})")
                    seen_coords.add((u.x, u.y))

                # Check I-SUPPORT
                supp = ssm_tool.parse_support(ch["I-SUPPORT"], unames)
                self.assertEqual(len(supp), 64)

                # Parse phrases
                ip2 = ch["I-PHRASE2"]
                p2_cnt = struct.unpack_from("<I", ip2, 0)[0]
                pos = 4
                phrases = {}
                for idx in range(p2_cnt):
                    _fl, plen = struct.unpack_from("<II", ip2, pos)
                    pos += 8
                    phrases[idx] = ip2[pos : pos + plen].rstrip(b"\x00").decode("cp1252", errors="replace")
                    pos += plen

                # Painted zones set
                painted_zones = set(ch["I-ZONES"]) - {0}
                flags_pos = {}
                for fi in range(26):
                    fx, fy, _, _, _ = struct.unpack_from("<5i", ch["I-FLAGS"], fi * 20)
                    if fx >= 0 and fy >= 0:
                        flags_pos[fi] = (fx, fy)

                # Validate I-SCRIPTS CAOF structure & references
                isc = ch["I-SCRIPTS"]
                scnt = struct.unpack_from("<I", isc, 0)[0]
                self.assertGreaterEqual(scnt, 5)
                spos = 4
                has_victory = False
                has_defeat = False
                for _ in range(scnt):
                    blen = struct.unpack_from("<I", isc, spos)[0]
                    blk = isc[spos + 4 : spos + 4 + blen]
                    spos += 4 + blen
                    self.assertEqual(blk[:4], b"CAOF")
                    toks = [struct.unpack_from("<I", blk, k)[0] for k in range(4, len(blk), 4)]
                    self.assertEqual(toks[-1], 0x7FFFFFFF)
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
                        elif t in (ssm_tool.OP_UPL, ssm_tool.OP_UGL) and ti >= 1:
                            zone_id = toks[ti - 1] & 0x7FFFFFFF
                            self.assertIn(zone_id, painted_zones, f"{p.name}: unpainted loc {zone_id}")
                self.assertEqual(spos, len(isc))
                self.assertTrue(has_victory, f"{p.name}: missing Victory script")
                self.assertTrue(has_defeat, f"{p.name}: missing Defeat script")


if __name__ == "__main__":
    unittest.main()
