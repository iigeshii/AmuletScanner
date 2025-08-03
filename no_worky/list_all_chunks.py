from amulet.level import load_level
import os

# Modify this path to your world
world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"

if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

world = load_level(world_path)
wrapper = world.level_wrapper

dimensions = {
    0: "Overworld",
    -1: "Nether",
    1: "End"
}

print("=== All Chunk Coordinates in World ===")
total = 0

for dim_id, name in dimensions.items():
    try:
        chunk_coords = list(wrapper.all_chunk_coords(dim_id))
        print(f"\n{name} (Dimension {dim_id}) — {len(chunk_coords)} chunks:")
        for cx, cz in sorted(chunk_coords):
            print(f"  Chunk ({cx}, {cz})")
        total += len(chunk_coords)
    except Exception as e:
        print(f"  ⚠️ Could not load {name}: {e}")

world.close()
print(f"\n✅ Done. Found {total} total chunks.")
