#!/usr/bin/env python3
"""Simulates the assembly step by step on the true shapes: collisions along the way, keys reaching the screws, alternative orders. Usage: python3 check_assembly.py"""
import json
import sys

sys.dont_write_bytecode = True
from common import PARTS, temp_dir, export_assembly, in_blender  # noqa: E402

if __name__ == "__main__":
    with temp_dir() as t:
        print("\n".join(in_blender("assembly_mesh.py", export_assembly(t, "0.05"), json.dumps([v[0] for v in PARTS.values()]))))
