
"""
find_items.py

Search a Bedrock world for specific item names across:
- block entities / containers in the world
- player-related LevelDB records (best-effort)
- ender-chest-related LevelDB records (best-effort)

Notes
-----
- World/container scanning uses Amulet to iterate chunks and inspect block entities.
- Player inventory / ender chest scanning is implemented as a raw Bedrock LevelDB scan.
  Bedrock player record layouts can vary by version/server tooling, so those modes are
  intentionally written as "best effort" and report the LevelDB key when a hit is found.
"""

from __future__ import annotations

import amulet
import argparse
import binascii
import json
import math
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

try:
    import amulet  # type: ignore
except Exception:  # pragma: no cover
    amulet = None

try:
    import plyvel  # type: ignore
except Exception:  # pragma: no cover
    plyvel = None

try:
    import amulet_nbt  # type: ignore
except Exception:  # pragma: no cover
    amulet_nbt = None


DIMENSION_MAP = {
    "overworld": "minecraft:overworld",
    "nether": "minecraft:the_nether",
    "end": "minecraft:the_end",
}

CONTAINER_NAME_HINTS = (
    "chest",
    "barrel",
    "shulker",
    "hopper",
    "dispenser",
    "dropper",
    "furnace",
    "smoker",
    "blast_furnace",
    "campfire",
    "brewing_stand",
    "lectern",
    "jukebox",
    "crafter",
    "decorated_pot",
    "ender_chest",
)


@dataclass
class ScanHit:
    source_type: str
    item_name: str
    count: Optional[int]
    location: Dict[str, Any]
    context: str
    details: Dict[str, Any]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search a Bedrock world for specific items in world containers and/or player data."
    )
    parser.add_argument("world_path", help="Path to the Bedrock world folder")
    parser.add_argument(
        "--dimension",
        choices=("overworld", "nether", "end"),
        required=True,
        help="Which dimension to scan for world-map containers (required).",
    )
    parser.add_argument(
        "--names",
        nargs="+",
        required=True,
        help="One or more item names to search for, e.g. dragon_egg nether_star beacon",
    )

    scope = parser.add_argument_group("scan scope")
    scope.add_argument("--scan-world", action="store_true", help="Scan placed containers / block entities in the selected dimension")
    scope.add_argument("--scan-inventories", action="store_true", help="Scan player-related Bedrock LevelDB records (best-effort)")
    scope.add_argument("--scan-ender-chests", action="store_true", help="Scan ender-chest/player-ender related Bedrock LevelDB records (best-effort)")
    scope.add_argument("--scan-all", action="store_true", help="Enable all scan scopes")

    world = parser.add_argument_group("world map scan options")
    world.add_argument("--start-x", type=int, default=0, help="World-map scan start X in block coordinates (default: 0)")
    world.add_argument("--start-z", type=int, default=0, help="World-map scan start Z in block coordinates (default: 0)")
    world.add_argument(
        "--max-width",
        type=int,
        default=None,
        help="Maximum square width to scan in blocks from the starting coordinate. Default: infinite / whole dimension.",
    )

    parser.add_argument("--output", choices=("text", "json"), default="text", help="Output format")
    parser.add_argument("--save-json", help="Optional path to also save hits as JSON")
    parser.add_argument("--include-empty", action="store_true", help="Include an explicit empty JSON array when no hits are found")
    return parser.parse_args()


def normalize_search_name(name: str) -> str:
    name = name.strip().lower()
    if ":" in name:
        name = name.split(":", 1)[1]
    return name


def normalize_found_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    name = name.strip().lower()
    if ":" in name:
        name = name.split(":", 1)[1]
    return name


def matches_target(value: str, targets: set[str]) -> Optional[str]:
    normalized = normalize_found_name(value)
    if normalized in targets:
        return normalized
    return None


def is_mapping_like(value: Any) -> bool:
    return hasattr(value, "items")


def is_sequence_like(value: Any) -> bool:
    return isinstance(value, (list, tuple))


def safe_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except Exception:
        return None


def scalar_value(value: Any) -> Any:
    for attr in ("py_data", "value", "py_int", "py_str", "py_float"):
        if hasattr(value, attr):
            try:
                return getattr(value, attr)
            except Exception:
                pass
    return value


def maybe_dict(value: Any) -> Optional[Dict[Any, Any]]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "items"):
        try:
            return dict(value.items())
        except Exception:
            return None
    return None


def maybe_list(value: Any) -> Optional[List[Any]]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    try:
        return list(value)
    except Exception:
        return None


def guess_item_name(node: Any) -> Optional[str]:
    node = scalar_value(node)
    mapping = maybe_dict(node)
    if mapping is None:
        return None

    candidate_keys = (
        "Name", "name", "id", "Id", "identifier", "Identifier",
        "Item", "item", "itemName", "item_name",
    )
    for key in candidate_keys:
        if key in mapping:
            value = scalar_value(mapping[key])
            if isinstance(value, str):
                return value
            nested_map = maybe_dict(value)
            if nested_map:
                for nested_key in ("Name", "name", "id", "identifier"):
                    if nested_key in nested_map and isinstance(scalar_value(nested_map[nested_key]), str):
                        return scalar_value(nested_map[nested_key])
    return None


def guess_item_count(node: Any) -> Optional[int]:
    node = scalar_value(node)
    mapping = maybe_dict(node)
    if mapping is None:
        return None
    for key in ("Count", "count", "CountByte", "amount", "Amount", "stackSize", "SlotCount"):
        if key in mapping:
            count = safe_int(scalar_value(mapping[key]))
            if count is not None:
                return count
    return None


def is_probable_item_node(node: Any) -> bool:
    return guess_item_name(node) is not None


def recurse_search(
    node: Any,
    targets: set[str],
    path: str,
    source_type: str,
    location: Dict[str, Any],
    context: str,
    hits: List[ScanHit],
    visited: set[int],
) -> None:
    if node is None:
        return
    node_id = id(node)
    if node_id in visited:
        return
    visited.add(node_id)

    direct_name = guess_item_name(node)
    if direct_name:
        matched = matches_target(direct_name, targets)
        if matched:
            hits.append(
                ScanHit(
                    source_type=source_type,
                    item_name=matched,
                    count=guess_item_count(node),
                    location=location,
                    context=context,
                    details={"path": path or "$", "raw_name": direct_name},
                )
            )

    node = scalar_value(node)

    mapping = maybe_dict(node)
    if mapping is not None:
        for key, value in mapping.items():
            child_path = f"{path}.{key}" if path else str(key)
            recurse_search(value, targets, child_path, source_type, location, context, hits, visited)
        return

    if is_sequence_like(node):
        for index, value in enumerate(node):
            child_path = f"{path}[{index}]"
            recurse_search(value, targets, child_path, source_type, location, context, hits, visited)
        return

    if isinstance(node, (str, bytes)):
        if isinstance(node, str):
            matched = matches_target(node, targets)
            if matched:
                hits.append(
                    ScanHit(
                        source_type=source_type,
                        item_name=matched,
                        count=None,
                        location=location,
                        context=context,
                        details={"path": path or "$", "raw_name": node},
                    )
                )


def chunk_in_requested_area(cx: int, cz: int, start_x: int, start_z: int, max_width: Optional[int]) -> bool:
    if max_width is None:
        return True
    chunk_min_x = cx * 16
    chunk_min_z = cz * 16
    chunk_max_x = chunk_min_x + 15
    chunk_max_z = chunk_min_z + 15

    area_end_x = start_x + max_width - 1
    area_end_z = start_z + max_width - 1

    overlaps_x = not (chunk_max_x < start_x or chunk_min_x > area_end_x)
    overlaps_z = not (chunk_max_z < start_z or chunk_min_z > area_end_z)
    return overlaps_x and overlaps_z


def block_entity_to_searchable_root(block_entity: Any) -> Any:
    for attr in ("nbt", "named_tag", "tag", "_nbt"):
        if hasattr(block_entity, attr):
            try:
                return getattr(block_entity, attr)
            except Exception:
                pass
    return block_entity


def scan_world(
    world_path: str,
    dimension_key: str,
    targets: set[str],
    start_x: int,
    start_z: int,
    max_width: Optional[int],
) -> List[ScanHit]:
    if amulet is None:
        raise RuntimeError("Amulet is not installed. Install amulet-core before using --scan-world.")

    dim_id = DIMENSION_MAP[dimension_key]
    level = amulet.load_level(world_path)
    hits: List[ScanHit] = []

    try:
        if dim_id not in level.dimensions:
            raise RuntimeError(f"Dimension {dim_id!r} was not found in the world.")

        chunk_coords = list(level.all_chunk_coords(dim_id))
        total_chunks = 0

        for cx, cz in chunk_coords:
            if not chunk_in_requested_area(cx, cz, start_x, start_z, max_width):
                continue

            total_chunks += 1
            try:
                chunk = level.get_chunk(cx, cz, dimension=dim_id)
            except Exception:
                continue

            for (bx, by, bz), block_entity in chunk.block_entities.items():
                entity_name = f"{getattr(block_entity, 'namespace', 'minecraft')}:{getattr(block_entity, 'base_name', 'unknown')}"
                context = "world_container" if any(hint in entity_name for hint in CONTAINER_NAME_HINTS) else "world_block_entity"
                location = {
                    "dimension": dimension_key,
                    "chunk_x": cx,
                    "chunk_z": cz,
                    "x": bx,
                    "y": by,
                    "z": bz,
                }
                root = block_entity_to_searchable_root(block_entity)
                recurse_search(root, targets, "", "world", location, context, hits, set())

        return hits
    finally:
        try:
            level.close()
        except Exception:
            pass


def open_leveldb(world_path: str):
    if plyvel is None:
        raise RuntimeError("plyvel is not installed. Install plyvel before using --scan-inventories or --scan-ender-chests.")
    db_path = os.path.join(world_path, "db")
    if not os.path.isdir(db_path):
        raise RuntimeError(f"Could not find Bedrock LevelDB folder at: {db_path}")
    return plyvel.DB(db_path, create_if_missing=False)


def decode_possible_nbt(payload: bytes) -> Any:
    if amulet_nbt is None:
        return None

    # Try a few common parse paths. Bedrock payloads vary.
    parsers = []
    for attr_name in ("load", "from_bytes", "read_nbt", "parse_nbt"):
        fn = getattr(amulet_nbt, attr_name, None)
        if fn:
            parsers.append((attr_name, fn))

    for _, fn in parsers:
        for kwargs in ({}, {"little_endian": True}, {"compressed": False}, {"little_endian": True, "compressed": False}):
            try:
                return fn(payload, **kwargs)
            except TypeError:
                try:
                    return fn(payload)
                except Exception:
                    pass
            except Exception:
                pass
    return None


def classify_db_record(key: bytes, payload: bytes) -> str:
    key_text = key.decode("utf-8", errors="ignore").lower()
    payload_text = payload[:512].decode("utf-8", errors="ignore").lower()

    if "ender" in key_text or "ender" in payload_text:
        return "ender_chest"
    if "inventory" in key_text or "inventory" in payload_text:
        return "inventory"
    if "player" in key_text or "local_player" in key_text:
        return "player_record"
    return "unknown"


def raw_binary_search(payload: bytes, targets: set[str]) -> List[str]:
    text = payload.decode("utf-8", errors="ignore").lower()
    found: List[str] = []
    for target in targets:
        if target in text:
            found.append(target)
    return found


def scan_leveldb_records(
    world_path: str,
    targets: set[str],
    want_inventories: bool,
    want_ender_chests: bool,
) -> List[ScanHit]:
    db = open_leveldb(world_path)
    hits: List[ScanHit] = []

    try:
        for key, value in db:
            record_type = classify_db_record(key, value)

            if record_type == "ender_chest" and not want_ender_chests:
                continue
            if record_type in ("inventory", "player_record") and not want_inventories:
                continue
            if record_type == "unknown" and not (want_inventories or want_ender_chests):
                continue

            key_hex = binascii.hexlify(key).decode("ascii")
            key_text = key.decode("utf-8", errors="ignore")

            root = decode_possible_nbt(value)
            if root is not None:
                recurse_search(
                    root,
                    targets,
                    "",
                    "leveldb",
                    {"db_key_hex": key_hex, "db_key_text": key_text},
                    record_type,
                    hits,
                    set(),
                )
                continue

            # Fallback to string search when structured decoding is unavailable.
            for matched in raw_binary_search(value, targets):
                context = record_type
                if context == "unknown":
                    if matched and want_ender_chests and "ender" in key_text.lower():
                        context = "ender_chest"
                    elif matched and want_inventories:
                        context = "player_record"

                if context == "ender_chest" and not want_ender_chests:
                    continue
                if context in ("inventory", "player_record", "unknown") and not want_inventories and context != "ender_chest":
                    continue

                hits.append(
                    ScanHit(
                        source_type="leveldb",
                        item_name=matched,
                        count=None,
                        location={"db_key_hex": key_hex, "db_key_text": key_text},
                        context=context,
                        details={"note": "Matched in raw LevelDB payload; structured NBT decode was unavailable."},
                    )
                )
        return hits
    finally:
        try:
            db.close()
        except Exception:
            pass


def validate_scope(args: argparse.Namespace) -> Tuple[bool, bool, bool]:
    scan_world_flag = args.scan_world or args.scan_all
    scan_inv_flag = args.scan_inventories or args.scan_all
    scan_ender_flag = args.scan_ender_chests or args.scan_all

    if not any((scan_world_flag, scan_inv_flag, scan_ender_flag)):
        raise SystemExit("Choose at least one scope: --scan-world, --scan-inventories, --scan-ender-chests, or --scan-all")
    return scan_world_flag, scan_inv_flag, scan_ender_flag


def summarize_hits(hits: List[ScanHit]) -> Dict[str, Any]:
    by_item: Dict[str, int] = defaultdict(int)
    by_context: Dict[str, int] = defaultdict(int)

    for hit in hits:
        by_item[hit.item_name] += hit.count if hit.count is not None else 1
        by_context[hit.context] += 1

    return {
        "total_hits": len(hits),
        "items": dict(sorted(by_item.items())),
        "contexts": dict(sorted(by_context.items())),
    }


def print_text_report(hits: List[ScanHit]) -> None:
    if not hits:
        print("No matches found.")
        return

    print(f"Found {len(hits)} hit(s).\n")
    for index, hit in enumerate(hits, start=1):
        print(f"[{index}] {hit.item_name}")
        print(f"    source:   {hit.source_type}")
        print(f"    context:  {hit.context}")
        if hit.count is not None:
            print(f"    count:    {hit.count}")
        print(f"    location: {json.dumps(hit.location, ensure_ascii=False)}")
        if hit.details:
            print(f"    details:  {json.dumps(hit.details, ensure_ascii=False)}")
        print()


def main() -> int:
    args = parse_args()
    targets = {normalize_search_name(name) for name in args.names if normalize_search_name(name)}
    scan_world_flag, scan_inv_flag, scan_ender_flag = validate_scope(args)

    all_hits: List[ScanHit] = []

    if scan_world_flag:
        world_hits = scan_world(
            world_path=args.world_path,
            dimension_key=args.dimension,
            targets=targets,
            start_x=args.start_x,
            start_z=args.start_z,
            max_width=args.max_width,
        )
        all_hits.extend(world_hits)

    if scan_inv_flag or scan_ender_flag:
        db_hits = scan_leveldb_records(
            world_path=args.world_path,
            targets=targets,
            want_inventories=scan_inv_flag,
            want_ender_chests=scan_ender_flag,
        )
        all_hits.extend(db_hits)

    output_payload = {
        "summary": summarize_hits(all_hits),
        "hits": [asdict(hit) for hit in all_hits] if (all_hits or args.include_empty) else [],
    }

    if args.output == "json":
        print(json.dumps(output_payload, indent=2, ensure_ascii=False))
    else:
        summary = output_payload["summary"]
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        print()
        print_text_report(all_hits)

    if args.save_json:
        with open(args.save_json, "w", encoding="utf-8") as fp:
            json.dump(output_payload, fp, indent=2, ensure_ascii=False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
