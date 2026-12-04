#!/usr/bin/env python3
"""
Unit & round-trip tests for sue_tool.py and ssm_tool.py.
"""

import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import install_mod, ssm_tool, sue_tool

GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")


class TestSueTool(unittest.TestCase):
    def test_roundtrip_pack_unpack(self):
        payload = {
            "UNITS\\test_soldier": b"name \"Test\"\nhealth 150\n",
            "SHOTS\\test_gun": b"damage 40\n",
            "EMPTY\\blank": b"",
            "LONG\\big_data": b"ABCDEFGH" * 4096,
        }
        with tempfile.TemporaryDirectory() as td:
            arc = Path(td) / "test.sue"
            sue_tool.pack_dict(payload, arc)
            extracted = sue_tool.extract_all(arc)
            self.assertEqual(extracted, payload)


class TestSsmTool(unittest.TestCase):
    def test_script_builder_and_chunks(self):
        sb = ssm_tool.ScriptBuilder()
        sb.add(sb.c_mist(), sb.a_dialog(0) + sb.a_start_timer(1, 30))
        sb.add(sb.c_timer(1), sb.a_send_reinf(0, 0, 0, 1, 0) + sb.a_phrase(1))
        sb.add(
            sb.c_and(sb.c_units_in_loc_player_gt(0, 5, 3), sb.c_units_of_player_lt(1, 1)),
            sb.a_phrase(2) + sb.a_victory(),
        )
        raw = sb.to_bytes()
        cnt = struct.unpack_from("<I", raw, 0)[0]
        self.assertEqual(cnt, 3)

        # Verify each block starts with CAOF and ends with 0x7FFFFFFF
        pos = 4
        for _ in range(cnt):
            blen = struct.unpack_from("<I", raw, pos)[0]
            blk = raw[pos + 4 : pos + 4 + blen]
            self.assertEqual(blk[:4], b"CAOF")
            self.assertEqual(struct.unpack_from("<I", blk, len(blk) - 4)[0], 0x7FFFFFFF)
            pos += 4 + blen
        self.assertEqual(pos, len(raw))

        # Regression check: OP_UP must emit stock (utype, player, cmp, count) order with non-zero utype
        up_toks = sb.c_units_of_player_lt(0, 1, utype=3)
        self.assertEqual([t & 0x7FFFFFFF for t in up_toks[:-1]], [3, 0, ssm_tool.CMP_LT, 1])
        self.assertEqual(up_toks[-1], ssm_tool.OP_UP)

        # Regression check: once=True emits OP_ETC + OP_NOOP_11; once=False emits OP_ETC without OP_NOOP_11
        sb_rep = ssm_tool.ScriptBuilder()
        sb_rep.add(sb_rep.c_timer(60), sb_rep.a_send_reinf(0, 4, 10, 56, 0), once=False)
        rep_raw = sb_rep.to_bytes()
        rep_len = struct.unpack_from("<I", rep_raw, 4)[0]
        rep_toks = [struct.unpack_from("<I", rep_raw[8 : 8 + rep_len], k)[0] for k in range(4, rep_len, 4)]
        self.assertIn(ssm_tool.OP_ETC, rep_toks)
        self.assertNotIn(ssm_tool.OP_NOOP_11, rep_toks)

        ug_toks = sb_rep.c_units_in_group_lt(80, 16, utype=3)
        self.assertEqual([t & 0x7FFFFFFF for t in ug_toks[:-1]], [3, 80, ssm_tool.CMP_LT, 16])
        self.assertEqual(ug_toks[-1], ssm_tool.OP_UG)

    def test_add_terrain_objects_dom_record(self):
        t = {"P-OBJECTS": b""}
        ssm_tool.add_terrain_objects(t, [(320, 640, 6, 324, 0)])
        self.assertEqual(len(t["P-OBJECTS"]), 10)
        x, y, layer, u6, hp, hp_hi, obj_id = struct.unpack("<HHBBBBH", t["P-OBJECTS"])
        self.assertEqual((x, y, layer, u6, hp, hp_hi, obj_id), (320, 640, 6, 0, 179, 0, 324))

    def test_clear_obstacles_preserves_water(self):
        w, h = 8, 8
        obs = bytearray(struct.pack(f"<{w*h}H", *([15] * (w * h))))
        fl = bytearray(struct.pack(f"<{w*h}I", *([32768] * (w * h))))
        struct.pack_into("<H", obs, (2 * w + 2) * 2, 3840)
        struct.pack_into("<H", obs, (2 * w + 3) * 2, 240)
        struct.pack_into("<I", fl, (2 * w + 3) * 4, 0x86F0)
        struct.pack_into("<H", obs, (2 * w + 4) * 2, 240)  # regular dry obstacle
        terrain = {
            "P-INFO": struct.pack("<3I", 0, w, h),
            "P-OBSTACLES": bytes(obs),
            "P-FLAGS": bytes(fl),
        }
        ssm_tool.clear_obstacles_rect(terrain, 1, 1, 5, 5)
        self.assertEqual(struct.unpack_from("<H", terrain["P-OBSTACLES"], (2 * w + 2) * 2)[0], 3840)
        self.assertEqual(struct.unpack_from("<H", terrain["P-OBSTACLES"], (2 * w + 3) * 2)[0], 240)
        self.assertEqual(struct.unpack_from("<H", terrain["P-OBSTACLES"], (2 * w + 4) * 2)[0], 15)

    def test_roundtrip_stock_ssm_if_accessible(self):
        one_path = GAME_DIR / "maps" / "single" / "OneProblem.ssm"
        try:
            _magic, _ver, ch = ssm_tool.load_raw_chunks(one_path)
        except PermissionError:
            self.skipTest("Game directory outside sandbox (run outside sandbox for full stock file roundtrip)")
        unames = ssm_tool.parse_unames(ch["I-UNAMES"])
        self.assertEqual(len(unames), 345)
        self.assertEqual(len(ssm_tool.serialize_unames(unames)), 5520)

        units = ssm_tool.parse_units(ch["I-UNITS"], unames)
        uid_map = {nm: i for i, nm in enumerate(unames) if nm}
        self.assertEqual(ssm_tool.serialize_units(units, uid_map), ch["I-UNITS"])

        supp = ssm_tool.parse_support(ch["I-SUPPORT"], unames)
        self.assertEqual(ssm_tool.serialize_support(supp, uid_map), ch["I-SUPPORT"])


class TestInstallMod(unittest.TestCase):
    def test_patch_sudtest_ini_idempotent(self):
        sample = (
            "[Data]\r\n"
            "Common=lng.sue;[_single\\]maps\\single\\\r\n"
            "Menu=lng.sue;menu_common.sue\r\n"
            "Game=game_common.sue\r\n"
            "Scheme1=desc_common.sue;game_scheme1.sue\r\n"
            "[Game]\r\n"
            "VideoMode=3\r\n"
        )
        once = install_mod.patch_sudtest_ini(sample)
        twice = install_mod.patch_sudtest_ini(once)
        self.assertEqual(once, twice)
        self.assertIn("Common=mod_lng.sue;lng.sue;[_single\\]maps\\single\\\r\n", once)
        self.assertIn("Menu=mod_lng.sue;lng.sue;menu_common.sue\r\n", once)
        self.assertIn("Game=mod_desc.sue;game_common.sue\r\n", once)
        self.assertIn("Scheme1=desc_common.sue;game_scheme1.sue\r\n", once)

    def test_detect_game_dir_returns_path(self):
        detected = install_mod.detect_game_dir()
        self.assertIsInstance(detected, Path)

    def test_batch_install_and_uninstall_roundtrip(self):
        if os.name != "nt":
            self.skipTest("Windows batch installer test")
        sample_ini = (
            "[Data]\r\n"
            "Common=lng.sue;[_single\\]maps\\single\\\r\n"
            "Menu=lng.sue;menu_common.sue\r\n"
            "Game=game_common.sue\r\n"
            "[Game]\r\n"
            "VideoMode=3\r\n"
        )
        with tempfile.TemporaryDirectory() as td:
            gdir = Path(td)
            (gdir / "sudtest.ini").write_bytes(sample_ini.encode("cp1252"))
            res = subprocess.run(
                ["cmd", "/c", str(ROOT / "install.bat"), str(gdir)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(res.returncode, 0, f"install.bat failed:\n{res.stdout}\n{res.stderr}")
            self.assertEqual(res.stderr.strip(), "", f"Unexpected stderr from install.bat:\n{res.stderr}")
            self.assertFalse((ROOT / "Single").exists(), "Unescaped redirection created stray Single file")
            self.assertTrue((gdir / "sudtest.ini.bak").is_file())
            self.assertTrue((gdir / "mod_desc.sue").is_file())
            self.assertTrue((gdir / "mod_lng.sue").is_file())
            patched = (gdir / "sudtest.ini").read_bytes().decode("cp1252")
            self.assertIn("Common=mod_lng.sue;lng.sue;[_single\\]maps\\single\\\r\n", patched)
            self.assertIn("Menu=mod_lng.sue;lng.sue;menu_common.sue\r\n", patched)
            self.assertIn("Game=mod_desc.sue;game_common.sue\r\n", patched)
            ssms = list((gdir / "maps" / "single").glob("*.ssm"))
            self.assertEqual(len(ssms), 10)

            res_u = subprocess.run(
                ["cmd", "/c", str(ROOT / "uninstall.bat"), str(gdir)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(res_u.returncode, 0, f"uninstall.bat failed:\n{res_u.stdout}\n{res_u.stderr}")
            self.assertEqual((gdir / "sudtest.ini").read_bytes().decode("cp1252"), sample_ini)
            self.assertFalse((gdir / "mod_desc.sue").exists())
            self.assertEqual(list((gdir / "maps" / "single").glob("*.ssm")), [])

    def test_installed_files_in_game_dir_if_accessible(self):
        try:
            ini_text = (GAME_DIR / "sudtest.ini").read_text(encoding="cp1252")
        except PermissionError:
            self.skipTest("Game directory outside sandbox (run outside sandbox to verify installed game files)")
        self.assertTrue((GAME_DIR / "sudtest.ini.bak").is_file())
        self.assertTrue((GAME_DIR / "mod_desc.sue").is_file())
        self.assertTrue((GAME_DIR / "mod_lng.sue").is_file())
        self.assertIn("mod_lng.sue;lng.sue", ini_text)
        self.assertIn("Game=mod_desc.sue;game_common.sue", ini_text)
        for src in (ROOT / "missions" / "dist").glob("*.ssm"):
            dst = GAME_DIR / "maps" / "single" / src.name
            self.assertTrue(dst.is_file(), f"Missing installed mission: {dst}")
            self.assertEqual(dst.stat().st_size, src.stat().st_size)


if __name__ == "__main__":
    unittest.main()
