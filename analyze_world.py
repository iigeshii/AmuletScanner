import argparse
import amulet
import os
import sys
import time
from collections import Counter

# --- Natural block definitions ---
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

DIMENSIONS = {
    "overworld": "minecraft:overworld",
    "nether": "minecraft:the_nether",
    "end": "minecraft:the_end"
}

# --- Argument parsing ---
def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze Minecraft Bedrock chunks for pruning.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--limit", type=int, default=20000, help="Max chunks to process (default: 20000)")

    dim_group = parser.add_mutually_exclusive_group()
    dim_group.add_argument("--overworld", action="store_true", help="Process Overworld (default)")
    dim_group.add_argument("--nether", action="store_true", help="Process Nether")
    dim_group.add_argument("--end", action="store_true", help="Process End")

    center_group = parser.add_mutually_exclusive_group()
    center_group.add_argument("--center-chunk", nargs=2, type=int, metavar=("CHUNK_X", "CHUNK_Z"))
    center_group.add_argument("--center-coords", nargs=2, type=int, metavar=("BLOCK_X", "BLOCK_Z"))

    parser.add_argument("--closest", action="store_true", help="Sort chunks by closest to center (default: farthest)")

    parser.add_argument("--debug-first-pruneable", action="store_true",
                        help="Stop and show block info for first pruneable chunk")
    parser.add_argument("--debug-first-nonpruneable", action="store_true",
                        help="Stop and show block info for first non-pruneable chunk")

    return parser.parse_args()

# --- Load world ---
def load_world(path):
    if not os.path.isdir(path):
        print(f"❌ Error: '{path}' does not exist or is not a directory.")
        sys.exit(1)
    return amulet.load_level(path)

# --- Get chunk coordinates ---
def get_chunk_coords(level, dim_id):
    if dim_id not in level.dimensions:
        print(f"⚠️ Dimension {dim_id} not found in world.")
        return []
    return list(level.all_chunk_coords(dim_id))

# --- Distance from center ---
def compute_distance_sq(chunk, center):
    dx = chunk[0] - center[0]
    dz = chunk[1] - center[1]
    return dx * dx + dz * dz

# --- Scan a chunk ---
def scan_chunk_for_pruning(cx, cz, dim_id, level, NATURAL_BLOCKS, debug_mode=None):
    try:
        chunk = level.get_chunk(cx, cz, dim_id)
        blocks = chunk.blocks
        palette = chunk.block_palette
        height = blocks.shape[0]
        block_counts = Counter()

        for y in range(height):
            for x in range(16):
                for z in range(16):
                    block_index = blocks[x, y, z]
                    block = palette[block_index]

                    if not block or not block.namespace or not block.base_name:
                        block_counts["<untranslatable_block>"] += 1
                        return False, cx, cz, "<untranslatable_block>", block_counts

                    full_name = f"{block.namespace}:{block.base_name}"
                    block_counts[full_name] += 1

                    if debug_mode != "pruneable" and full_name not in NATURAL_BLOCKS:
                        return False, cx, cz, full_name, block_counts

        all_natural = all(block in NATURAL_BLOCKS for block in block_counts)

        if debug_mode == "pruneable" and all_natural:
            return True, cx, cz, None, block_counts

        return all_natural, cx, cz, None if all_natural else "<non-natural>", block_counts

    except Exception as e:
        print(f"⚠️ Skipping chunk ({cx}, {cz}): {e}")
        return False, cx, cz, "<error>", Counter()

# --- Main ---
def main():
    args = parse_arguments()
    start_time = time.time()

    if args.nether:
        dim_key = "nether"
    elif args.end:
        dim_key = "end"
    else:
        dim_key = "overworld"
    dim_id = DIMENSIONS[dim_key]

    if args.center_chunk:
        center = tuple(args.center_chunk)
    elif args.center_coords:
        center = (args.center_coords[0] // 16, args.center_coords[1] // 16)
    else:
        center = (0, 0)

    debug_mode = None
    if args.debug_first_pruneable:
        debug_mode = "pruneable"
    elif args.debug_first_nonpruneable:
        debug_mode = "nonpruneable"

    level = load_world(args.world_path)
    print(f"📦 Loaded world from: {args.world_path}")
    print(f"🌍 Dimension: {dim_key.capitalize()}")
    print(f"🎯 Center chunk: {center}")

    all_chunks = get_chunk_coords(level, dim_id)
    all_chunks.sort(key=lambda c: compute_distance_sq(c, center), reverse=not args.closest)
    selected_chunks = all_chunks[:args.limit]
    print(f"🧱 Processing {len(selected_chunks)} chunks...")

    prunable_chunks = []
    not_prunable_chunks = []

    for i, (cx, cz) in enumerate(selected_chunks, 1):
        is_prunable, x, z, reason, block_counts = scan_chunk_for_pruning(
            cx, cz, dim_id, level, OVERWORLD_NATURAL_BLOCKS, debug_mode
        )

        if is_prunable:
            prunable_chunks.append((dim_id, x, z))
            if debug_mode == "pruneable":
                print(f"\n🟢 First pruneable chunk at ({x}, {z}):")
                for block, count in block_counts.most_common():
                    print(f"  {block}: {count}")
                break
        else:
            not_prunable_chunks.append((dim_id, x, z, reason))
            if debug_mode == "nonpruneable":
                print(f"\n❌ First non-pruneable chunk at ({x}, {z}) due to: {reason}")
                for block, count in block_counts.most_common():
                    print(f"  {block}: {count}")
                break

        if i % 50 == 0:
            total = len(prunable_chunks) + len(not_prunable_chunks)
            p_pct = (len(prunable_chunks) / total * 100) if total else 0
            np_pct = (len(not_prunable_chunks) / total * 100) if total else 0
            print(f"🔄 Scanned: {i} | 🟢 Prunable: {len(prunable_chunks)} ({p_pct:.1f}%) | ❌ Not prunable: {len(not_prunable_chunks)} ({np_pct:.1f}%)")

    level.close()

    print("\n✅ Done.")
    print(f"🟢 Total prunable: {len(prunable_chunks)}")
    print(f"❌ Total not prunable: {len(not_prunable_chunks)}")

    if prunable_chunks:
        print("\n🧪 Sample prunable chunks:")
        for chunk in prunable_chunks[:5]:
            print(f"  {chunk}")
    if not_prunable_chunks:
        print("\n🧪 Sample not prunable chunks (with reason):")
        for chunk in not_prunable_chunks[:5]:
            print(f"  {chunk}")

    elapsed = time.time() - start_time
    print(f"\n⏱️ Elapsed time: {elapsed:.2f} seconds")

if __name__ == "__main__":
    main()
