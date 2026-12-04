#!/usr/bin/env python3
"""
install_mod.py — Safe installer/uninstaller for the Forgotten Fronts extension pack
into Sudden Strike: Resource War.

What install does:
  1. Preserves a one-time backup of sudtest.ini -> sudtest.ini.bak.
  2. Idempotently prepends mod_lng.sue; to Common= and Menu=, and mod_desc.sue; to Game=.
  3. Copies mod_units/dist/mod_desc.sue and mod_units/dist/mod_lng.sue into the game root.
  4. Copies all 10 .ssm mission files from missions/dist/ into <game>/maps/single/.

Usage:
  python tools/install_mod.py
  python tools/install_mod.py --game-dir "C:\GOG Games\Sudden Strike Resource War"
  python tools/install_mod.py --uninstall
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GAME_DIR = Path(r"C:\GOG Games\Sudden Strike Resource War")
CANDIDATE_GAME_DIRS = (
    DEFAULT_GAME_DIR,
    Path(r"C:\Program Files (x86)\GOG Galaxy\Games\Sudden Strike Resource War"),
    Path(r"C:\Program Files\GOG Galaxy\Games\Sudden Strike Resource War"),
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Sudden Strike Resource War"),
    Path(r"D:\GOG Games\Sudden Strike Resource War"),
    Path.cwd(),
)
MOD_DESC_SRC = ROOT / "mod_units" / "dist" / "mod_desc.sue"
MOD_LNG_SRC = ROOT / "mod_units" / "dist" / "mod_lng.sue"
MISSIONS_SRC_DIR = ROOT / "missions" / "dist"


def detect_game_dir() -> Path:
    """Return the first accessible Sudden Strike: Resource War directory containing sudtest.ini across drives C..Z."""
    candidates: list[Path] = [Path.cwd(), *CANDIDATE_GAME_DIRS]
    for drive_letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        root = Path(f"{drive_letter}:\\")
        try:
            if not root.exists():
                continue
        except OSError:
            continue
        for rel in (
            r"GOG Games\Sudden Strike Resource War",
            r"Games\Sudden Strike Resource War",
            r"Sudden Strike Resource War",
            r"Program Files (x86)\GOG Galaxy\Games\Sudden Strike Resource War",
            r"Program Files\GOG Galaxy\Games\Sudden Strike Resource War",
            r"Program Files (x86)\Steam\steamapps\common\Sudden Strike Resource War",
        ):
            candidates.append(root / rel)
    for candidate in candidates:
        try:
            if (candidate / "sudtest.ini").is_file():
                return candidate
        except OSError:
            continue
    return DEFAULT_GAME_DIR


def prepend_archive_token(line: str, key: str, token: str) -> str:
    """Prepend `<token>;` to a `Key=value` line inside sudtest.ini if not already present."""
    stripped = line.rstrip("\r\n")
    eol = line[len(stripped) :]
    prefix = f"{key}="
    if not stripped.startswith(prefix):
        return line
    rhs = stripped[len(prefix) :]
    parts = [p for p in rhs.split(";") if p]
    lower_parts = [p.lower() for p in parts]
    if token.lower() not in lower_parts:
        rhs = f"{token};{rhs}" if rhs else token
    return f"{prefix}{rhs}{eol}"


def patch_sudtest_ini(ini_text: str) -> str:
    """Update Common=, Menu=, and Game= lines in [Data] idempotently, preserving formatting."""
    in_data = False
    out_lines: list[str] = []
    for line in ini_text.splitlines(keepends=True):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            in_data = s.lower() == "[data]"
            out_lines.append(line)
            continue
        if in_data and not s.startswith(";"):
            line = prepend_archive_token(line, "Common", "mod_lng.sue")
            line = prepend_archive_token(line, "Menu", "mod_lng.sue")
            line = prepend_archive_token(line, "Game", "mod_desc.sue")
        out_lines.append(line)
    return "".join(out_lines)


def install(game_dir: Path) -> None:
    if not game_dir.is_dir():
        raise FileNotFoundError(f"Game directory not found: {game_dir}")

    ini_path = game_dir / "sudtest.ini"
    bak_path = game_dir / "sudtest.ini.bak"
    single_dir = game_dir / "maps" / "single"

    if not ini_path.is_file():
        raise FileNotFoundError(f"Missing sudtest.ini in {game_dir}")
    if not MOD_DESC_SRC.is_file() or not MOD_LNG_SRC.is_file():
        raise FileNotFoundError("Missing mod_desc.sue or mod_lng.sue; run python mod_units/build_mod.py first.")

    ssm_files = sorted(MISSIONS_SRC_DIR.glob("*.ssm"))
    if len(ssm_files) != 10:
        raise FileNotFoundError(f"Expected 10 .ssm files in {MISSIONS_SRC_DIR}, found {len(ssm_files)}")

    single_dir.mkdir(parents=True, exist_ok=True)

    # 1. One-time backup of original sudtest.ini
    if not bak_path.exists():
        shutil.copy2(ini_path, bak_path)
        print(f"Backed up original sudtest.ini -> {bak_path}")
    else:
        print(f"Preserving existing backup: {bak_path}")

    # 2. Patch sudtest.ini preserving CRLF/original bytes encoding
    raw_bytes = ini_path.read_bytes()
    orig_text = raw_bytes.decode("cp1252")
    patched_text = patch_sudtest_ini(orig_text)
    if patched_text != orig_text:
        ini_path.write_bytes(patched_text.encode("cp1252"))
        print(f"Updated {ini_path} with mod_lng.sue & mod_desc.sue")
    else:
        print(f"{ini_path} already configured")

    # 3. Copy mod archives (skip if byte-for-byte identical, e.g. while unchanged)
    for src in (MOD_DESC_SRC, MOD_LNG_SRC):
        dst = game_dir / src.name
        if dst.is_file() and dst.read_bytes() == src.read_bytes():
            print(f"Up-to-date archive -> {dst} ({dst.stat().st_size:,} bytes)")
            continue
        shutil.copy2(src, dst)
        print(f"Installed archive -> {dst} ({dst.stat().st_size:,} bytes)")

    # 4. Copy single missions
    for ssm in ssm_files:
        dst = single_dir / ssm.name
        if dst.is_file() and dst.read_bytes() == ssm.read_bytes():
            print(f"Up-to-date mission -> {dst} ({dst.stat().st_size:,} bytes)")
            continue
        shutil.copy2(ssm, dst)
        print(f"Installed mission -> {dst} ({dst.stat().st_size:,} bytes)")

    print(f"\nInstallation complete: {len(ssm_files)} missions + 2 archives ready in {game_dir}")


def uninstall(game_dir: Path) -> None:
    ini_path = game_dir / "sudtest.ini"
    bak_path = game_dir / "sudtest.ini.bak"
    single_dir = game_dir / "maps" / "single"

    if bak_path.is_file():
        shutil.copy2(bak_path, ini_path)
        print(f"Restored {ini_path} from {bak_path}")

    for arc_name in ("mod_desc.sue", "mod_lng.sue"):
        p = game_dir / arc_name
        if p.exists():
            p.unlink()
            print(f"Removed {p}")

    for ssm in sorted(MISSIONS_SRC_DIR.glob("*.ssm")):
        p = single_dir / ssm.name
        if p.exists():
            p.unlink()
            print(f"Removed {p}")

    print("Uninstall complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Install Forgotten Fronts extension pack into Sudden Strike: Resource War")
    parser.add_argument("--game-dir", type=Path, default=None, help="Path to Sudden Strike Resource War folder (auto-detected if omitted)")
    parser.add_argument("--uninstall", action="store_true", help="Remove installed mod files and restore sudtest.ini.bak")
    args = parser.parse_args()
    target_dir = args.game_dir if args.game_dir is not None else detect_game_dir()

    try:
        if args.uninstall:
            uninstall(target_dir)
        else:
            install(target_dir)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
