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

# --- NATURAL BLOCK WHITELIST ---
NATURAL_BLOCKS = {
    # Core terrain
    "universal_minecraft:stone", "universal_minecraft:deepslate",
    "universal_minecraft:granite", "universal_minecraft:andesite", "universal_minecraft:diorite",
    "universal_minecraft:gravel", "universal_minecraft:dirt", "universal_minecraft:air",
    "universal_minecraft:cave_air", "universal_minecraft:water", "universal_minecraft:lava",

    # Lush cave
    "universal_minecraft:moss_block", "universal_minecraft:clay", "universal_minecraft:vine",
    "universal_minecraft:cave_vines", "universal_minecraft:cave_vines_plant", "universal_minecraft:azalea",
    "universal_minecraft:flowering_azalea", "universal_minecraft:plant", "universal_minecraft:double_plant",
    "universal_minecraft:small_dripleaf", "universal_minecraft:big_dripleaf", "universal_minecraft:moss_carpet",

    # Dripstone
    "universal_minecraft:dripstone_block", "universal_minecraft:pointed_dripstone", "universal_minecraft:glow_lichen",

    # Underwater
    "universal_minecraft:bubble_column", "universal_minecraft:magma_block", "universal_minecraft:smooth_basalt",
    "universal_minecraft:tuff", "universal_minecraft:infested_block", "universal_minecraft:infested_deepslate",

    # Ores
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
    parser = argparse.ArgumentParser(description="Analyze chunks in a Minecraft Bedrock world using Amulet.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--only-overworld", action="store_true")
    parser.add_argument("--only-nether", action="store_true")
    parser.add_argument("--only-end", action="store_true")
    parser.add_argument("--details", type=str)
    parser.add_argument("--show-all-chunks", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--find-prunable-chunks", type=str)
    parser.add_argument("--search", nargs="+", help="Search for specific items recursively in containers")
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

# --- Load World ---
def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)

# --- Flush Helpers ---
def flush_to_file(filename, chunk_data, is_not_pruneable=False):
    with open(filename, "a") as f:
        for entry in chunk_data:
            if is_not_pruneable:
                dim_id, cx, cz, reasons = entry
                reason_str = "; ".join(f"{block}:{count}" for block, count in sorted(reasons.items(), key=lambda x: -x[1]))
                f.write(f"{dim_id},{cx},{cz} -> {reason_str}\n")
            else:
                dim_id, cx, cz = entry
                f.write(f"{dim_id},{cx},{cz}\n")

# --- Recursive Item Search ---
def search_in_inventory(tag, target_items, path="root"):
    if not hasattr(tag, "get") or "Items" not in tag:
        return None
    for item in tag["Items"]:
        if not hasattr(item, "get"):
            continue
        item_id = item.get("Name", "")
        if item_id in target_items:
            return f"{item_id} in {path}"
        if "tag" in item and "BlockEntityTag" in item["tag"]:
            nested_tag = item["tag"]["BlockEntityTag"]
            nested_path = f"{path}/{item_id}"
            result = search_in_inventory(nested_tag, target_items, nested_path)
            if result:
                return result
    return None

# --- Prunable Chunk Scanner (with search) ---
def find_prunable_chunks(level, selected_dimensions, base_output_name, limit=None, target_items=None):
    flush_interval = 100
    pruneable_chunks = []
    not_pruneable_chunks = []
    scanned = 0

    base = os.path.splitext(base_output_name)[0]
    prune_file = f"{base}_prunable.txt"
    not_file = f"{base}_not_prunable.txt"
    open(prune_file, "w").close()
    open(not_file, "w").close()

    print(f"\n🧹 Scanning for prunable chunks... (max chunks to scan = {limit if limit else 'no limit'})")

    for dim_id in selected_dimensions:
        name = DIMENSIONS.get(dim_id, dim_id)
        try:
            chunk_coords = list(level.all_chunk_coords(dim_id))
        except Exception as e:
            print(f"{name}: ⚠️ Could not list chunks ({e})")
            continue

        for cx, cz in chunk_coords:
            if limit is not None and scanned >= limit:
                print(f"🔒 Scan limit reached: {limit} total chunks processed.")
                break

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

                item_found = None
                if target_items:
                    for (x, y, z), entity in chunk.block_entities.items():
                        result = search_in_inventory(entity, target_items)
                        if result:
                            print(f"📦 Found {result} in {name} at chunk ({cx},{cz}) block ({x},{y},{z})")
                            item_found = result

                if not non_natural_blocks and not item_found:
                    pruneable_chunks.append((dim_id, cx, cz))
                else:
                    not_pruneable_chunks.append((dim_id, cx, cz, non_natural_blocks))

                if scanned % 50 == 0:
                    print(f"🔄 Scanned: {scanned} | 🟢 Prunable: {len(pruneable_chunks)} | ❌ Not prunable: {len(not_pruneable_chunks)}")

                if scanned % flush_interval == 0:
                    flush_to_file(prune_file, pruneable_chunks)
                    flush_to_file(not_file, not_pruneable_chunks, is_not_pruneable=True)
                    pruneable_chunks.clear()
                    not_pruneable_chunks.clear()

            except Exception as e:
                print(f"{name} ({cx}, {cz}): ⚠️ Could not analyze ({e})")

        if limit is not None and scanned >= limit:
            break

    flush_to_file(prune_file, pruneable_chunks)
    flush_to_file(not_file, not_pruneable_chunks, is_not_pruneable=True)
    print(f"\n✅ Finished scan of {scanned} chunks.")
    print(f"🟢 Appended prunable chunks to: {prune_file}")
    print(f"❌ Appended non-prunable chunks to: {not_file}")

# --- Main ---
def main():
    args = parse_arguments()
    start_time = time.time()

    level = load_world(args.world_path)
    print("Available dimensions:", level.dimensions)
    selected_dimensions = get_selected_dimensions(args)

    if args.find_prunable_chunks:
        find_prunable_chunks(level, selected_dimensions, args.find_prunable_chunks, limit=args.limit, target_items=set(args.search) if args.search else None)

    level.close()
    elapsed = time.time() - start_time
    print(f"\n✅ Done.")
    print(f"⏱️ Time elapsed: {elapsed:.2f} seconds")

if __name__ == "__main__":
    main()
