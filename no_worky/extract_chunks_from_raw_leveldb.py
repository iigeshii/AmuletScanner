from amulet.level import load_level
import os
import struct

world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"

if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

world = load_level(world_path)
db = world.level_wrapper._db

def decode_subchunk_key(key: bytes):
    """Attempt to decode a raw Bedrock SubChunk key"""
    if len(key) < 14 or key[0] != 0x2f:
        return None
    x = struct.unpack("<i", key[1:5])[0]
    z = struct.unpack("<i", key[5:9])[0]
    dim = struct.unpack("<i", key[9:13])[0]
    return (x, z, dim)

chunk_set = set()

for key in db:
    result = decode_subchunk_key(key)
    if result:
        chunk_set.add(result)

print("=== Chunks Found in Raw LevelDB ===")
for x, z, dim in sorted(chunk_set):
    print(f"Chunk ({x}, {z}) in Dimension {dim}")

print(f"\n✅ Total unique chunks found: {len(chunk_set)}")
world.close()
