from amulet.level import load_level
import os
import sys

world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"

if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    sys.exit(1)

world = load_level(world_path)

# Grab raw LevelDB database object
try:
    leveldb = world.level_wrapper._db
except AttributeError:
    print("❌ Could not access raw LevelDB database from world object.")
    sys.exit(1)

chunk_key_prefixes = {
    0x2f: "SubChunk",
    0x2e: "Versioned Chunk",
    0x30: "Biome Data",
    0x31: "Height Map",
    0x32: "Block Extra Data",
    0x76: "Entity Chunk",
    0x75: "Player Data",
    0x78: "Pending Ticks",
    0x71: "Block Entities"
}

chunk_counts = {}

print("=== Raw LevelDB Key Summary ===")
for key in leveldb:
    prefix = key[0]
    tag = chunk_key_prefixes.get(prefix, f"Unknown (0x{prefix:02X})")
    chunk_counts[tag] = chunk_counts.get(tag, 0) + 1

for tag, count in sorted(chunk_counts.items(), key=lambda i: i[0]):
    print(f"{tag}: {count} keys")
