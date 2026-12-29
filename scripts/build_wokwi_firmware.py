#!/usr/bin/env python3
"""
Build ESP32-S3 Wokwi self-test firmware using arduino-cli.

Compiles firmware/selftest/selftest.ino (generated from hardware/wiring.yaml)
with firmware/hal on the include path, and writes:
  - firmware/build/esp32s3.merged.bin
  - firmware/build/esp32s3.elf
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKETCH_DIR = ROOT / "firmware" / "selftest"
HAL_DIR = ROOT / "firmware" / "hal"
BUILD_DIR = ROOT / "firmware" / "build"
FQBN = "esp32:esp32:esp32s3"


def find_arduino_cli() -> str | None:
    for name in ("arduino-cli", "arduino-cli.exe"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [
        Path.home() / "scoop" / "shims" / "arduino-cli.exe",
        Path.home() / "scoop" / "apps" / "arduino-cli" / "current" / "arduino-cli.exe",
        Path(r"C:\Program Files\Arduino CLI\arduino-cli.exe"),
    ]
    for p in candidates:
        if p.is_file():
            return str(p)
    return None


def find_esptool() -> Path | None:
    arduino15 = Path.home() / "AppData" / "Local" / "Arduino15" / "packages" / "esp32" / "tools" / "esptool_py"
    if arduino15.is_dir():
        matches = sorted(arduino15.rglob("esptool.exe"), reverse=True)
        if matches:
            return matches[0]
    found = shutil.which("esptool") or shutil.which("esptool.exe")
    return Path(found) if found else None


def main() -> int:
    cli = find_arduino_cli()
    if not cli:
        print("[ERROR] 找不到 arduino-cli，請先執行：scoop install arduino-cli", file=sys.stderr)
        return 1

    if not (SKETCH_DIR / "selftest.ino").is_file():
        print(f"[ERROR] 找不到 {SKETCH_DIR / 'selftest.ino'}，請先執行 python scripts/generate_all.py", file=sys.stderr)
        return 1

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    hal_inc = str(HAL_DIR).replace("\\", "/")

    hal_flag = f'-I"{hal_inc}"' if " " in hal_inc else f"-I{hal_inc}"

    cmd = [
        cli,
        "compile",
        "--fqbn", FQBN,
        "--build-property", f"compiler.cpp.extra_flags={hal_flag}",
        "--build-property", f"compiler.c.extra_flags={hal_flag}",
        "--output-dir", str(BUILD_DIR),
        str(SKETCH_DIR),
    ]
    print(f"[BUILD] 執行 arduino-cli ({cli})...")
    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        print(f"[ERROR] 編譯失敗（exit {proc.returncode}）", file=sys.stderr)
        return proc.returncode

    elf_src = BUILD_DIR / "selftest.ino.elf"
    merged_src = BUILD_DIR / "selftest.ino.merged.bin"
    elf_dst = BUILD_DIR / "esp32s3.elf"
    merged_dst = BUILD_DIR / "esp32s3.merged.bin"

    if not elf_src.is_file():
        print(f"[ERROR] 找不到預期輸出檔：{elf_src}", file=sys.stderr)
        return 1
    shutil.copy2(elf_src, elf_dst)

    if merged_src.is_file():
        shutil.copy2(merged_src, merged_dst)
    else:
        boot = BUILD_DIR / "selftest.ino.bootloader.bin"
        parts = BUILD_DIR / "selftest.ino.partitions.bin"
        app = BUILD_DIR / "selftest.ino.bin"
        esptool = find_esptool()
        if not esptool:
            print("[ERROR] 找不到 selftest.ino.merged.bin 且無法定位 esptool.exe", file=sys.stderr)
            return 1
        merge_cmd = [
            str(esptool), "--chip", "esp32s3", "merge_bin",
            "-o", str(merged_dst),
            "--flash_mode", "dio",
            "--flash_size", "4MB",
            "0x0000", str(boot),
            "0x8000", str(parts),
            "0x10000", str(app),
        ]
        print(f"[MERGE] 產生 merged.bin ({esptool.name})...")
        mproc = subprocess.run(merge_cmd, check=False)
        if mproc.returncode != 0:
            print(f"[ERROR] merge_bin 失敗（exit {mproc.returncode}）", file=sys.stderr)
            return mproc.returncode

    print(f"[PASS] {merged_dst.relative_to(ROOT).as_posix()} ({merged_dst.stat().st_size:,} B)")
    print(f"[PASS] {elf_dst.relative_to(ROOT).as_posix()} ({elf_dst.stat().st_size:,} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
