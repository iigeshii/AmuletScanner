"""
scan_barn.py

Scan the sorting barn chests in a Minecraft Bedrock world and output
actual_inventory.csv showing what is physically in each chest.

For each ChestID in chest_coords.csv, reads both halves of the double chest,
recurses into any shulker boxes found, and aggregates item counts.

Usage:
    python scan_barn.py <world_path> [--coords chest_coords.csv] [--out actual_inventory.csv]

Output columns:
    ChestID, ItemName, TotalCount, DirectCount, ShulkerCount
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

try:
    import amulet
except ImportError:
    amulet = None

DIMENSION = "minecraft:overworld"

SHULKER_IDS = {
    "minecraft:shulker_box", "minecraft:white_shulker_box", "minecraft:orange_shulker_box",
    "minecraft:magenta_shulker_box", "minecraft:light_blue_shulker_box", "minecraft:yellow_shulker_box",
    "minecraft:lime_shulker_box", "minecraft:pink_shulker_box", "minecraft:gray_shulker_box",
    "minecraft:light_gray_shulker_box", "minecraft:cyan_shulker_box", "minecraft:purple_shulker_box",
    "minecraft:blue_shulker_box", "minecraft:brown_shulker_box", "minecraft:green_shulker_box",
    "minecraft:red_shulker_box", "minecraft:black_shulker_box",
}


# ---------------------------------------------------------------------------
# NBT helpers — handle amulet_nbt wrapper objects gracefully
# ---------------------------------------------------------------------------

def scalar(v: Any) -> Any:
    # py_str / py_int / py_float cover amulet_nbt v2 scalar tags
    for attr in ("py_data", "py_str", "py_int", "py_float", "py_bool"):
        if hasattr(v, attr):
            try:
                return getattr(v, attr)
            except Exception:
                pass
    # .tag unwraps NamedTag → root TAG_Compound (v2 non-deprecated path)
    if hasattr(v, "tag"):
        try:
            inner = v.tag
            if inner is not v:
                return inner
        except Exception:
            pass
    # .value is the deprecated fallback
    if hasattr(v, "value"):
        try:
            return v.value
        except Exception:
            pass
    return v


def nbt_dict(v: Any) -> Optional[Dict]:
    v = scalar(v)
    if isinstance(v, dict):
        return v
    if hasattr(v, "items"):
        try:
            return dict(v.items())
        except Exception:
            pass
    return None


def nbt_list(v: Any) -> Optional[List]:
    v = scalar(v)
    if isinstance(v, (list, tuple)):
        return list(v)
    try:
        return list(v)
    except Exception:
        return None


def nbt_str(d: Dict, key: str) -> Optional[str]:
    v = d.get(key)
    if v is None:
        return None
    v = scalar(v)
    return v if isinstance(v, str) else None


def nbt_int(d: Dict, key: str) -> Optional[int]:
    v = d.get(key)
    if v is None:
        return None
    try:
        return int(scalar(v))
    except Exception:
        return None


def get_nbt_root(block_entity: Any) -> Optional[Dict]:
    """
    Unwrap a block entity to its NBT compound dict.
    Handles amulet BlockEntity → NamedTag → TAG_Compound chain.
    Bedrock stores actual block entity data inside a 'utags' sub-compound,
    so we unwrap that automatically.
    """
    # BlockEntity.nbt is a NamedTag; unwrap via .tag (v2) or .value (v1)
    root = None
    for be_attr in ("nbt", "named_tag", "_nbt"):
        if hasattr(block_entity, be_attr):
            try:
                named_tag = getattr(block_entity, be_attr)
                for inner_attr in ("tag", "value"):
                    if hasattr(named_tag, inner_attr):
                        try:
                            compound = getattr(named_tag, inner_attr)
                            if compound is not named_tag:
                                d = nbt_dict(compound)
                                if d is not None:
                                    root = d
                                    break
                        except Exception:
                            pass
                if root is None:
                    root = nbt_dict(named_tag)
            except Exception:
                pass
        if root is not None:
            break

    if root is None:
        root = nbt_dict(block_entity)

    # Bedrock wraps actual block entity fields (Items, etc.) under 'utags'
    if root is not None and "utags" in root:
        inner = nbt_dict(root.get("utags"))
        if inner is not None:
            return inner

    return root


def dump_nbt_structure(v: Any, depth: int = 0, max_depth: int = 4) -> str:
    """Recursively describe an NBT object for debugging."""
    indent = "  " * depth
    if depth > max_depth:
        return f"{indent}..."
    t = type(v).__name__
    if hasattr(v, "items"):
        try:
            keys = list(v.keys()) if hasattr(v, "keys") else [k for k, _ in v.items()]
            return f"{indent}{t} keys={keys}"
        except Exception:
            pass
    if hasattr(v, "tag"):
        try:
            inner = v.tag
            return f"{indent}{t}.tag → {dump_nbt_structure(inner, depth+1, max_depth)}"
        except Exception:
            pass
    if hasattr(v, "value"):
        try:
            return f"{indent}{t}.value → {repr(v.value)[:120]}"
        except Exception:
            pass
    return f"{indent}{t} = {repr(v)[:120]}"


# ---------------------------------------------------------------------------
# Item extraction
# ---------------------------------------------------------------------------

def is_shulker(name: str) -> bool:
    return name in SHULKER_IDS or "shulker_box" in name


def extract_items(nbt_root: Dict, in_shulker: bool = False) -> List[Tuple[str, int, bool]]:
    """
    Walk the Items list of a block entity NBT compound.
    Returns list of (item_name, count, in_shulker) tuples.
    Shulker boxes found at the top level are recursed into rather than counted directly.
    """
    results: List[Tuple[str, int, bool]] = []

    items_list = nbt_list(nbt_root.get("Items"))
    if not items_list:
        return results

    for raw in items_list:
        item = nbt_dict(raw)
        if item is None:
            continue

        name = nbt_str(item, "Name")
        if not name:
            continue

        count = nbt_int(item, "Count") or 1

        if not in_shulker and is_shulker(name):
            # Recurse into the shulker's stored inventory
            tag = nbt_dict(item.get("tag"))
            if tag:
                results.extend(extract_items(tag, in_shulker=True))
            # The shulker box itself is not counted — it's just a container
        else:
            results.append((name, count, in_shulker))

    return results


# ---------------------------------------------------------------------------
# Chunk / block-entity lookup
# ---------------------------------------------------------------------------

def block_entity_at(chunk: Any, world_x: int, world_y: int, world_z: int) -> Optional[Any]:
    """
    Find the block entity at absolute world coordinates within an already-loaded chunk.
    Tries direct key match first (covers both absolute and local coord storage),
    then falls back to matching the x/y/z fields inside the NBT itself.
    """
    local_x = world_x % 16   # Python % is always non-negative for positive divisor
    local_z = world_z % 16

    for pos, be in chunk.block_entities.items():
        px, py, pz = pos
        if (px == world_x and py == world_y and pz == world_z):
            return be
        if (px == local_x and py == world_y and pz == local_z):
            return be

    # Last resort: match by x/y/z stored in the NBT compound
    for _, be in chunk.block_entities.items():
        root = get_nbt_root(be)
        if root and nbt_int(root, "x") == world_x and nbt_int(root, "y") == world_y and nbt_int(root, "z") == world_z:
            return be

    return None


def is_chest_entity(be: Any) -> bool:
    name = (getattr(be, "base_name", "") or "").lower()
    if "chest" in name:
        return True
    root = get_nbt_root(be)
    if root:
        be_id = (nbt_str(root, "id") or "").lower()
        if "chest" in be_id:
            return True
    return False


def find_paired_chest(
    level: Any,
    primary_chunk: Any,
    cx: int,
    cz: int,
    world_x: int,
    world_y: int,
    world_z: int,
    known_coords: set,
) -> Optional[Any]:
    """
    Locate the adjacent half of a double chest by checking all four horizontal neighbours.
    Skips any neighbour whose coordinate is in known_coords — those are separate mapped
    chest slots, not the paired half of this one.
    Returns the block entity of the paired half, or None if not found.
    """
    for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nx, nz = world_x + dx, world_z + dz
        if (nx, world_y, nz) in known_coords:
            continue
        ncx, ncz = nx // 16, nz // 16
        try:
            chunk = primary_chunk if (ncx == cx and ncz == cz) else level.get_chunk(ncx, ncz, dimension=DIMENSION)
            be = block_entity_at(chunk, nx, world_y, nz)
            if be is not None and is_chest_entity(be):
                return be
        except Exception:
            continue
    return None


# ---------------------------------------------------------------------------
# Main scan logic
# ---------------------------------------------------------------------------

def read_coords(coords_path: str) -> List[Dict]:
    entries = []
    with open(coords_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entries.append({
                "chest_id": row["ChestID"],
                "x": int(row["X"]),
                "y": int(row["Y"]),
                "z": int(row["Z"]),
            })
    return entries


def scan_barn(
    world_path: str,
    coords_path: str,
    debug: bool = False,
) -> Dict[str, List[Tuple[str, int, bool]]]:
    if amulet is None:
        raise RuntimeError("amulet-core is not installed.")

    entries = read_coords(coords_path)
    known_coords = {(e["x"], e["y"], e["z"]) for e in entries}
    level = amulet.load_level(world_path)
    results: Dict[str, List[Tuple[str, int, bool]]] = {}
    total = len(entries)
    not_found = 0

    try:
        for i, entry in enumerate(entries, 1):
            chest_id = entry["chest_id"]
            wx, wy, wz = entry["x"], entry["y"], entry["z"]
            cx, cz = wx // 16, wz // 16

            print(f"\r  [{i:>3}/{total}] {chest_id:<8} ({wx:>6}, {wy}, {wz:>6})", end="", flush=True)

            items: List[Tuple[str, int, bool]] = []
            try:
                chunk = level.get_chunk(cx, cz, dimension=DIMENSION)

                if debug and i == 1:
                    print(f"\n\n--- DEBUG: chunk {cx},{cz} has {len(chunk.block_entities)} block entities ---")
                    for pos, be in list(chunk.block_entities.items())[:5]:
                        print(f"  pos={pos}  type={type(be).__name__}  base_name={getattr(be,'base_name','?')}")
                        for be_attr in ("nbt", "named_tag", "_nbt"):
                            if hasattr(be, be_attr):
                                raw = getattr(be, be_attr)
                                print(f"    .{be_attr}: {dump_nbt_structure(raw)}")
                                if hasattr(raw, "tag"):
                                    print(f"    .{be_attr}.tag: {dump_nbt_structure(raw.tag)}")
                                    inner = nbt_dict(raw.tag)
                                    if inner and "utags" in inner:
                                        utags = nbt_dict(inner.get("utags"))
                                        if utags:
                                            print(f"    .nbt.tag['utags'] keys: {list(utags.keys())}")
                                break
                    print()

                primary = block_entity_at(chunk, wx, wy, wz)
                if primary is not None:
                    root = get_nbt_root(primary)
                    if root is not None:
                        items.extend(extract_items(root))
                        if debug and i == 1:
                            print(f"  DEBUG root keys: {list(root.keys())}")
                            items_raw = root.get("Items")
                            items_list = nbt_list(items_raw) if items_raw is not None else []
                            print(f"  DEBUG Items tag type: {type(items_raw).__name__}, slot count: {len(items_list) if items_list else 0}")
                            if items_list:
                                print(f"  DEBUG first slot raw: {items_list[0]}")
                                first = nbt_dict(items_list[0])
                                if first:
                                    print(f"  DEBUG first slot keys: {list(first.keys())}")
                            print(f"  DEBUG items extracted: {items[:5]}")
                else:
                    not_found += 1
                    print(f"\n  WARNING: no block entity at {wx},{wy},{wz} ({chest_id})", flush=True)

                paired = find_paired_chest(level, chunk, cx, cz, wx, wy, wz, known_coords)
                if paired is not None:
                    root2 = get_nbt_root(paired)
                    if root2 is not None:
                        items.extend(extract_items(root2))

            except Exception as e:
                print(f"\n  ERROR reading {chest_id}: {e}", flush=True)

            results[chest_id] = items

    finally:
        print()
        if not_found:
            print(f"  WARNING: {not_found} chest coordinates had no block entity.")
        try:
            level.close()
        except Exception:
            pass

    return results


def aggregate(raw: Dict[str, List[Tuple[str, int, bool]]]) -> List[Dict]:
    rows = []
    for chest_id, items in sorted(raw.items()):
        counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"direct": 0, "shulker": 0})
        for name, count, in_shulker in items:
            key = "shulker" if in_shulker else "direct"
            counts[name][key] += count
        for name, c in sorted(counts.items()):
            rows.append({
                "ChestID": chest_id,
                "ItemName": name,
                "TotalCount": c["direct"] + c["shulker"],
                "DirectCount": c["direct"],
                "ShulkerCount": c["shulker"],
            })
    return rows


def write_csv(rows: List[Dict], out_path: str) -> None:
    fields = ["ChestID", "ItemName", "TotalCount", "DirectCount", "ShulkerCount"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan sorting barn chests and write actual_inventory.csv")
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument("--coords", default="chest_coords.csv",
                        help="Path to chest_coords.csv (default: chest_coords.csv)")
    parser.add_argument("--debug", action="store_true",
                        help="Dump NBT structure of the first chest and exit (diagnose parsing issues)")
    parser.add_argument("--out", default="actual_inventory.csv",
                        help="Output CSV path (default: actual_inventory.csv)")
    args = parser.parse_args()

    if not os.path.isdir(args.world_path):
        print(f"ERROR: world path not found: {args.world_path}", file=sys.stderr)
        return 1
    if not os.path.isfile(args.coords):
        print(f"ERROR: coords file not found: {args.coords}", file=sys.stderr)
        return 1

    print(f"World:  {args.world_path}")
    print(f"Coords: {args.coords}")
    print(f"Output: {args.out}")
    print()

    raw = scan_barn(args.world_path, args.coords, debug=args.debug)
    if args.debug:
        print("\n(Debug mode — no CSV written)")
        return 0
    rows = aggregate(raw)
    write_csv(rows, args.out)

    total_chests = len(raw)
    empty_chests = sum(1 for items in raw.values() if not items)
    print(f"Scanned {total_chests} chests → {len(rows)} item rows written to {args.out}")
    if empty_chests:
        print(f"  ({empty_chests} chests were empty or not found)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
