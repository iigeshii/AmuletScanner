import argparse
import amulet
import os
import time
import shutil
from collections import Counter
from collections import defaultdict
import logging
import matplotlib.pyplot as plt
import time
import matplotlib.lines as mlines
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import numpy as np

import location_rules
from location_rules import make_location_decision  # Import the location decision function
from block_definitions import OVERWORLD_NATURAL_BLOCKS  # Import the block definitions

DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

# Initialize real-time plot for coordinates
def init_plot(chunk_coords, base_locations, dim_id=None):
    plt.ion()  # Turn on interactive mode
    
    # Get the 4 corners of the chunk coordinates (min/max X and Z)
    min_x_chunk = min(chunk_coords, key=lambda c: c[0])[0]
    max_x_chunk = max(chunk_coords, key=lambda c: c[0])[0]
    min_z_chunk = min(chunk_coords, key=lambda c: c[1])[1]
    max_z_chunk = max(chunk_coords, key=lambda c: c[1])[1]

    # Convert those 4 corner chunks to block coordinates (multiply by 16)
    min_x = min_x_chunk * 16
    max_x = max_x_chunk * 16
    min_z = min_z_chunk * 16
    max_z = max_z_chunk * 16

    # Find the maximum extent (based on the farthest corner) and apply padding
    max_extent = max(abs(min_x), abs(max_x), abs(min_z), abs(max_z))

    # Create the figure and axes, and set the size of the plot to be larger
    fig, ax = plt.subplots(figsize=(10, 10))  # You can adjust the figsize to your liking

    # Set axis limits based on the max extent (making the plot square)
    padding = 100  # You can adjust this padding as needed
    ax.set_xlim(-max_extent - padding, max_extent + padding)
    ax.set_ylim(-max_extent - padding, max_extent + padding)

    # Ensure the plot is square
    ax.set_aspect('equal', adjustable='box')

    # Set the plot title and labels
    dim_label = DIMENSIONS.get(dim_id, "")
    title = "Pruned vs Non-Pruned Chunk Coordinates"
    if dim_label:
        title = f"{title} — {dim_label}"


    ax.set_title(title)
    ax.set_xlabel("X -->")
    ax.set_ylabel("<-- Z")

    # Reverse the Y-axis
    ax.set_ylim(ax.get_ylim()[::-1])  # Reverse the Y-axis limits

    # Initialize scatter plots for pruned and non-pruned chunks (with no initial data)
    location_pruned = ax.scatter([], [], c='red', label="Pruned (By Location)", marker='.', s=5)  # Red for pruned (location-based)
    location_nonpruned = ax.scatter([], [], c='green', label="Non-Pruned (By Location)", marker='.', s=5)  # Green for non-pruned (location-based)
    analyze_pruned = ax.scatter([], [], c='lightcoral', label="Pruned (By Scanning)", marker='.', s=5)  # Light coral for pruned (scan-based)
    analyze_nonpruned = ax.scatter([], [], c='lightgreen', label="Non-Pruned (By Scanning)", marker='.', s=2)  # Light green for non-pruned (scan-based)
    unknown = ax.scatter([], [], c='lightgray', label="Not Yet Processed", marker='.', s=5)  # Light gray for unknown chunks

    # Plot base locations as larger dots on the graph with unique colors
    location_handles = []  # For "Locations" section
    location_labels = []  # For "Locations" section

    for (name, location_info), status in base_locations.items():  # Unpack the correct format of base locations
        location_type, location_data, color = location_info  # Unpack the location info into type, data, and color
        
        # Plot base locations as larger dots with unique colors
        if location_type == "rectangle":
            ((x1, z1), (x2, z2)) = location_data
            loc_handle = ax.scatter([x1, x2], [z1, z2], c=color, s=20)  # Rectangle (no *16)
            location_handles.append(loc_handle)
            location_labels.append(f"{name}")  # Add to "Locations" section
        elif location_type == "circle":
            (center, radius) = location_data
            cx, cz = center
            loc_handle = ax.scatter(cx, cz, c=color, s=20)  # Circle (no *16)
            location_handles.append(loc_handle)
            location_labels.append(f"{name}")  # Add to "Locations" section

    # Create arbitrary dummy handles for the two legend sections
    chunk_status_dummy = mlines.Line2D([], [], color='white', marker='.', label='Chunk Status', markersize=5)  # Placeholder for "Chunk Status"
    location_dummy = mlines.Line2D([], [], color='white', marker='.', label='Locations', markersize=5)  # Placeholder for "Locations"
    
    # Create the custom legend with two sections: "Chunk Status" and "Locations"
    handles, labels = ax.get_legend_handles_labels()

    # Append "Locations" handles and labels to the legend, and include the dummy handles to separate the sections
    ax.legend(handles=[chunk_status_dummy] + handles + [location_dummy] + location_handles, 
              labels=[chunk_status_dummy.get_label()] + labels + [location_dummy.get_label()] + location_labels, 
              loc="upper left", bbox_to_anchor=(1, 1), title="Chunk Status", title_fontsize="large", fontsize="small")

    # Adjust layout to remove extra whitespace
    plt.tight_layout()

    return fig, ax, location_pruned, location_nonpruned, analyze_pruned, analyze_nonpruned, unknown

def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze chunk coordinates and pruneability.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--center-chunk", nargs=2, type=int, metavar=("X", "Z"), help="Chunk coordinates to center sorting")
    group.add_argument("--center-coords", nargs=2, type=int, metavar=("X", "Z"), help="World block coordinates to center sorting")
    
    parser.add_argument("--farthest", action="store_true", help="Sort chunks from farthest to closest")
    parser.add_argument("--closest", action="store_true", help="Sort chunks from closest to farthest")
    
    parser.add_argument("--overworld", action="store_true", help="Only process Overworld dimension (default)")
    parser.add_argument("--nether", action="store_true", help="Only process Nether dimension")
    parser.add_argument("--end", action="store_true", help="Only process End dimension")
    
    parser.add_argument("--limit", type=int, default=0, help="Maximum number of chunks to process")
    parser.add_argument("-dp", "--debug-pruneable", action="store_true", help="Show block info for the first pruneable chunk and pause")
    parser.add_argument("-dnp", "--debug-nonpruneable", action="store_true", help="Show block info for the first non-pruneable chunk and pause")

    # Flags for skipping location-based pruning and natural block scanning
    parser.add_argument("--skip-location", action="store_true", help="Skip location-based pruning (e.g., base locations)")

    # Add the --keep-radius argument with a default value of 1, only applies to rule processing
    parser.add_argument("--keep-radius", type=int, default=1, metavar="N", help="Protect all chunks within N chunk steps of any non-prunable chunk (default: 1)")

    # --- NEW: scan-mode flags (mutually exclusive) ---
    scan_mode = parser.add_mutually_exclusive_group()
    scan_mode.add_argument("--read-scan-from-file", action="store_true",
                           help="Read scan data from files instead of scanning")
    scan_mode.add_argument("--skip-scan", action="store_true",
                           help="Skip scanning entirely (no file read, no scan)")

    return parser.parse_args()


def get_center(args):
    if args.center_chunk:
        return tuple(args.center_chunk)
    elif args.center_coords:
        return (args.center_coords[0] // 16, args.center_coords[1] // 16)
    else:
        return (0, 0)

def main():
    # Start the timer
    start_time = time.time()

    # Suppress WARNING and lower messages from all modules
    logging.getLogger().setLevel(logging.ERROR)

    args = parse_arguments()
    center = get_center(args)
    sort_reverse = args.farthest or not args.closest

    if args.nether:
        dim_id = "minecraft:the_nether"
    elif args.end:
        dim_id = "minecraft:the_end"
    else:
        dim_id = "minecraft:overworld"

    world_copy_path = args.world_path.rstrip("/\\") + "_pruned"
    if os.path.exists(world_copy_path):
        print(f"🗑️ Deleting old pruned copy at {world_copy_path}")
        shutil.rmtree(world_copy_path)
        
    print(f"📁 Copying world to {world_copy_path}...")
    shutil.copytree(args.world_path, world_copy_path)

    level = amulet.load_level(world_copy_path)
    if dim_id not in level.dimensions:
        print(f"❌ Dimension {DIMENSIONS[dim_id]} not found in world.")
        return

    print(f"📦 Loaded world. Scanning {DIMENSIONS[dim_id]}...")
    chunk_coords = list(level.all_chunk_coords(dim_id))
    print(f"🧱 Found {len(chunk_coords)} chunks in {DIMENSIONS[dim_id]}")
    chunk_coords.sort(key=lambda c: (c[0] - center[0])**2 + (c[1] - center[1])**2, reverse=sort_reverse)

    # Initialize real-time plot
    fig, ax, location_pruned, location_nonpruned, analyze_pruned, analyze_nonpruned, unknown = \
    init_plot(chunk_coords, location_rules.get_base_locations(dim_id), dim_id)

    # Skip location-based pruning if --skip-location is set
    if not args.skip_location:
        print("📍 Processing location-based pruning...")
        # Location-based pruning (no need to pass ax, only pass scatter plots)
        chunk_coords = location_based_pruning(level, dim_id, chunk_coords, location_pruned, location_nonpruned)
        

    # Second stage: Pass the remaining chunks for regular scanning
    print(f"📍 Location-based pruning complete. {len(chunk_coords)} chunks remaining for regular scanning.")
    

    # --- Scan phase selection ---
    if args.skip_scan:
        print("⏭️ Skipping scan phase entirely (no file read, no scanning).")
        # Populate 'unknown' plot with all remaining chunks
        unknown_coords = [(cx * 16, cz * 16) for cx, cz in chunk_coords]
        if unknown_coords:
            unknown.set_offsets(unknown_coords)
        else:
            unknown.set_offsets(np.empty((0, 2)))  # empty but valid shape
        plt.draw()
        plt.pause(0.01)

    elif args.read_scan_from_file:
        print("📂 Reading scan data from files...")
        update_plot_from_file(chunk_coords, analyze_pruned, analyze_nonpruned, unknown)

    else:
        print("🔄 Starting rule-based chunk scanning...")
        scan_chunks(level, dim_id, chunk_coords, analyze_pruned, analyze_nonpruned, unknown, args)

    # Save the world file now.
    level.save()
    print("💾 World saved with pruned chunks removed.")

    # Stop the timer and print elapsed time
    elapsed = time.time() - start_time
    print(f"\n✅ Elapsed time: {elapsed:.2f} seconds")

    plt.draw()  
    plt.pause(20)  # Pause to update the plot

    # Prompt user to press Enter to keep the graph open
    input("⏸️ Press Enter to close the plot and exit...")
    plt.close(fig)  # Close the plot window



    
def location_based_pruning(level, dim_id, chunk_coords, location_pruned, location_nonpruned):
    pruned_x = []
    pruned_z = []
    non_pruned_x = []
    non_pruned_z = []
    pruned_count = 0
    unpruned_count = 0

    remaining_chunks = []  # List to store chunks that will be processed further

    # First stage: Location-based pruning
    print("📍 Processing location-based pruning...")

    for cx, cz in chunk_coords:  # Iterate over the list
        # Call the location decision function to determine pruning action
        decision = make_location_decision(cx, cz, dim_id)  # <-- pass dim_id

        if decision == "prune":
            # If the chunk is decided to be pruned, add it to the pruned list
            pruned_x.append(cx * 16)  # Convert chunk coordinates to block coordinates
            pruned_z.append(cz * 16)

            pruned_count += 1  # Increment the pruned chunk count

            # Remove the chunk from the world
            level.delete_chunk(cx, cz, dimension=dim_id)

            # Do not add this chunk to the remaining_chunks list; it's pruned and removed from further processing

        elif decision == "keep":
            # If the chunk is kept, add it to the non-pruned list
            non_pruned_x.append(cx * 16)
            non_pruned_z.append(cz * 16)

            unpruned_count += 1  # Increment the unpruned chunk count

            # Do not add this chunk to the remaining_chunks list; it's nonpruned and removed from further processing
        else:
            # For any other decision (like "continue"), just add the chunk to the remaining list
            remaining_chunks.append((cx, cz))

    # Print the counts of pruned and unpruned chunks
    print(f"📍 Location-based pruning complete. {pruned_count} chunks pruned, {unpruned_count} chunks kept.")
    
    # After computing pruned_x/pruned_z and non_pruned_x/non_pruned_z:

    if pruned_x:  # has points
        location_pruned.set_offsets(list(zip(pruned_x, pruned_z)))
    else:         # empty series
        location_pruned.set_offsets(np.empty((0, 2)))

    if non_pruned_x:
        location_nonpruned.set_offsets(list(zip(non_pruned_x, non_pruned_z)))
    else:
        location_nonpruned.set_offsets(np.empty((0, 2)))

    # Return the updated list of chunks that will be processed further
    return remaining_chunks


def is_chunk_blocks_whitelisted(chunk, whitelist):
    """
    Checks if all blocks in the chunk are whitelisted. Exits early if a non-whitelisted block is found.

    Args:
    - chunk: The chunk to check, expected to have a `blocks` attribute with a 3D grid of block names.
    - whitelist: A set of whitelisted block names.

    Returns:
    - True if the chunk is fully whitelisted, False if it contains any non-whitelisted blocks.
    """
    blocks = chunk.blocks
    palette = chunk.block_palette
    # Iterate through all blocks in the chunk
    for y in range(-64, 320):  # covers plenty above/below build limits
        for x in range(16):  # Iterate over the width
            for z in range(16):  # Iterate over the depth
                idx = blocks[x, y, z]
                block = palette[idx]
                block_name = f"{block.namespace}:{block.base_name}"

                # If the block is not in the whitelist, return False immediately
                if block_name not in whitelist:
                    return False
    
    # If no non-whitelisted block is found, return True
    return True

def is_chunk_entities_whitelisted(chunk, whitelist):
    """
    Checks if all entities in the chunk are whitelisted. Exits early if a non-whitelisted entity is found.

    Args:
    - chunk: The chunk to check, expected to have a `block_entities` attribute with entity data.
    - whitelist: A set of whitelisted entity names.

    Returns:
    - True if the chunk is fully whitelisted, False if it contains any non-whitelisted entities.
    """
    # Iterate through all entities in the chunk
    for block_entity in chunk.block_entities.values():
        block_type = block_entity.base_name
        ns = block_entity.namespace
        full_name = f"{ns}:{block_type}"  # Concatenate namespace and block type
        
        # If the entity is not in the whitelist, return False immediately
        if full_name not in whitelist:
            return False
    
    # If no non-whitelisted entity is found, return True
    return True


def scan_chunks(level, dim_id, chunk_coords, analyze_pruned, analyze_nonpruned, unknown, args):
    # Initialize lists and variables
    pruned_chunks = []  # List to store pruned chunks as (X, Z) pairs
    saved_chunks = []   # List to store saved chunks as (X, Z) pairs
    processed_count = 0
    total_chunks = len(chunk_coords)  # Total number of chunks to process

    # Initialize the unknown scatter plot with all chunk coordinates
    unknown_coords = [(cx * 16, cz * 16) for cx, cz in chunk_coords]  # Convert chunk coordinates to block coordinates
    unknown.set_offsets(unknown_coords)  # Set the unknown chunk coordinates for plotting
    plt.draw()  
    plt.pause(0.01)  # Pause to update the plot

    # If limit is 0, don't limit the number of chunks, otherwise, apply the limit to the remaining chunks
    limited = chunk_coords[:args.limit] if args.limit else chunk_coords
    print(f"🔍 Remaining chunks to process: {len(limited)} chunk(s)")

    # Open the output files for appending (so we can add new data without overwriting)
    with open("scan_prune_chunks.txt", "w") as prune_file, open("scan_unpruned_chunks.txt", "w") as saved_file:
        # Iterate through all the chunks
        for cx, cz in limited:
            # Load the chunk
            chunk = level.get_chunk(cx, cz, dimension=dim_id)

            # Check if the chunk is whitelisted based on both blocks and entities
            if is_chunk_entities_whitelisted(chunk, OVERWORLD_NATURAL_BLOCKS) and is_chunk_blocks_whitelisted(chunk, OVERWORLD_NATURAL_BLOCKS):
                # If both are whitelisted, add to pruned list
                pruned_chunks.append((cx * 16, cz * 16))  # Store block coords directly

                # Write the pruned chunk coordinates to the prune file and flush immediately
                prune_file.write(f"{cx},{cz}\n")
                prune_file.flush()  # Immediately write to disk

                # Remove the chunk from the world
                level.delete_chunk(cx, cz, dimension=dim_id)

                # Remove the pruned chunk from the unknown list
                if (cx * 16, cz * 16) in unknown_coords:
                    unknown_coords.remove((cx * 16, cz * 16))

            else:
                # If either one is not whitelisted, add to saved list
                saved_chunks.append((cx * 16, cz * 16))  # Store block coords directly

                # Write the saved chunk coordinates to the saved file and flush immediately
                saved_file.write(f"{cx},{cz}\n")
                saved_file.flush()  # Immediately write to disk

                # Remove the non-pruned chunk from the unknown list
                if (cx * 16, cz * 16) in unknown_coords:
                    unknown_coords.remove((cx * 16, cz * 16))

            # Increment the processed count
            processed_count += 1

            # Print progress and update the plot every 100 chunks
            if processed_count % 100 == 0 or processed_count == total_chunks:
                percent = (processed_count / total_chunks) * 100
                pruned_count = len(pruned_chunks)
                saved_count = len(saved_chunks)

                # Calculate percentages based on pruned vs saved chunks
                total_processed = pruned_count + saved_count
                pruned_percent = (pruned_count / total_processed) * 100 if total_processed > 0 else 0
                saved_percent = 100 - pruned_percent  # Non-pruned percentage is the rest

                print(f"🔄 Scanned: {processed_count:,} / {total_chunks:,} ({percent:.1f}%) | "
                      f"🟢 Pruned: {pruned_count} ({pruned_percent:.1f}%) | "
                      f"❌ Non-Pruned: {saved_count} ({saved_percent:.1f}%)")

                # Update the plot with the current pruned and non-pruned coordinates
                if pruned_chunks:
                    analyze_pruned.set_offsets(pruned_chunks)  # Update pruned scatter plot
                else:
                    analyze_pruned.set_offsets(np.empty((0, 2)))  # Clear pruned scatter plot if empty
                
                if saved_chunks:
                    analyze_nonpruned.set_offsets(saved_chunks)  # Update non-pruned scatter plot
                else:
                    analyze_nonpruned.set_offsets(np.empty((0, 2)))  # Clear non-pruned scatter plot if empty

                if unknown_coords:
                    unknown.set_offsets(unknown_coords)  # Update unknown scatter plot
                else:
                    unknown.set_offsets(np.empty((0, 2)))  # Clear the unknown scatter plot with a 2D empty array

                # Redraw the figure and pause briefly
                plt.draw()  
                plt.pause(0.01)  # Pause to update the plot

    print("\n📊 Scan complete!")
    print(f"🟢 Total pruned: {len(pruned_chunks)}")
    print(f"❌ Total non-pruned: {len(saved_chunks)}")

def update_plot_from_file(remaining_chunks, analyze_pruned=None, analyze_nonpruned=None, unknown=None):
    """
    This function reads pruned and non-pruned chunk data from files, removes those chunks from the unknown list,
    and updates the plot.
    """
    pruned_file = "scan_prune_chunks.txt"
    saved_file = "scan_unpruned_chunks.txt"
    
    pruned_chunks = []
    saved_chunks = []

    try:
        # Read pruned chunks
        with open(pruned_file, "r") as prune_file:
            pruned_chunks = [tuple(map(int, line.strip().split(','))) for line in prune_file]

        # Read saved chunks (non-pruned)
        with open(saved_file, "r") as saved_file:
            saved_chunks = [tuple(map(int, line.strip().split(','))) for line in saved_file]

        print(f"📊 Loaded {len(pruned_chunks)} pruned and {len(saved_chunks)} non-pruned chunks from files.")
    except FileNotFoundError:
        print(f"⚠️ Files not found. Please make sure '{pruned_file}' and '{saved_file}' exist.")
        return [], []  # Return empty lists if files are not found

    # Remove pruned and saved chunks from the unknown list
    remaining_chunks = [chunk for chunk in remaining_chunks if chunk not in pruned_chunks and chunk not in saved_chunks]

    # Convert chunk coordinates to block coordinates
    pruned_blocks = [(cx * 16, cz * 16) for cx, cz in pruned_chunks]
    saved_blocks = [(cx * 16, cz * 16) for cx, cz in saved_chunks]

    # If remaining_chunks are in chunk coordinates, convert them to block coordinates
    unknown_blocks = [(cx * 16, cz * 16) for cx, cz in remaining_chunks]

    # Update the plot with the loaded chunk coordinates as block coordinates
    if analyze_pruned is not None:
        if( pruned_blocks):
            analyze_pruned.set_offsets(pruned_blocks)

    if analyze_nonpruned is not None:
        if(saved_blocks):
            analyze_nonpruned.set_offsets(saved_blocks)


    # Redraw and pause to update the plot
    plt.draw()
    plt.pause(0.01)

    print("\n📊 Scan complete!")
    print(f"🟢 Total pruned: {len(pruned_chunks)}")
    print(f"❌ Total non-pruned: {len(saved_chunks)}")


        
if __name__ == "__main__":
    main()