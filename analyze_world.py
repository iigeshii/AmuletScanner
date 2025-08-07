import argparse
import amulet
import os
import sys
import time
import shutil
from collections import Counter

DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

OVERWORLD_NATURAL_BLOCKS = {
    # --- Stone types ---
    "universal_minecraft:stone", "universal_minecraft:deepslate",
    "universal_minecraft:granite", "universal_minecraft:andesite", "universal_minecraft:diorite",
    "universal_minecraft:tuff", "universal_minecraft:smooth_basalt", "universal_minecraft:calcite",
    "universal_minecraft:raw_copper_block", "universal_minecraft:bedrock",


    # --- Dirt and gravel ---
    "universal_minecraft:gravel", "universal_minecraft:dirt", "universal_minecraft:clay",
    "universal_minecraft:grass_block",

    # --- Air and fluids ---
    "universal_minecraft:air", "universal_minecraft:cave_air",
    "universal_minecraft:water", "universal_minecraft:lava",
    "universal_minecraft:bubble_column",

    # --- Lush cave vegetation ---
    "universal_minecraft:moss_block", "universal_minecraft:moss_carpet",
    "universal_minecraft:vine", "universal_minecraft:cave_vines", "universal_minecraft:cave_vines_plant",
    "universal_minecraft:azalea", "universal_minecraft:flowering_azalea",
    "universal_minecraft:small_dripleaf", "universal_minecraft:big_dripleaf",
    "universal_minecraft:spore_blossom",

    # --- Glow and dripstone features ---
    "universal_minecraft:glow_lichen",
    "universal_minecraft:dripstone_block", "universal_minecraft:pointed_dripstone",

    # --- Magma and infested blocks ---
    "universal_minecraft:magma_block",
    "universal_minecraft:infested_block", "universal_minecraft:infested_deepslate",

    # --- Ores ---
    "universal_minecraft:coal_ore", "universal_minecraft:deepslate_coal_ore",
    "universal_minecraft:iron_ore", "universal_minecraft:deepslate_iron_ore",
    "universal_minecraft:copper_ore", "universal_minecraft:deepslate_copper_ore",
    "universal_minecraft:gold_ore", "universal_minecraft:deepslate_gold_ore",
    "universal_minecraft:redstone_ore", "universal_minecraft:deepslate_redstone_ore",
    "universal_minecraft:lapis_ore", "universal_minecraft:deepslate_lapis_ore",
    "universal_minecraft:diamond_ore", "universal_minecraft:deepslate_diamond_ore",
    "universal_minecraft:emerald_ore",

    # --- Geode features ---
    "universal_minecraft:amethyst_block", "universal_minecraft:budding_amethyst",
    "universal_minecraft:medium_amethyst_bud",

    # --- Fallback/general vegetation ---
    "universal_minecraft:plant", "universal_minecraft:double_plant",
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

    world_copy_path = args.world_path.rstrip("/\\") + "_pruned"
    if os.path.exists(world_copy_path):
        print(f"🗑️ Deleting old pruned copy at {world_copy_path}")
        shutil.rmtree(world_copy_path)
    print(f"📁 Copying world to {world_copy_path}...")
    shutil.copytree(args.world_path, world_copy_path)

    level = amulet.load_level(world_copy_path)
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
            palette = chunk.block_palette

            found_natural = []
            found_non_natural = []
            for block in palette:
                full_id = f"{block.namespace}:{block.base_name}"
                if full_id in OVERWORLD_NATURAL_BLOCKS:
                    found_natural.append(full_id)
                else:
                    found_non_natural.append(full_id)

            if not found_non_natural:
                prunable_chunks.append((dim_id, x, z))
                print(f"🟢 Prunable chunk at ({x}, {z})")
                if debug_mode == "pruneable":
                    print_debug_blocks(found_natural, found_non_natural)
                    break
            else:
                not_prunable_chunks.append((dim_id, x, z))
                print(f"❌ Non-prunable chunk at ({x}, {z})")
                if debug_mode == "nonpruneable":
                    print_debug_blocks(found_natural, found_non_natural)
                    break

        except Exception as e:
            print(f"⚠️ Skipping chunk ({x}, {z}): {e}")

    elapsed = time.time() - start_time
    print(f"\n✅ Elapsed time: {elapsed:.2f} seconds")

def print_debug_blocks(natural, non_natural):
    print(f"\n🔍 Found natural blocks:")
    for block in sorted(set(natural)):
        print(f"   ✅ {block}")
    print(f"\n🔍 Found non-natural blocks:")
    for block in sorted(set(non_natural)):
        print(f"   ❌ {block}")

def print_palette(palette):
    print(f"\n🔍 Chunk palette contains:")
    for i, block in enumerate(palette):
        print(f"  [{i}] {block.namespace}:{block.base_name} - properties: {block.properties}")

if __name__ == "__main__":
    main()