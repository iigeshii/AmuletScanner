import argparse
import amulet
from collections import Counter

# Assuming OVERWORLD_NATURAL_BLOCKS is already a set containing whitelisted blocks
from block_definitions import OVERWORLD_NATURAL_BLOCKS  

def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze blocks and entities in chunks listed in a chunk scan file.")
    parser.add_argument("file_path", help="Path to the chunk scan file (e.g., scan_prune_chunks.txt or scan_unpruned_chunks.txt)")
    parser.add_argument("world_path", help="Path to the Minecraft world folder")
    return parser.parse_args()

def analyze_chunk_data(level, dim_id, cx, cz):
    # Initialize counters to keep track of block and entity counts
    block_counter = Counter()
    entity_counter = Counter()

    # Load the chunk
    chunk = level.get_chunk(cx, cz, dimension=dim_id)
    
    # Analyze blocks
    blocks = chunk.blocks
    palette = chunk.block_palette

    for y in range(-64, 320):  # covering plenty above/below build limits
        for x in range(16):  # Iterate over the width
            for z in range(16):  # Iterate over the depth
                idx = blocks[x, y, z]
                block = palette[idx]
                full_name = f"{block.namespace}:{block.base_name}"

                # Check if the block is in the whitelist and add it to the counter
                block_counter[full_name] += 1

    # Analyze entities in the chunk
    for (bx, by, bz), block_entity in chunk.block_entities.items():
        entity_name = f"{block_entity.namespace}:{block_entity.base_name}"
        entity_counter[entity_name] += 1

    return block_counter, entity_counter

def read_chunk_file(file_path):
    chunk_coords = []
    
    # Open the file and read chunk coordinates
    with open(file_path, "r") as file:
        for line in file:
            # Parse each line in the format X,Z
            cx, cz = map(int, line.strip().split(','))
            chunk_coords.append((cx, cz))
    
    return chunk_coords

def wait_for_user_input():
    """
    Waits for the user input to either press Enter (for the next chunk)
    or provide a number to skip that many chunks ahead.
    """
    while True:
        user_input = input("\nPress Enter to show the next chunk, or input a number to skip ahead: ")
        
        if user_input == "":
            return 1  # Proceed to the next chunk
        elif user_input.isdigit():
            skip_count = int(user_input)
            return skip_count  # Skip the given number of chunks
        else:
            print("Invalid input. Please enter a valid number or press Enter.")

def main():
    args = parse_arguments()
    
    # Load the world
    world_copy_path = args.world_path.rstrip("/\\") + "_pruned"  # Assuming pruned world copy is used
    level = amulet.load_level(world_copy_path)
    
    # Check the dimension of the world
    dim_id = "minecraft:overworld"  # Assuming working with the Overworld for simplicity
    if dim_id not in level.dimensions:
        print(f"❌ Dimension {dim_id} not found in world.")
        return

    # Read chunk coordinates from the provided file
    chunk_coords = read_chunk_file(args.file_path)

    # Now, prompt the user to navigate through the chunks
    chunk_idx = 0
    while chunk_idx < len(chunk_coords):
        # Get the current chunk
        cx, cz = chunk_coords[chunk_idx]

        # Show chunk details (block and entity data)
        print(f"\nAnalyzing chunk: {cx}, {cz}")
        
        # Analyze block and entity counts for the current chunk
        block_counter, entity_counter = analyze_chunk_data(level, dim_id, cx, cz)

        # Display the block counts sorted by count (in descending order)
        print("\n🔍 Block Analysis in Chunk:")
        print("===================================")
        for block, count in block_counter.most_common():
            # Check if the block is in the whitelist and print accordingly
            if block in OVERWORLD_NATURAL_BLOCKS:
                print(f"\033[92m{block}: {count} occurrences\033[0m")  # Green for whitelisted blocks
            else:
                print(f"\033[91m{block}: {count} occurrences\033[0m")  # Red for non-whitelisted blocks

        # Display the entity counts sorted by count (in descending order)
        print("\n🔍 Entity Analysis in Chunk:")
        print("===================================")
        for entity, count in entity_counter.most_common():
            print(f"{entity}: {count} occurrences")

        # Pause until the user decides to continue or skip
        skip_count = wait_for_user_input()
        
        # Move to the next chunk or skip ahead
        chunk_idx += skip_count

    print("Analysis complete!")

if __name__ == "__main__":
    main()
