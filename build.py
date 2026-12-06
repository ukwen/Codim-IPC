#!/usr/bin/env python3
"""Cross-platform C-IPC/JGSL build entry point (Linux, macOS and Windows)."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import sys


def run(command: list[str]) -> None:
    print("+", subprocess.list2cmdline(command) if os.name == "nt" else " ".join(command), flush=True)
    subprocess.run(command, check=True)


def main() -> int:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", default="build")
    parser.add_argument("--config", default="Release")
    parser.add_argument("--solver", choices=("EIGEN", "CHOLMOD"), default="EIGEN")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--generator")
    parser.add_argument("--architecture", default=None)
    parser.add_argument("--toolchain-file")
    parser.add_argument("--parallel", type=int, default=max(1, min(4, os.cpu_count() or 2)))
    parser.add_argument("--native-cpu", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.parallel <= 64:
        parser.error("--parallel must be between 1 and 64")
    build_dir = (root / args.build_dir).resolve()
    pybind_dir = subprocess.check_output(
        [args.python, "-m", "pybind11", "--cmakedir"], text=True
    ).strip()
    configure = [
        "cmake", "-S", str(root), "-B", str(build_dir),
        f"-DLINEAR_SOLVER={args.solver}",
        f"-DPython3_EXECUTABLE={Path(args.python).resolve()}",
        f"-DPYTHON_EXECUTABLE={Path(args.python).resolve()}",
        f"-Dpybind11_DIR={pybind_dir}",
        f"-DGARMENTFIT_NATIVE_CPU={'ON' if args.native_cpu else 'OFF'}",
        f"-DCMAKE_BUILD_TYPE={args.config}",
    ]
    if args.generator:
        configure += ["-G", args.generator]
    if args.architecture:
        configure += ["-A", args.architecture]
    if args.toolchain_file:
        configure += [f"-DCMAKE_TOOLCHAIN_FILE={Path(args.toolchain_file).resolve()}"]
    run(configure)
    run(["cmake", "--build", str(build_dir), "--config", args.config,
         "--target", "JGSL", "--parallel", str(args.parallel)])
    modules = list(build_dir.rglob("JGSL*.pyd")) + list(build_dir.rglob("JGSL*.so"))
    if not modules:
        raise RuntimeError("CMake succeeded but no JGSL Python extension was produced")
    print("JGSL module:", modules[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
