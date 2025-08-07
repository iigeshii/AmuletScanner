import argparse
import amulet
import os
import sys
import time
from collections import Counter

DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

OVERWORLD_NATURAL_BLOCKS = {
    "universal_minecraft:stone", "universal_minecraft:deepslate",
    "universal_minecraft:granite", "universal_minecraft:andesite", "universal_minecraft:diorite",
    "universal_minecraft:gravel", "universal_minecraft:dirt", "universal_minecraft:air",
    "universal_minecraft:cave_air", "universal_minecraft:water", "universal_minecraft:lava",
    "universal_minecraft:moss_block", "universal_minecraft:clay", "universal_minecraft:vine",
    "universal_minecraft:cave_vines", "universal_minecraft:cave_vines_plant", "universal_minecraft:azalea",
    "universal_minecraft:flowering_azalea", "universal_minecraft:plant", "universal_minecraft:double_plant",
    "universal_minecraft:small_dripleaf", "universal_minecraft:big_dripleaf", "universal_minecraft:moss_carpet",
    "universal_minecraft:dripstone_block", "universal_minecraft:pointed_dripstone", "universal_minecraft:glow_lichen",
    "universal_minecraft:bubble_column", "universal_minecraft:magma_block", "universal_minecraft:smooth_basalt",
    "universal_minecraft:tuff", "universal_minecraft:infested_block", "universal_minecraft:infested_deepslate",
    "universal_minecraft:coal_ore", "universal_minecraft:deepslate_coal_ore",
    "universal_minecraft:iron_ore", "universal_minecraft:deepslate_iron_ore",
    "universal_minecraft:copper_ore", "universal_minecraft:deepslate_copper_ore",
    "universal_minecraft:gold_ore", "universal_minecraft:deepslate_gold_ore",
    "universal_minecraft:redstone_ore", "universal_minecraft:deepslate_redstone_ore",
    "universal_minecraft:lapis_ore", "universal_minecraft:deepslate_lapis_ore",
    "universal_minecraft:diamond_ore", "universal_minecraft:deepslate_diamond_ore",
    "universal_minecraft:emerald_ore"
}

def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze chunk coordinates and pruneability.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--center-chunk", nargs=2, type=int, metavar=("X", "Z"), help="Chunk coordinates to center sorting")
    group.add_argument("--center-coords", nargs=2, type=int, metavar=("X", "Z"), help="World block coordinates to center sorting")
    parser.add_argument("--farthest", action="store_true", help="Sort chunks from farthest to closest")
    parser.add_argument("--closest", action="store_true", help="Sort chunks from closest to farthest")
    parser.add_argument("--overworld", action="store_true", help="Only process Overworld dimension (default)")
    parser.add_argument("--nether", action="store_true", help="Only process Nether dimension")
    parser.add_argument("--end", action="store_true", help="Only process End dimension")
    parser.add_argument("--limit", type=int, default=20000, help="Maximum number of chunks to process")
    parser.add_argument("--debug-first-pruneable", action="store_true",
                        help="Stop and show block info for first pruneable chunk")
    parser.add_argument("--debug-first-nonpruneable", action="store_true",
                        help="Stop and show block info for first non-pruneable chunk")
    return parser.parse_args()

def get_center(args):
    if args.center_chunk:
        return tuple(args.center_chunk)
    elif args.center_coords:
        return (args.center_coords[0] // 16, args.center_coords[1] // 16)
    else:
        return (0, 0)

def main():
    args = parse_arguments()
    center = get_center(args)
    sort_reverse = args.farthest or not args.closest
    start_time = time.time()

    if args.nether:
        dim_id = "minecraft:the_nether"
    elif args.end:
        dim_id = "minecraft:the_end"
    else:
        dim_id = "minecraft:overworld"

    debug_mode = "pruneable" if args.debug_first_pruneable else "nonpruneable" if args.debug_first_nonpruneable else None

    level = amulet.load_level(args.world_path)
    if dim_id not in level.dimensions:
        print(f"❌ Dimension {DIMENSIONS[dim_id]} not found in world.")
        return

    print(f"📦 Loaded world. Scanning {DIMENSIONS[dim_id]}...")
    chunk_coords = list(level.all_chunk_coords(dim_id))
    chunk_coords.sort(key=lambda c: (c[0]-center[0])**2 + (c[1]-center[1])**2, reverse=sort_reverse)

    prunable_chunks = []
    not_prunable_chunks = []

    scanned = 0
    for (x, z) in chunk_coords[:args.limit]:
        scanned += 1
        try:
            chunk = level.get_chunk(x, z, dim_id)
            blocks = chunk.blocks
            palette = chunk.block_palette
            height = blocks.shape[0]

            block_counts = Counter()
            is_prunable = True
            first_block_coords = (0, 0, 0)
            reason = None

            for y in range(height):
                for lx in range(16):
                    for lz in range(16):
                        idx = blocks[lx, y, lz]
                        block = palette[idx]
                        full_name = f"{block.namespace}:{block.base_name}"
                        block_counts[full_name] += 1
                        if full_name not in OVERWORLD_NATURAL_BLOCKS:
                            is_prunable = False
                            reason = full_name
                            first_block_coords = (lx, y, lz)
                            break
                    if not is_prunable:
                        break
                if not is_prunable:
                    break

            wx = x * 16 + first_block_coords[0]
            wz = z * 16 + first_block_coords[2]

            if is_prunable:
                prunable_chunks.append((dim_id, x, z))
                if debug_mode == "pruneable":
                    print(f"\n🟢 First pruneable chunk at chunk ({x}, {z}), world coordinates ({wx}, {wz})")
                    for block, count in block_counts.most_common():
                        tag = "✅" if block in OVERWORLD_NATURAL_BLOCKS else "❌"
                        print(f"  {tag} {block}: {count}")
                    break
            else:
                not_prunable_chunks.append((dim_id, x, z, reason))
                if debug_mode == "nonpruneable":
                    print(f"\n❌ First non-pruneable chunk at chunk ({x}, {z}) due to: {reason}, world coordinates ({wx}, {wz})")
                    for block, count in block_counts.most_common():
                        tag = "✅" if block in OVERWORLD_NATURAL_BLOCKS else "❌"
                        print(f"  {tag} {block}: {count}")
                    break

        except Exception as e:
            print(f"⚠️ Skipping chunk ({x}, {z}): {e}")

    print(f"\n🔍 Done. Scanned {scanned} chunks.")
    print(f"🟢 Prunable: {len(prunable_chunks)}")
    print(f"❌ Not prunable: {len(not_prunable_chunks)}")

    if prunable_chunks:
        print("\n🔹 Example prunable chunks:")
        for chunk in prunable_chunks[:5]:
            print("  ", chunk)

    if not_prunable_chunks:
        print("\n🔸 Example non-prunable chunks:")
        for chunk in not_prunable_chunks[:5]:
            print("  ", chunk)

    elapsed = time.time() - start_time
    print(f"\n✅ Elapsed time: {elapsed:.2f} seconds")

if __name__ == "__main__":
    main()
