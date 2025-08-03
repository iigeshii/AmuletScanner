from amulet.level import load_level
import os
import struct

world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"


if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

world = load_level(world_path)
db = world.level_wrapper._db

def decode_custom_subchunk_key(key: bytes):
    if key[0] != 0x2f:
        return None
    if len(key) < 9:
        return None

    # Format: [0x2f][2-byte dim][4-byte x][2-byte z][optional y]
    dim = struct.unpack("<H", key[1:3])[0]
    x = struct.unpack("<i", key[3:7])[0]
    z = struct.unpack("<h", key[7:9])[0]
    return (x, z, dim)

chunk_set = set()

for key in db:
    result = decode_custom_subchunk_key(key)
    if result:
        chunk_set.add(result)

print("=== Decoded Chunk Coordinates ===")
for x, z, dim in sorted(chunk_set):
    print(f"Chunk ({x}, {z}) in Dimension {dim}")

print(f"\n✅ Total unique chunks found: {len(chunk_set)}")
world.close()
