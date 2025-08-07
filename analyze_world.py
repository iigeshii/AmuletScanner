import argparse
import amulet
import os
import sys
import time

DIMENSIONS = {
    "overworld": "minecraft:overworld",
    "nether": "minecraft:the_nether",
    "end": "minecraft:the_end"
}

def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze chunk coordinates for a specific dimension.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--output_dir", help="Optional output directory (not used currently)", default=None)

    dim_group = parser.add_mutually_exclusive_group()
    dim_group.add_argument("--overworld", action="store_true", help="Process Overworld dimension (default)")
    dim_group.add_argument("--nether", action="store_true", help="Process Nether dimension")
    dim_group.add_argument("--end", action="store_true", help="Process End dimension")

    return parser.parse_args()

def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)

def get_chunk_coords(level, dim_id):
    try:
        if dim_id not in level.dimensions:
            print(f"⚠️ Dimension {dim_id} not found in world.")
            return []
        return list(level.all_chunk_coords(dim_id))
    except Exception as e:
        print(f"❌ Error while retrieving chunk coordinates: {e}")
        return []

def main():
    args = parse_arguments()
    start_time = time.time()

    # Determine selected dimension
    if args.nether:
        dim_key = "nether"
    elif args.end:
        dim_key = "end"
    else:
        dim_key = "overworld"

    dim_id = DIMENSIONS[dim_key]
    display_name = dim_key.capitalize()

    level = load_world(args.world_path)
    print(f"📦 Loaded world. Available dimensions: {level.dimensions}")
    print(f"🔍 Processing dimension: {display_name}")

    chunk_coords = get_chunk_coords(level, dim_id)
    print(f"🧱 Found {len(chunk_coords)} chunks in {display_name}.")

    level.close()
    elapsed = time.time() - start_time
    print(f"✅ Done. ⏱️ Elapsed: {elapsed:.2f} seconds")

    return chunk_coords  # You can use this later

if __name__ == "__main__":
    main()
