import argparse
import amulet
import os
import sys
import time
from collections import Counter

# --- Constants ---
DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

NATURAL_BLOCKS = {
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

# --- Argument Parsing ---
def parse_arguments():
    parser = argparse.ArgumentParser(description="Identify prunable chunks in a Minecraft Bedrock world.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--only-overworld", action="store_true")
    parser.add_argument("--only-nether", action="store_true")
    parser.add_argument("--only-end", action="store_true")
    parser.add_argument("--max-chunks", type=int, default=None, help="Maximum number of chunks to scan")
    return parser.parse_args()

# --- Dimension Filtering ---
def get_selected_dimensions(args):
    selected = []
    if args.only_overworld:
        selected.append("minecraft:overworld")
    if args.only_nether:
        selected.append("minecraft:the_nether")
    if args.only_end:
        selected.append("minecraft:the_end")
    return selected if selected else list(DIMENSIONS.keys())

# --- World Loader ---
def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)

# --- Append Result to File ---
def append_chunk_to_file(filename, chunk_entry, is_not_pruneable=False):
    with open(filename, "a") as f:
        if is_not_pruneable:
            dim_id, cx, cz, reasons = chunk_entry
            reason_str = "; ".join(f"{block}:{count}" for block, count in sorted(reasons.items(), key=lambda x: -x[1]))
            f.write(f"{dim_id},{cx},{cz} -> {reason_str}\n")
        else:
            dim_id, cx, cz = chunk_entry
            f.write(f"{dim_id},{cx},{cz}\n")

# --- Chunk Scanner ---
def find_prunable_chunks(level, selected_dimensions, max_chunks=None):
    scanned = 0
    prunable_count = 0
    not_prunable_count = 0

    open("prunable.txt", "w").close()
    open("not_prunable.txt", "w").close()

    print(f"\n🧹 Scanning for prunable chunks... (limit: {max_chunks if max_chunks else 'none'})")

    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        try:
            chunk_coords = list(level.all_chunk_coords(dim_id))
        except Exception as e:
            print(f"{name}: ⚠️ Could not list chunks ({e})")
            continue

        for cx, cz in chunk_coords:
            if max_chunks is not None and scanned >= max_chunks:
                print(f"🔒 Reached scan limit: {max_chunks} chunks.")
                print(f"🟢 Prunable: {prunable_count} | ❌ Not prunable: {not_prunable_count}")
                return

            scanned += 1
            try:
                chunk = level.get_chunk(cx, cz, dim_id)
                blocks = chunk.blocks
                palette = chunk.block_palette
                height = blocks.shape[0]
                block_counter = Counter()

                for y in range(height):
                    for x in range(16):
                        for z in range(16):
                            block_index = blocks[x, y, z]
                            block = palette[block_index]
                            full_name = f"{block.namespace}:{block.base_name}"
                            block_counter[full_name] += 1

                non_natural_blocks = {
                    block: count for block, count in block_counter.items()
                    if block not in NATURAL_BLOCKS
                }

                if not non_natural_blocks:
                    append_chunk_to_file("prunable.txt", (dim_id, cx, cz))
                    prunable_count += 1
                else:
                    append_chunk_to_file("not_prunable.txt", (dim_id, cx, cz, non_natural_blocks), is_not_pruneable=True)
                    not_prunable_count += 1

                if scanned % 50 == 0:
                    print(f"🔄 Scanned: {scanned} | 🟢 Prunable: {prunable_count} | ❌ Not prunable: {not_prunable_count}")

            except Exception as e:
                print(f"{name} ({cx}, {cz}): ⚠️ Skipping chunk ({e})")

    print(f"\n✅ Finished scanning {scanned} chunks.")
    print(f"🟢 Total prunable: {prunable_count}")
    print(f"❌ Total not prunable: {not_prunable_count}")
    print("📄 Results saved to: prunable.txt and not_prunable.txt")

# --- Main ---
def main():
    args = parse_arguments()
    start_time = time.time()

    level = load_world(args.world_path)
    selected_dimensions = get_selected_dimensions(args)

    find_prunable_chunks(level, selected_dimensions, max_chunks=args.max_chunks)

    level.close()
    elapsed = time.time() - start_time
    print(f"\n✅ Done scanning.")
    print(f"⏱️ Time elapsed: {elapsed:.2f} seconds")
    print("📄 Results saved to: prunable.txt and not_prunable.txt")

if __name__ == "__main__":
    main()
