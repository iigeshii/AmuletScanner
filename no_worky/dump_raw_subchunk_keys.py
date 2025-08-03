from amulet.level import load_level
import os
import base64

world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"


if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

world = load_level(world_path)
db = world.level_wrapper._db

print("=== Raw 0x2F SubChunk Keys (Base64 Encoded) ===")
subchunk_keys = [key for key in db if key[0] == 0x2f]

if not subchunk_keys:
    print("No subchunk keys found.")
else:
    for i, key in enumerate(subchunk_keys):
        b64 = base64.b64encode(key).decode()
        print(f"{i+1:02}: {b64}  (length: {len(key)} bytes)")

print(f"\n✅ Total 0x2f subchunk keys: {len(subchunk_keys)}")
world.close()
