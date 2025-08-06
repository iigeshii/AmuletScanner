import os
import sys
import json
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
    "universal_minecraft:small_dripleaf", "universal_minecraft:big_dripleaf"
}

# --- Dimension Map (Display name to internal ID) ---
DIM_ID_MAP = {
    "Overworld": "minecraft:overworld",
    "Nether": "minecraft:the_nether",
    "The End": "minecraft:the_end"
}


def find_pruneable_chunks(chunk_json_path):
    # Load the chunk JSON file
    with open(chunk_json_path, "r") as f:
        chunk_data = json.load(f)

    # Extract info
    world_path = chunk_data.get("source_world_path")
    display_dim = chunk_data.get("dimension")
    chunk_coords = chunk_data.get("chunks", [])

    if not world_path or not os.path.exists(world_path):
        print(f"❌ Error: Invalid or missing 'source_world_path' in JSON.")
        sys.exit(1)

    if display_dim not in DIM_ID_MAP:
        print(f"❌ Unknown dimension name: {display_dim}")
        sys.exit(1)

    dimension_id = DIM_ID_MAP[display_dim]
    print(f"📦 Loading world: {world_path}")
    print(f"🧭 Dimension: {dimension_id} ({len(chunk_coords)} chunks)")

    # Load the world
    level = amulet.load_level(world_path)
    if dimension_id not in level.dimensions:
        print(f"❌ Dimension {dimension_id} not present in world.")
        sys.exit(1)

    pruneable = []

    for cx, cz in chunk_coords:
        try:
            chunk = level.get_chunk(cx, cz, dimension_id)
            block_array = chunk.blocks[dimension_id]
            palette = chunk.block_palette

            used_block_ids = set(block_array.ravel())
            used_block_names = set(palette[i].namespaced_name for i in used_block_ids)

            if used_block_names.issubset(NATURAL_BLOCKS):
                pruneable.append([cx, cz])

        except Exception as e:
            print(f"⚠️ Skipping chunk ({cx}, {cz}): {e}")

    # Output path (same folder, _pruneable.json suffix)
    output_path = os.path.splitext(chunk_json_path)[0] + "_pruneable.json"
    with open(output_path, "w") as f:
        json.dump(pruneable, f, indent=2)

    print(f"\n✅ Found {len(pruneable)} pruneable chunks.")
    print(f"📄 Saved to {output_path}")


# --- Entry Point ---
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python find_pruneable_chunks.py <chunk_json_path>")
        sys.exit(1)

    chunk_json_path = sys.argv[1]
    if not os.path.isfile(chunk_json_path):
        print(f"❌ File not found: {chunk_json_path}")
        sys.exit(1)

    find_pruneable_chunks(chunk_json_path)
