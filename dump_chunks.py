import argparse
import amulet
import os
import sys
import time
import json

DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

def parse_arguments():
    parser = argparse.ArgumentParser(description="Dump chunk coordinates per dimension in JSON format.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("output_dir", help="Directory to write output JSON files")
    return parser.parse_args()

def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)

def write_dimension_chunk_data(dim_id, display_name, chunk_coords, output_dir, world_path):
    data = {
        "source_world_path": os.path.abspath(world_path),
        "dimension": display_name,
        "chunk_count": len(chunk_coords),
        "chunks": chunk_coords
    }
    file_path = os.path.join(output_dir, f"{display_name.lower()}.json")
    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"📄 Wrote {len(chunk_coords)} chunks to {file_path}")

def main():
    args = parse_arguments()
    start_time = time.time()

    if not os.path.isdir(args.output_dir):
        os.makedirs(args.output_dir)

    level = load_world(args.world_path)
    print("📦 Loaded world. Available dimensions:", level.dimensions)

    for dim_id, display_name in DIMENSIONS.items():
        if dim_id not in level.dimensions:
            print(f"⚠️ Skipping missing dimension: {display_name}")
            continue
        try:
            chunk_coords = list(level.all_chunk_coords(dim_id))
            coords_as_lists = [[x, z] for (x, z) in chunk_coords]
            write_dimension_chunk_data(dim_id, display_name, coords_as_lists, args.output_dir, args.world_path)

        except Exception as e:
            print(f"❌ Error reading {display_name}: {e}")

    level.close()
    elapsed = time.time() - start_time
    print(f"\n✅ Done. ⏱️ Elapsed: {elapsed:.2f} seconds")

if __name__ == "__main__":
    main()
