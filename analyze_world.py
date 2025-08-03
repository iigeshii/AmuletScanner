import argparse
import amulet
import os
import sys
import time

# --- Step 1: Setup argparse ---
parser = argparse.ArgumentParser(description="Analyze chunks in a Minecraft Bedrock world using Amulet.")
parser.add_argument("world_path", help="Path to the Bedrock world folder")
args = parser.parse_args()
world_path = args.world_path

# --- Step 2: Validate path ---
if not os.path.exists(world_path):
    print(f"❌ Error: The path '{world_path}' does not exist.")
    sys.exit(1)

# --- Step 3: Start timer ---
start_time = time.time()

# --- Step 4: Load the world ---
level = amulet.load_level(world_path)

# --- Step 5: Count chunks per dimension ---
dimensions = {
    "minecraft:overworld": "Overworld",
    "minecraft:nether": "Nether",
    "minecraft:the_end": "End"
}

total_chunks = 0
print("=== Chunk Counts ===")
for dim_id, name in dimensions.items():
    try:
        chunk_coords = list(level.all_chunk_coords(dim_id))
        count = len(chunk_coords)
        total_chunks += count
        print(f"{name}: {count} chunks")
    except Exception as e:
        print(f"{name}: ⚠️ Could not read ({e})")

# --- Step 6: Close and report time ---
level.close()
end_time = time.time()
elapsed = end_time - start_time

print(f"\n✅ Done. Total chunks across all dimensions: {total_chunks}")
print(f"⏱️ Time elapsed: {elapsed:.2f} seconds")
