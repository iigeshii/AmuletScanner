from amulet.level import load_level
import os

world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"

if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

world = load_level(world_path)
leveldb = world.level_wrapper

dimensions = {0: "Overworld", -1: "Nether", 1: "End"}

print("=== Chunk Summary ===")
for dim_id, name in dimensions.items():
    try:
        print(f"\n{name} chunk coordinates:")
        count = 0
        for cx, cz in leveldb.all_chunk_coords(dim_id):
            print(f"  Chunk ({cx}, {cz})")
            count += 1
        print(f"{name}: {count} chunks")
    except Exception as e:
        print(f"{name}: Not found ({e})")

world.close()
