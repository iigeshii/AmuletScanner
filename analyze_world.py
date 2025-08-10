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
def init_plot(chunk_coords, base_locations):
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
    ax.set_title("Pruned vs Non-Pruned Chunk Coordinates")
    ax.set_xlabel("X -->")
    ax.set_ylabel("<-- Z")

    # Reverse the Y-axis
    ax.set_ylim(ax.get_ylim()[::-1])  # Reverse the Y-axis limits

    # Initialize scatter plots for pruned and non-pruned chunks (with no initial data)
    location_pruned = ax.scatter([], [], c='red', label="Pruned (By Location)", marker='.', s=5)  # Red for pruned (location-based)
    location_nonpruned = ax.scatter([], [], c='green', label="Non-Pruned (By Location)", marker='.', s=5)  # Green for non-pruned (location-based)
    analyze_pruned = ax.scatter([], [], c='lightgreen', label="Pruned (By Scanning)", marker='.', s=5)  # Light green for pruned (scan-based)
    analyze_nonpruned = ax.scatter([], [], c='lightcoral', label="Non-Pruned (By Scanning)", marker='.', s=5)  # Light coral for non-pruned (scan-based)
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

    # Add the --keep-radius argument with a default value of 20
    parser.add_argument("--keep-radius", type=int, default=1, metavar="N", help="Protect all chunks within N chunk steps of any non-prunable chunk (default: 20)")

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
    fig, ax, location_pruned, location_nonpruned, analyze_pruned, analyze_nonpruned, unknown = init_plot(chunk_coords, location_rules.base_locations)

    # Location-based pruning (no need to pass ax, only pass scatter plots)
    chunk_coords = location_based_pruning(level, dim_id, chunk_coords, location_pruned, location_nonpruned)

    # Second stage: Pass the remaining chunks for regular scanning
    print(f"📍 Location-based pruning complete. {len(chunk_coords)} chunks remaining for regular scanning.")
    

    # Add all the remaining chunk_coords to the "Not Yet Processed" (unknown) scatter plot
    remaining_x = [cx * 16 for cx, _ in chunk_coords]  # Convert chunk coordinates to block coordinates
    remaining_z = [cz * 16 for _, cz in chunk_coords]
    unknown.set_offsets(list(zip(remaining_x, remaining_z)))  # Update the unknown scatter plot with remaining chunks

    # If limit is 0, don't limit the number of chunks, otherwise, apply the limit to the remaining chunks
    if args.limit == 0:
        limited = chunk_coords  # No limit on the chunks
        print(f"🔍 Remaining chunks to process: {len(limited)} chunk(s) (no limit applied)...")
    else:
        limited = chunk_coords[:args.limit]  # Limit the chunks to the specified number
        print(f"🔍 Remaining chunks to process: {len(limited)} chunk(s) (limited to {args.limit} chunks)...")

    # Dont' run yet
    #scan_chunks(level, dim_id, limited, args)

    # Save the world file now.
    level.save()
    print("💾 World saved with pruned chunks removed.")

    # Stop the timer and print elapsed time
    elapsed = time.time() - start_time
    print(f"\n✅ Elapsed time: {elapsed:.2f} seconds")

    # Prompt user to press Enter to keep the graph open
    input("⏸️ Press Enter to close the plot and exit...")
    plt.close(fig)  # Close the plot window when user presses Enter


    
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
        decision = make_location_decision(cx, cz)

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
    
    # Once all chunks are processed, update the scatter plots
    location_pruned.set_offsets(list(zip(pruned_x, pruned_z)))  # Update pruned scatter plot
    location_nonpruned.set_offsets(list(zip(non_pruned_x, non_pruned_z)))  # Update non-pruned scatter plot

    # Return the updated list of chunks that will be processed further
    return remaining_chunks





def scan_chunks(level, dim_id, chunk_coords, args):


    pruned_x = []
    pruned_z = []
    non_pruned_x = []
    non_pruned_z = []
    protected_x = []  # For protected chunks within the keep-radius
    protected_z = []  # For protected chunks within the keep-radius
    processed_count = 0
    total_chunks = len(chunk_coords)

    pruned_chunks = []  # This is where pruned chunk coordinates will be stored
    nonprunable_chunks = set()  # for keep-radius expansion

    # Dictionary to count non-prunable blocks (incremented only once per chunk)
    non_prune_block_counts = defaultdict(int)

    for cx, cz in chunk_coords:
        # Call the location decision function to determine pruning action
        decision = make_location_decision(cx, cz)
        
        if decision == "prune":
            # If the chunk is decided to be pruned, skip further processing
            pruned_x.append(cx * 16)
            pruned_z.append(cz * 16)
            pruned_chunks.append((cx, cz))  # Store pruned chunks here
            ax.scatter(cx * 16, cz * 16, c='red', marker='o', s=10)  # Red for pruned (dot)
            continue  # Skip further processing for this chunk
        
        elif decision == "keep":
            # If the chunk is decided to be kept, skip further processing
            non_pruned_x.append(cx * 16)
            non_pruned_z.append(cz * 16)
            nonprunable_chunks.add((cx, cz))  # Add to non-prunable list
            ax.scatter(cx * 16, cz * 16, c='green', marker='o', s=10)  # Green for keep (dot)
            continue  # Skip further processing for this chunk

        # If decision is "continue", proceed with regular scanning
        chunk = level.get_chunk(cx, cz, dimension=dim_id)
        blocks = chunk.blocks
        palette = chunk.block_palette

        prune_blocks = set()
        no_prune_blocks = set()

        for y in range(-64, 320):  # covers plenty above/below build limits
            for x in range(16):
                for z in range(16):
                    idx = blocks[x, y, z]
                    block = palette[idx]
                    full_name = f"{block.namespace}:{block.base_name}"
                    if full_name in OVERWORLD_NATURAL_BLOCKS:
                        prune_blocks.add(full_name)
                    else:
                        no_prune_blocks.add(full_name)

        # Scan all the entities in the chunk
        for (bx, by, bz), block_entity in chunk.block_entities.items():
            block_type = block_entity.base_name
            ns = block_entity.namespace
            full_name = f"{ns}:{block_type}"

            if full_name in OVERWORLD_NATURAL_BLOCKS:
                prune_blocks.add(full_name)
            else:
                no_prune_blocks.add(full_name)

        is_chunk_prunable = len(no_prune_blocks) == 0

        bx, bz = cx * 16, cz * 16

        if is_chunk_prunable:
            pruned_x.append(bx)
            pruned_z.append(bz)
            pruned_chunks.append((cx, cz))  # Store pruned chunks here
            if args.debug_pruneable:
                print(f"🟢 DEBUG: Pruneable Chunk at ({cx}, {cz}) | Blocks ({bx}, {bz})")
                for name in sorted(prune_blocks):
                    print(f"  ✅ {name}")
                input("⏸️ Press Enter to continue scanning...")
            ax.scatter(bx, bz, c='red', marker='o', s=10)  # Red for pruned (dot)
        else:
            non_pruned_x.append(bx)
            non_pruned_z.append(bz)
            nonprunable_chunks.add((cx, cz))
            if args.debug_nonpruneable:
                print(f"❌ DEBUG: Non-Pruneable Chunk #{len(non_pruned_x)} at ({cx}, {cz}) | Blocks ({bx}, {bz})")
                for name in sorted(prune_blocks):
                    print(f"  ✅ {name}")
                for name in sorted(no_prune_blocks):
                    print(f"  ❌ {name}")
                print(blocks)
                input("⏸️ Press Enter to continue to next chunk...")
            ax.scatter(bx, bz, c='green', marker='o', s=10)  # Green for non-pruned (dot)

        # Increment count for each block that prevented pruning
        for block in no_prune_blocks:
            non_prune_block_counts[block] += 1

        # Update plot every 100 chunks
        processed_count += 1
        if processed_count % 100 == 0 or processed_count == total_chunks:
            update_plot(pruned_x, pruned_z, non_pruned_x, non_pruned_z, pruned_coords, non_pruned_coords, ax)
            percent = (processed_count / total_chunks) * 100
            print(f"🔄 Scanned: {processed_count:,} / {total_chunks:,} ({percent:.1f}%) | "
                  f"🟢 Pruned: {len(pruned_x)} | ❌ Non-Pruned: {len(non_pruned_x)}")

    # === Apply keep-radius expansion ===
    keep_radius = max(0, int(getattr(args, "keep_radius", 0)))
    protected = set(nonprunable_chunks)
    if keep_radius > 0:
        for (nx, nz) in list(nonprunable_chunks):
            for dx in range(-keep_radius, keep_radius + 1):
                for dz in range(-keep_radius, keep_radius + 1):
                    protected.add((nx + dx, nz + dz))
                    # Add protected chunks to the plot
                    protected_x.append((nx + dx) * 16)
                    protected_z.append((nz + dz) * 16)

    final_prunable = [(cx, cz) for (cx, cz) in pruned_chunks if (cx, cz) not in protected]

    print("\n📊 Scan complete!")
    print(f"🟢 Initially pruned: {len(pruned_x)}")
    if keep_radius > 0:
        trimmed = len(pruned_chunks) - len(final_prunable)
        print(f"🛡️  Keep-radius {keep_radius}: protecting {trimmed} additional chunk(s).")
    print(f"🧮 Final pruned after protection: {len(final_prunable)}")

    # Update the plot with the expanded "protected" area
    update_plot(pruned_x, pruned_z, non_pruned_x, non_pruned_z, pruned_coords, non_pruned_coords, ax)
    ax.scatter(protected_x, protected_z, c='lightblue', label="Protected", marker='o', s=10)  # Protected chunks
    plt.draw()

    # Automatically save the world without asking for confirmation
    for cx, cz in final_prunable:
        try:
            level.delete_chunk(cx, cz, dimension=dim_id)
        except Exception as e:
            print(f"⚠️ Could not delete chunk ({cx}, {cz}): {e}")

    try:
        level.save()
        print("💾 World saved with pruned chunks removed.")
    except Exception as e:
        print(f"❌ Error saving world: {e}")

    # Sort the non-pruned block counts by frequency and print the result
    sorted_non_prune_block_counts = sorted(non_prune_block_counts.items(), key=lambda x: x[1], reverse=True)
    print("\n📋 Blocks preventing pruning (sorted by frequency):")
    for block, count in sorted_non_prune_block_counts:
        print(f"  {block}: {count}")
    







if __name__ == "__main__":
    main()