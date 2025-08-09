import argparse
import amulet
import os
import sys
import time
import shutil
from collections import Counter
import logging
import math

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
    "universal_minecraft:big_dripleaf_stem",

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
    "universal_minecraft:emerald_ore", "universal_minecraft:obsidian",

    # --- Geode features ---
    "universal_minecraft:amethyst_block", "universal_minecraft:budding_amethyst",
    "universal_minecraft:medium_amethyst_bud",
    "universal_minecraft:amethyst_cluster",
    "universal_minecraft:large_amethyst_bud",
    "universal_minecraft:small_amethyst_bud",

    # --- Fallback/general vegetation ---
    "universal_minecraft:plant", "universal_minecraft:double_plant",
    "universal_minecraft:leaves", "universal_minecraft:log",

    # --- Ocean ---
    "universal_minecraft:sand",
    "universal_minecraft:seagrass",
    "universal_minecraft:tall_seagrass",
    "universal_minecraft:kelp",
    "universal_minecraft:kelp_plant",
    "universal_minecraft:bamboo",
    "universal_minecraft:fire",
    "universal_minecraft:podzol",
    "universal_minecraft:cocoa",
    "universal_minecraft:melon",
    "universal_minecraft:sugar_cane",
    "universal_minecraft:cobblestone",
    "universal_minecraft:mossy_cobblestone"

    "universal_minecraft:dark_prismarine",
    "universal_minecraft:prismarine",
    "universal_minecraft:prismarine_bricks",
    "universal_minecraft:sea_lantern",

    "raw_iron_block"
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
    parser.add_argument("-dp", "--debug-pruneable", action="store_true",
                        help="Show block info for the first pruneable chunk and pause")

    parser.add_argument("-dnp", "--debug-nonpruneable", action="store_true",
                        help="Show block info for the first non-pruneable chunk and pause")
    return parser.parse_args()

def get_center(args):
    if args.center_chunk:
        return tuple(args.center_chunk)
    elif args.center_coords:
        return (args.center_coords[0] // 16, args.center_coords[1] // 16)
    else:
        return (0, 0)

def main():

    # Suppress WARNING and lower messages from all modules
    logging.getLogger().setLevel(logging.ERROR)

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
    print(f"🧱 Found {len(chunk_coords)} chunks in {DIMENSIONS[dim_id]}")
    chunk_coords.sort(key=lambda c: (c[0] - center[0])**2 + (c[1] - center[1])**2, reverse=sort_reverse)
    limited = chunk_coords[:args.limit]
    print(f"🔍 Processing {len(limited)} chunk(s)...")
    
    scan_chunks(level, dim_id, limited, args)

    elapsed = time.time() - start_time
    print(f"\n✅ Elapsed time: {elapsed:.2f} seconds")


def scan_chunks(level, dim_id, chunk_coords, args):

    prunable_count = 0
    nonprunable_count = 0
    processed_count = 0
    total_chunks = len(chunk_coords)

    prunable_chunks = []

    for cx, cz in chunk_coords:

        chunk = level.get_chunk(cx, cz, dimension=dim_id)
        blocks = chunk.blocks
        palette = chunk.block_palette
        height = blocks.shape[0]

        prune_blocks = set()
        no_prune_blocks = set()

        for y in range(-64, 320):  # covers plenty above/below build limits
            for x in range(16):
                for z in range(16):
                    idx = blocks[x, y, z]
                    block = palette[idx]
                    full_name = f"{block.namespace}:{block.base_name}"
                    if full_name in OVERWORLD_NATURAL_BLOCKS:
                        prune_blocks.add(full_name)
                    else:
                        no_prune_blocks.add(full_name)


        # Scan all the entities in the chunk
        for (bx, by, bz), block_entity in chunk.block_entities.items():
            block_type = block_entity.base_name
            ns = block_entity.namespace
            full_name = f"{ns}:{block_type}"

            if full_name in OVERWORLD_NATURAL_BLOCKS:
                prune_blocks.add(full_name)
            else:
                no_prune_blocks.add(full_name)


        #decide if it's pruneable
        is_chunk_prunable = len(no_prune_blocks) == 0
        bx, bz = cx * 16, cz * 16

        if is_chunk_prunable:
            prunable_count += 1
            prunable_chunks.append((cx, cz))
            if args.debug_pruneable:
                print(f"🟢 DEBUG: Pruneable Chunk at ({cx}, {cz}) | Blocks ({bx}, {bz})")
                for name in sorted(prune_blocks):
                    print(f"  ✅ {name}")
                input("⏸️ Press Enter to continue scanning...")
        else:
            nonprunable_count += 1
            if args.debug_nonpruneable:
                print(f"❌ DEBUG: Non-Pruneable Chunk #{nonprunable_count} at ({cx}, {cz}) | Blocks ({bx}, {bz})")
                for name in sorted(prune_blocks):
                    print(f"  ✅ {name}")
                for name in sorted(no_prune_blocks):
                    print(f"  ❌ {name}")
                print(chunk.blocks)
                input("⏸️ Press Enter to continue to next chunk...")


        # ✅ Progress tracking
        processed_count += 1
        if processed_count % 100 == 0 or processed_count == total_chunks:
            percent = (processed_count / total_chunks) * 100
            print(f"🔄 Scanned: {processed_count:,} / {total_chunks:,} ({percent:.1f}%) | "
                f"🟢 Prunable: {prunable_count:,} | ❌ Non-Prunable: {nonprunable_count:,}")

    # ✅ After scanning, ask if we should prune
    print("\n📊 Scan complete!")
    print(f"🟢 Found {prunable_count:,} prunable chunks.")
    choice = input("❓ Do you want to remove prunable chunks and save the world? (y/n): ").strip().lower()

    if choice == "y":
        for cx, cz in prunable_chunks:
            try:
                level.delete_chunk(cx, cz, dimension=dim_id)
            except Exception as e:
                print(f"⚠️ Could not delete chunk ({cx}, {cz}): {e}")

        # Save world after deletion
        try:
            level.save()
            print("💾 World saved with prunable chunks removed.")
        except Exception as e:
            print(f"❌ Error saving world: {e}")
    else:
        print("🚫 No chunks were removed.")

# # supposedly faster.. but not worky?

# # Works if your Amulet build exposes numpy_array()
# if hasattr(blocks, "numpy_array"):
#     arr = blocks.numpy_array()
#     used_indexes = set(arr.flatten())
# else:
#     # Some builds store it as _blocks (numpy ndarray)
#     arr = getattr(blocks, "_blocks", None)
#     if arr is not None:
#         used_indexes = set(arr.flatten())
#     else:
#         raise RuntimeError("Cannot access raw block index array for this Amulet version")


if __name__ == "__main__":
    main()