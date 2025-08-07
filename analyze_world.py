import argparse
import amulet
import os
import sys
import time
import math

DIMENSIONS = {
    "overworld": "minecraft:overworld",
    "nether": "minecraft:the_nether",
    "end": "minecraft:the_end"
}

def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze chunk coordinates for a specific dimension.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")

    dim_group = parser.add_mutually_exclusive_group()
    dim_group.add_argument("--overworld", action="store_true", help="Process Overworld dimension (default)")
    dim_group.add_argument("--nether", action="store_true", help="Process Nether dimension")
    dim_group.add_argument("--end", action="store_true", help="Process End dimension")

    center_group = parser.add_mutually_exclusive_group()
    center_group.add_argument("--center-chunk", nargs=2, type=int, metavar=('CHUNK_X', 'CHUNK_Z'),
                              help="Center point in chunk coordinates")
    center_group.add_argument("--center-coords", nargs=2, type=int, metavar=('BLOCK_X', 'BLOCK_Z'),
                              help="Center point in block coordinates (will be converted to chunk coordinates)")

    parser.add_argument("--closest", action="store_true", help="Sort chunks from closest to farthest (default is farthest)")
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

def compute_distance_sq(chunk, center_chunk):
    dx = chunk[0] - center_chunk[0]
    dz = chunk[1] - center_chunk[1]
    return dx * dx + dz * dz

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

    # Determine center chunk
    if args.center_chunk:
        center_chunk = tuple(args.center_chunk)
    elif args.center_coords:
        center_chunk = (args.center_coords[0] // 16, args.center_coords[1] // 16)
    else:
        center_chunk = (0, 0)

    level = load_world(args.world_path)
    print(f"📦 Loaded world. Available dimensions: {level.dimensions}")
    print(f"🔍 Processing dimension: {display_name}")
    print(f"🎯 Center chunk: {center_chunk}")

    chunk_coords = get_chunk_coords(level, dim_id)

    # Sort by distance to center
    chunk_coords.sort(
        key=lambda c: compute_distance_sq(c, center_chunk),
        reverse=not args.closest  # Default is farthest first
    )

    print(f"🧱 Found {len(chunk_coords)} chunks in {display_name}.")
    if chunk_coords:
        print(f"🔢 First 5 chunks (sorted): {chunk_coords[:5]}")

    level.close()
    elapsed = time.time() - start_time
    print(f"✅ Done. ⏱️ Elapsed: {elapsed:.2f} seconds")

    return chunk_coords

if __name__ == "__main__":
    main()
