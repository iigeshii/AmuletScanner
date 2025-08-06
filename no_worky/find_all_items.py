import argparse
import sqlite3

# --- Argument Parsing ---
def parse_arguments():
    parser = argparse.ArgumentParser(description="Find all instances of items in the Minecraft world database.")
    parser.add_argument("db_path", help="Path to the SQLite database")
    parser.add_argument("item_id", nargs="?", default=None, help="The item ID to search for, e.g. minecraft:diamond (leave blank to show all)")
    parser.add_argument("--debug", action="store_true", help="Print debug information about the database structure and contents")
    return parser.parse_args()

# --- Debugging Info ---
def debug_database(cursor):
    print("\n📊 Debugging Database Contents:")

    cursor.execute("SELECT COUNT(*) FROM item_types")
    print(f"🔹 item_types count: {cursor.fetchone()[0]}")

    cursor.execute("SELECT COUNT(*) FROM items")
    print(f"🔹 items count: {cursor.fetchone()[0]}")

    cursor.execute("SELECT COUNT(*) FROM chunks")
    print(f"🔹 chunks count: {cursor.fetchone()[0]}")

    cursor.execute("SELECT item_id FROM item_types LIMIT 5")
    print("🔹 First few item_types:")
    for row in cursor.fetchall():
        print("   -", row[0])

    cursor.execute("SELECT * FROM items LIMIT 3")
    rows = cursor.fetchall()
    if rows:
        print("🔹 Example rows from items table:")
        for row in rows:
            print("   -", row)
    else:
        print("🔹 No rows found in items table.")

# --- Query Database ---
def find_item_occurrences(db_path, item_id, debug=False):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if debug:
        debug_database(cursor)

    if item_id:
        cursor.execute("SELECT id FROM item_types WHERE item_id = ?", (item_id,))
        item_type_row = cursor.fetchone()
        if not item_type_row:
            print(f"❌ No instances of '{item_id}' found.")
            return
        item_type_id = item_type_row[0]

        query = """
        SELECT c.dimension, c.chunk_x, c.chunk_z, i.container_x, i.container_y, i.container_z, i.item_path, t.item_id
        FROM items i
        JOIN chunks c ON i.chunk_id = c.id
        JOIN item_types t ON i.item_type_id = t.id
        WHERE i.item_type_id = ?
        ORDER BY c.dimension, c.chunk_x, c.chunk_z
        """
        results = cursor.execute(query, (item_type_id,)).fetchall()
    else:
        query = """
        SELECT c.dimension, c.chunk_x, c.chunk_z, i.container_x, i.container_y, i.container_z, i.item_path, t.item_id
        FROM items i
        JOIN chunks c ON i.chunk_id = c.id
        JOIN item_types t ON i.item_type_id = t.id
        ORDER BY t.item_id, c.dimension, c.chunk_x, c.chunk_z
        """
        results = cursor.execute(query).fetchall()

    conn.close()

    if not results:
        print("❌ No item entries found in the database.")
        return

    print(f"🔍 Found {len(results)} item entries:\n")
    for dim, cx, cz, x, y, z, path, found_item in results:
        print(f"  - {found_item} @ Dimension: {dim}, Chunk: ({cx}, {cz}), Block: ({x}, {y}, {z}), Path: {path}")

# --- Main ---
def main():
    args = parse_arguments()
    find_item_occurrences(args.db_path, args.item_id, args.debug)

if __name__ == "__main__":
    main()
