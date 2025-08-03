import amulet
import numpy as np

# Load your world
level = amulet.load_level(r"C:\Users\ericm\AppData\Local\Packages\Microsoft.MinecraftUWP_8wekyb3d8bbwe\LocalState\games\com.mojang\minecraftWorlds\Pickled_Pioneers_2") 

# Get chunk coordinates for the overworld
chunks = level.all_chunk_coords("minecraft:overworld")
print(len(chunks))
#for chunk_coords in chunks:
#    chunk = level.get_chunk(*chunk_coords, "minecraft:overworld")
    
    # Example: Find the top non-air block in each column
    #for x in range(16):
    #    for z in range(16):
    #        for y in range(chunk.bounds.max_y - 1, chunk.bounds.min_y - 1, -1): # Iterate from top to bottom
    #            universal_block = chunk.block_palette[chunk.blocks[x, y, z]]
    #            if not universal_block.blockstate.base_name == "minecraft:air":
    #                # Perform analysis on the block, e.g., print its name
    #                print(f"Chunk {chunk_coords}, Column ({x},{z}): Top block at y={y} is {universal_block.blockstate.base_name}")
    #                break # Move to the next column
    
# Close the world after analysis
level.close()