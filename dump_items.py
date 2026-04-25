
"""
dump_items.py (text-only version)

Dump all block types found in the chunk containing a given world coordinate
and display the results as a simple text histogram sorted from most common to least common.

Example:
    python dump_items.py "C:\Path\To\World" --dimension overworld --x 100 --z -240
"""

from __future__ import annotations

import argparse
from collections import Counter
from typing import Tuple

try:
    import amulet
except Exception as exc:
    amulet = None
    AMULET_IMPORT_ERROR = exc
else:
    AMULET_IMPORT_ERROR = None


DIMENSION_MAP = {
    "overworld": "minecraft:overworld",
    "nether": "minecraft:the_nether",
    "end": "minecraft:the_end",
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Dump all block counts from the chunk containing the given world coordinates."
    )
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument(
        "--dimension",
        choices=("overworld", "nether", "end"),
        required=True,
    )
    parser.add_argument("--x", type=int, required=True)
    parser.add_argument("--z", type=int, required=True)
    parser.add_argument("--y-min", type=int, default=-64)
    parser.add_argument("--y-max", type=int, default=319)
    return parser.parse_args()


def world_to_chunk(x: int, z: int) -> Tuple[int, int]:
    return x // 16, z // 16


def scan_chunk(world_path, dimension_key, x, z, y_min, y_max):
    if amulet is None:
        raise RuntimeError(f"Amulet import failed: {AMULET_IMPORT_ERROR}")

    dim_id = DIMENSION_MAP[dimension_key]
    cx, cz = world_to_chunk(x, z)

    level = amulet.load_level(world_path)
    try:
        chunk = level.get_chunk(cx, cz, dimension=dim_id)
        blocks = chunk.blocks
        palette = chunk.block_palette

        counter = Counter()

        for y in range(y_min, y_max + 1):
            for bx in range(16):
                for bz in range(16):
                    idx = blocks[bx, y, bz]
                    block = palette[idx]
                    name = f"{block.namespace}:{block.base_name}"
                    counter[name] += 1

        return counter, cx, cz
    finally:
        level.close()


def main():
    args = parse_args()

    counter, cx, cz = scan_chunk(
        args.world_path,
        args.dimension,
        args.x,
        args.z,
        args.y_min,
        args.y_max,
    )

    print(f"Chunk: ({cx}, {cz})")
    print("Counts (most → least):")
    print("======================")

    for name, count in counter.most_common():
        print(f"{count}: {name}")


if __name__ == "__main__":
    main()
