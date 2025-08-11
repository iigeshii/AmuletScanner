import math

# ---- Per-dimension base locations ----
# Use block coordinates native to each dimension.
BASE_LOCATIONS = {
    "minecraft:overworld": {
        ("BLUE Base",   ("circle",    ((290, -4400), 800), 'blue')): "keep",
        ("Middle Town", ("circle",    ((290, -4900), 800), 'mediumvioletred')): "keep",
        ("PURPLE Base", ("circle",    ((290, -5400), 800), 'purple')): "keep",

        ("Gesh's Base", ("rectangle", ((8900, 2600), (8550, 2100)), 'orange')): "keep",
        ("Gesh's Base", ("circle",    ((8800, 2200), 300), 'orange')): "keep",
        ("Rose Base",   ("circle",    ((3492, -3327), 1000), 'darkgreen')): "keep",
        ("Poppie's Base", ("circle",  ((-1100, -700), 1000), 'turquoise')): "keep",
        ("Hiteshi's Base", ("circle", ((505, 315), 1000), 'chartreuse')): "keep",
        ("Bomberbird's Base", ("circle", ((1650, 100), 1000), 'limegreen')): "keep",
        ("How2Fall's Base", ("circle", ((-1520, 1420), 1000), 'gold')): "keep",
        ("Shmoops & Dara's Base", ("circle", ((360, 820), 1000), 'orchid')): "keep",
        ("Neko's Base", ("circle",    ((-400, -2350), 1000), 'slategray')): "keep",
        ("Warfburger's Base", ("circle", ((330, -840), 1000), 'indigo')): "keep",
        ("Trelly's Base", ("circle",   ((-1340, 450), 1000), 'teal')): "keep",
        ("Cozy Base", ("circle",       ((54, -5090), 1000), 'crimson')): "keep",
        ("Neon Base", ("circle",       ((-2993, -2463), 1000), 'deeppink')): "keep",

        ("Shops", ("circle", ((275, 350), 300), 'lightgreen')): "keep",
        ("Spawn", ("circle", ((5, 22), 300), 'cyan')): "keep",
        ("Gesh Trial Chamber Farm", ("circle", ((9480, 1871), 300), 'brown')): "keep",

        ("Mushroom Island", ("circle", ((16600, -5200), 2000), 'hotpink')): "process",
        ("Mushroom Island", ("circle", ((1728, 6552), 300), 'plum')): "keep",
        ("Poppie Frog Farm", ("circle", ((-4032, 10236), 300), 'gold')): "keep",
    },

    # Fill with Nether block coords (NOT 1:8’d overworld coords;
    # measure in the Nether directly). Add as needed:
    "minecraft:the_nether": {
        ("Gesh Portal",       ("circle", ((1097,  282), 128), 'orange')): "keep",
        ("Central Hub",       ("circle", ((   0,   32), 128), 'cyan')): "keep",
        ("Dragon Portal",     ("circle", ((  33,  -15), 128), 'violet')): "keep",
        ("Bank Portal",       ("circle", ((  36,  -55), 128), 'gold')): "keep",
        ("Blue Team Portal",  ("circle", ((  36, -549), 128), 'blue')): "keep",
        ("Middle Town Portal",("circle", ((  36, -612), 128), 'mediumvioletred')): "keep",
        ("Purple Team Portal",("circle", ((  37, -674), 128), 'purple')): "keep",
        ("Mushroom Island Portal", ("circle", ((2039, -626), 128), 'hotpink')): "keep",
        ("Hitesh Wither Farm",     ("circle", ((-1000, -4200), 128), 'chartreuse')): "keep",
        ("Poppie Frog Farm",       ("circle", (( -503,  1274), 128), 'gold')): "keep",
    },
    "minecraft:the_end": {
        # Example:
        # ("Spawn Island", ("circle", ((0, 0), 400), 'violet')): "keep",
    },
}

# ---- Per-dimension thresholds (in BLOCKS) ----
PRUNE_THRESHOLD = {
    "minecraft:overworld": 8000,
    "minecraft:the_nether": 8000,   # tweak to taste
    "minecraft:the_end": 12000,     # tweak to taste
}
KEEP_THRESHOLD = {
    "minecraft:overworld": 5000,
    "minecraft:the_nether": 5000,
    "minecraft:the_end": 5000,
}

def get_base_locations(dim_id: str):
    return BASE_LOCATIONS.get(dim_id, {})

def make_location_decision(cx: int, cz: int, dim_id: str):
    """
    Decide whether to prune, keep, or continue scanning based on *dimension-specific* location rules.
    cx, cz are chunk coords in the current dimension.
    """
    base_locations = get_base_locations(dim_id)
    keep_thr_blocks = KEEP_THRESHOLD.get(dim_id, 5000)
    prune_thr_blocks = PRUNE_THRESHOLD.get(dim_id, 8000)

    # chunk <-> block helpers
    def block_to_chunk(x, z):
        return (x // 16, z // 16)

    # 1) Check explicit keep/prune zones (rectangles/circles)
    for (name, location_info), status in base_locations.items():
        location_type, location_data, color = location_info

        if location_type == "rectangle":
            ((x1, z1), (x2, z2)) = location_data
            cx1, cz1 = block_to_chunk(x1, z1)
            cx2, cz2 = block_to_chunk(x2, z2)
            if min(cx1, cx2) <= cx <= max(cx1, cx2) and min(cz1, cz2) <= cz <= max(cz1, cz2):
                return status  # "keep" / "prune" / "process"

        elif location_type == "circle":
            (center, radius) = location_data
            cxc, czc = block_to_chunk(*center)
            dist_chunks = math.sqrt((cx - cxc) ** 2 + (cz - czc) ** 2)
            if dist_chunks <= radius / 16:
                return status

    # 2) Distance-based fallback (per-dimension thresholds)
    dist_chunks = math.sqrt(cx ** 2 + cz ** 2)
    if dist_chunks > (prune_thr_blocks / 16):
        return "prune"
    elif dist_chunks <= (keep_thr_blocks / 16):
        return "keep"

    # 3) In-between: let the rules/scan decide
    return None
