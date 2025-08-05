import argparse
import json
import os
import sys
import amulet
from collections import defaultdict

# --- NATURAL BLOCK WHITELIST ---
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

# Maps human-readable dimension names to internal IDs
DIMENSION_IDS = {
    "Overworld": "minecraft:overworld",
    "Nether": "minecraft:the_nether",
    "End": "minecraft:the_end"
}

# --- Argument Parser ---
def parse_args():
    parser = argparse.ArgumentParser(description="Get block positions from Minecraft chunks.")
    parser.add_argument("dimension_json", help="Path to the dimension JSON file (e.g. overworld.json)")
    parser.add_argument("--limit", type=int, help="Limit number of chunks to process")
    parser.add_argument("--area", nargs=4, type=int, metavar=("x1", "z1", "x2", "z2"),
                        help="Only process chunks within this area (inclusive)")
    parser.add_argument("--chunk", nargs="+", type=int, metavar=("x", "z"),
                        help="List of specific chunk coordinates: x z x z ...")
    parser.add_argument("--all", action="store_true", help="Include natural blocks too")
    return parser.parse_args()

# --- Area Filter ---
def is_chunk_in_area(cx, cz, x1, z1, x2, z2):
    return x1 <= cx <= x2 and z1 <= cz <= z2

# --- Chunk Pair Parser ---
def parse_chunk_pairs(flat_list):
    if len(flat_list) % 2 != 0:
        raise ValueError("Chunk coordinates must be pairs of x and z values.")
    return [(flat_list[i], flat_list[i + 1]) for i in range(0, len(flat_list), 2)]

# --- Main ---
def main():
    args = parse_args()

    # Load input JSON
    with open(args.dimension_json, "r") as f:
        data = json.load(f)

    dimension_name = data["dimension"]
    dim_id = DIMENSION_IDS.get(dimension_name, dimension_name.lower().replace(" ", "_"))
    source_world_path = data["source_world_path"]
    chunks = data["chunks"]

    # Override with explicit --chunk
    if args.chunk:
        try:
            chunks = parse_chunk_pairs(args.chunk)
        except ValueError as e:
            print(f"❌ Error: {e}")
            sys.exit(1)

    # Apply area filter if specified
    elif args.area:
        x1, z1, x2, z2 = args.area
        chunks = [c for c in chunks if is_chunk_in_area(c[0], c[1], x1, z1, x2, z2)]

    # Apply limit if set
    if args.limit and not args.chunk:
        chunks = chunks[:args.limit]

    if not chunks:
        print("❌ No chunks to process after filtering.")
        sys.exit(0)

    print(f"🔍 Loading world from: {source_world_path}")
    level = amulet.load_level(source_world_path)

    result = defaultdict(list)
    total = len(chunks)

    for i, (cx, cz) in enumerate(chunks, 1):
        try:
            chunk = level.get_chunk(cx, cz, dimension=dim_id)
            blocks = chunk.blocks
            palette = chunk.block_palette
            height = blocks.shape[0]

            # Scan block palette
            for y in range(height):
                for x in range(16):
                    for z in range(16):
                        index = blocks[x, y, z]
                        block = palette[index]
                        full_name = f"{block.namespace}:{block.base_name}"

                        if not args.all and full_name in NATURAL_BLOCKS:
                            continue

                        world_x = cx * 16 + x
                        world_z = cz * 16 + z
                        result[full_name].append([world_x, y, world_z])

            # Scan block entities (e.g. placed chests)
            for (bx, by, bz), block_entity in chunk.block_entities.items():
                block_type = block_entity.base_name
                ns = block_entity.namespace
                full_name = f"{ns}:{block_type}"

                if not args.all and full_name in NATURAL_BLOCKS:
                    continue

                # FIX: Calculate world coordinates properly
                if 0 <= bx < 16 and 0 <= bz < 16:
                    world_x = cx * 16 + bx
                    world_z = cz * 16 + bz
                else:
                    # Already in world coordinates (rare, but possible in Amulet)
                    world_x = bx
                    world_z = bz

                # Optional debug print:
                # print(f"🧪 {full_name} at chunk ({cx},{cz}) local ({bx},{by},{bz}) → world ({world_x},{by},{world_z})")

                result[full_name].append([world_x, by, world_z])

            if i % 25 == 0 or i == total:
                print(f"⏳ Processed {i}/{total} chunks")

        except Exception as e:
            print(f"⚠️ Skipping chunk ({cx}, {cz}): {e}")

    level.close()

    output_file = f"{dimension_name.lower()}_blocks.json"
    with open(output_file, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\n✅ Done. Wrote block data to: {output_file}")

if __name__ == "__main__":
    main()
