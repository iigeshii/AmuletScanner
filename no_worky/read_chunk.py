import amulet
from amulet.api.errors import ChunkLoadError, ChunkDoesNotExist
from amulet.level import load_level
import os



world_path = r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_Seed"

if not os.path.exists(world_path):
    print(f"❌ World path not found: {world_path}")
    exit(1)

level = load_level(world_path)

print("test")
print( level.all_chunk_coords )

# read a chunk
try:
    chunk = level.get_chunk(0, 0, "minecraft:overworld")

    print("test")
    print( level.all_chunk_coords )
except ChunkDoesNotExist:
    # if a chunk is accessed that does not exist this code will be run.
    print("Chunk does not exist")
except ChunkLoadError:
    # if a chunk is corrupt, is in an unsupported format or
    # just did not load for some reason this code will run.
    # This error would also catch ChunkDoesNotExist if the previous except block did not exist.
    print("Chunk load error")
else:
    # if no errors occurred.
    print(chunk)
    # Chunk(
    #   0,
    #   0,
    #   UnboundedPartial3DArray(dtype=<class 'numpy.uint32'>, shape=(16, inf, 16)),
    #   EntityList([]),
    #   BlockEntityDict()
    # )

    # make changes to the chunk here

# close the world
level.close()