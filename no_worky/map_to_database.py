import argparse
import amulet
import os
import sys
import time
import sqlite3
from collections import Counter

# --- Constants ---
DIMENSIONS = {
    "minecraft:overworld": "Overworld",
    "minecraft:the_nether": "Nether",
    "minecraft:the_end": "End"
}

# --- Argument Parsing ---
def parse_arguments():
    parser = argparse.ArgumentParser(description="Analyze and store Minecraft Bedrock chunks in a normalized database using Amulet.")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("db_path", help="Path to the output SQLite database")
    parser.add_argument("--debug-blocks", action="store_true", help="Print every block added to the database")
    parser.add_argument("--debug-containers", action="store_true", help="Print detailed info about containers with items")
    return parser.parse_args()

# --- Load World ---
def load_world(world_path):
    if not os.path.exists(world_path):
        print(f"❌ Error: The path '{world_path}' does not exist.")
        sys.exit(1)
    return amulet.load_level(world_path)

# --- Setup Database ---
def setup_database(db_path):
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"🗑️ Existing database '{db_path}' removed.")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dimension TEXT,
            chunk_x INTEGER,
            chunk_z INTEGER,
            UNIQUE(dimension, chunk_x, chunk_z)
        );

        CREATE TABLE block_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            block_id TEXT UNIQUE
        );

        CREATE TABLE blocks (
            chunk_id INTEGER,
            abs_x INTEGER,
            abs_y INTEGER,
            abs_z INTEGER,
            block_type_id INTEGER,
            items TEXT,
            FOREIGN KEY(chunk_id) REFERENCES chunks(id),
            FOREIGN KEY(block_type_id) REFERENCES block_types(id)
        );
    """)
    conn.commit()
    print(f"📦 Fresh database '{db_path}' created.")
    return conn

# --- Caching helper ---
def get_or_create_id(cursor, table, value_column, value):
    cursor.execute(f"SELECT id FROM {table} WHERE {value_column} = ?", (value,))
    result = cursor.fetchone()
    if result:
        return result[0]
    cursor.execute(f"INSERT INTO {table} ({value_column}) VALUES (?)", (value,))
    return cursor.lastrowid

# --- Extract item names from block entity tag ---
def extract_item_names(tag, debug=False):
    if not hasattr(tag, "get"):
        if debug:
            print("⚠️ Tag has no 'get' method. Skipping.")
        return None

    if "Items" not in tag:
        if debug:
            print("📭 No 'Items' key in tag.")
            print(f"Full tag: {tag}")
        return None

    items = tag["Items"]
    if debug:
        print(f"🔍 Found 'Items' tag with {len(items)} items.")
        print(f"Full tag: {tag}")

    item_names = []
    for i, item in enumerate(items):
        if hasattr(item, "get"):
            item_id = item.get("Name", "")
            if debug:
                print(f"  🔸 Item {i}: {item}")
                print(f"     ➤ Extracted ID: {item_id}")
            if item_id:
                item_names.append(item_id)
        else:
            if debug:
                print(f"  ⚠️ Item {i} has no 'get': {item}")

    if not item_names and debug:
        print("⚠️ No valid item names found.")
    return ",".join(item_names) if item_names else None

# --- Main Chunk Scanner ---
def analyze_chunks_to_db(level, db_path, debug_blocks=False, debug_containers=False):
    conn = setup_database(db_path)
    cursor = conn.cursor()
    total_chunks = 0
    start_time = time.time()

    for dim_id in DIMENSIONS:
        name = DIMENSIONS[dim_id]
        try:
            chunk_coords = list(level.all_chunk_coords(dim_id))
            print(f"🔍 {name}: {len(chunk_coords)} chunks")
        except Exception as e:
            print(f"⚠️ Could not load chunks from {name}: {e}")
            continue

        for cx, cz in chunk_coords:
            try:
                chunk = level.get_chunk(cx, cz, dim_id)

                if debug_containers and chunk.block_entities:
                    print(f"📍 Chunk ({cx}, {cz}) in {name} has {len(chunk.block_entities)} block entities:")
                    for pos in chunk.block_entities.keys():
                        abs_x = (cx * 16) + pos[0]
                        abs_y = pos[1]
                        abs_z = (cz * 16) + pos[2]
                        print(f"   ➤ Block entity at ({abs_x}, {abs_y}, {abs_z})")

                cursor.execute("""
                    INSERT OR IGNORE INTO chunks (dimension, chunk_x, chunk_z)
                    VALUES (?, ?, ?)
                """, (dim_id, cx, cz))
                cursor.execute("SELECT id FROM chunks WHERE dimension = ? AND chunk_x = ? AND chunk_z = ?", (dim_id, cx, cz))
                chunk_id = cursor.fetchone()[0]

                blocks = chunk.blocks
                palette = chunk.block_palette
                height = blocks.shape[0]

                for y in range(height):
                    for x in range(16):
                        for z in range(16):
                            block_index = blocks[x, y, z]
                            block = palette[block_index]
                            block_id = f"{block.namespace}:{block.base_name}"
                            block_type_id = get_or_create_id(cursor, "block_types", "block_id", block_id)

                            abs_x = (cx * 16) + x
                            abs_y = y
                            abs_z = (cz * 16) + z

                            tag = chunk.block_entities.get((x, y, z))
                            items_string = None
                            if tag:
                                if debug_containers:
                                    print(f"\n🧠 Block entity at ({abs_x}, {abs_y}, {abs_z}) in {dim_id}")
                                    print(f"   Block type: {block_id}")
                                    print(f"   Full tag: {tag}")
                                items_string = extract_item_names(tag, debug=debug_containers)
                                if debug_containers:
                                    if items_string:
                                        print(f"   ✅ Extracted items: {items_string}")
                                    else:
                                        print(f"   ⚠️ No items found or empty container.")

                            if debug_blocks:
                                print(f"🧱 Block @ ({abs_x}, {abs_y}, {abs_z}) = {block_id}")

                            cursor.execute("""
                                INSERT INTO blocks (chunk_id, abs_x, abs_y, abs_z, block_type_id, items)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (chunk_id, abs_x, abs_y, abs_z, block_type_id, items_string))

                total_chunks += 1
                if total_chunks % 50 == 0:
                    print(f"⏳ Processed {total_chunks} chunks...")
                    conn.commit()

            except Exception as e:
                print(f"⚠️ Error reading chunk ({cx}, {cz}) in {name}: {e}")

    conn.commit()
    conn.close()
    elapsed = time.time() - start_time
    print(f"\n✅ Finished. {total_chunks} chunks written to database.")
    print(f"⏱️ Time elapsed: {elapsed:.2f} seconds")

# --- Main ---
def main():
    args = parse_arguments()
    level = load_world(args.world_path)
    print("Available dimensions:", level.dimensions)
    analyze_chunks_to_db(
        level,
        args.db_path,
        debug_blocks=args.debug_blocks,
        debug_containers=args.debug_containers
    )
    level.close()

if __name__ == "__main__":
    main()
