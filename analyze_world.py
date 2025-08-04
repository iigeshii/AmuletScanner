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
    "universal_minecraft:stone",
    "universal_minecraft:deepslate",
    "universal_minecraft:granite",
    "universal_minecraft:diorite",
    "universal_minecraft:andesite",
    "universal_minecraft:gravel",
    "universal_minecraft:iron_ore",
    "universal_minecraft:copper_ore",
    "universal_minecraft:deepslate_lapis_ore",
    "universal_minecraft:deepslate_iron_ore",
    "universal_minecraft:lapis_ore",
    "universal_minecraft:air",
    "universal_minecraft:cave_air",
    "universal_minecraft:water",
    "universal_minecraft:lava",
    "universal_minecraft:flowing_water",
    "universal_minecraft:flowing_lava",
}


# --- Argument Parsing ---
def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze chunks in a Minecraft Bedrock world using Amulet.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--only-overworld", action="store_true", help="Only analyze the Overworld")
    parser.add_argument("--only-nether", action="store_true", help="Only analyze the Nether")
    parser.add_argument("--only-end", action="store_true", help="Only analyze the End")
    parser.add_argument("--details", type=str, help="Show block details for a specific chunk (format: x,z)")
    parser.add_argument("--show-all-chunks", action="store_true", help="Print all chunk coordinates found")
    parser.add_argument("--limit", type=int, default=None, help="Limit how many chunk coordinates to print per dimension")
    parser.add_argument("--find-prunable-chunks", type=str, help="Write prunable chunks (likely unmodified) to a text file")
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
    if not selected:
        selected = list(DIMENSIONS.keys())
    return selected


# --- Load World ---
def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)


# --- Chunk Counting ---
def count_chunks(level, selected_dimensions):
    print("=== Chunk Counts ===")
    total = 0
    dim_chunks = {}

    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        try:
            chunks = list(level.all_chunk_coords(dim_id))
            count = len(chunks)
            total += count
            dim_chunks[dim_id] = chunks
            print(f"{name}: {count} chunks")
        except Exception as e:
            print(f"{name}: ⚠️ Could not read ({e})")

    return total, dim_chunks


# --- Show Chunk Coordinates ---
def show_chunk_coords(dim_chunks, selected_dimensions, limit=None):
    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        coords = dim_chunks.get(dim_id, [])
        print(f"\n🧭 Chunks in {name}:")
        for i, (x, z) in enumerate(coords):
            if limit is not None and i >= limit:
                print(f"... (limited to {limit})")
                break
            print(f"({x}, {z})")


def show_chunk_details(level, selected_dimensions, chunk_x, chunk_z):
    print(f"\n🔍 Inspecting chunk at ({chunk_x}, {chunk_z})")
    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        try:
            chunk = level.get_chunk(chunk_x, chunk_z, dim_id)
            blocks = chunk.blocks
            palette = chunk.block_palette
            block_counter = Counter()

            height = blocks.shape[0]  # Y dimension

            for y in range(height):
                for x in range(16):
                    for z in range(16):
                        block_index = blocks[x, y, z]
                        block = palette[block_index]
                        full_name = f"{block.namespace}:{block.base_name}"
                        block_counter[full_name] += 1

            print(f"\n📦 Block breakdown for {name} at chunk ({chunk_x}, {chunk_z}):")
            for block_name, count in block_counter.most_common():
                print(f"{block_name}: {count}")

        except Exception as e:
            print(f"{name}: ⚠️ Could not get chunk ({e})")

def find_prunable_chunks(level, selected_dimensions, base_output_name, limit=None):
    pruneable_chunks = []
    not_pruneable_chunks = []

    print(f"\n🧹 Scanning for prunable chunks... (limit = {limit if limit else 'no limit'})")

    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        try:
            chunk_coords = list(level.all_chunk_coords(dim_id))
        except Exception as e:
            print(f"{name}: ⚠️ Could not list chunks ({e})")
            continue

        for cx, cz in chunk_coords:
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
                    block: count
                    for block, count in block_counter.items()
                    if block not in NATURAL_BLOCKS
                }

                if not non_natural_blocks:
                    pruneable_chunks.append((dim_id, cx, cz))
                    if limit is not None and len(pruneable_chunks) >= limit:
                        print(f"🔒 Limit reached: {limit} prunable chunks found.")
                        break
                else:
                    not_pruneable_chunks.append((dim_id, cx, cz, non_natural_blocks))
            except Exception as e:
                print(f"{name} ({cx}, {cz}): ⚠️ Could not analyze ({e})")

        if limit is not None and len(pruneable_chunks) >= limit:
            break

    # Write output files
    base = os.path.splitext(base_output_name)[0]
    prune_file = f"{base}_prunable.txt"
    not_file = f"{base}_not_prunable.txt"

    with open(prune_file, "w") as f:
        for dim_id, cx, cz in pruneable_chunks:
            f.write(f"{dim_id},{cx},{cz}\n")

    with open(not_file, "w") as f:
        for dim_id, cx, cz, reasons in not_pruneable_chunks:
            reason_str = "; ".join(f"{block}:{count}" for block, count in reasons.items())
            f.write(f"{dim_id},{cx},{cz} -> {reason_str}\n")

    print(f"\n✅ {len(pruneable_chunks)} prunable chunks saved to: {prune_file}")
    print(f"📄 {len(not_pruneable_chunks)} non-prunable chunks saved to: {not_file}")

# --- Main ---
def main():
    args = parse_arguments()
    start_time = time.time()

    level = load_world(args.world_path)
    print("Available dimensions:", level.dimensions)

    selected_dimensions = get_selected_dimensions(args)
    total_chunks, dim_chunks = count_chunks(level, selected_dimensions)

    if args.show_all_chunks:
        show_chunk_coords(dim_chunks, selected_dimensions, args.limit)

    if args.details:
        try:
            chunk_x, chunk_z = map(int, args.details.split(","))
        except ValueError:
            print("❌ Invalid format for --details. Use format: x,z (e.g. --details 5,-7)")
            sys.exit(1)
        show_chunk_details(level, selected_dimensions, chunk_x, chunk_z)

    if args.find_prunable_chunks:
        find_prunable_chunks(level, selected_dimensions, args.find_prunable_chunks, args.limit)

    level.close()
    elapsed = time.time() - start_time
    print(f"\n✅ Done.")
    print(f"⏱️ Time elapsed: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
