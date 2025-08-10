import math

# Base locations with both boxes (rectangles) and circles
# Format: { (name, (type, data)): "keep" or "prune" }
# type = "rectangle" or "circle", data = (coordinates for rectangle or center and radius for circle)
base_locations = {
    ("BLUE Base",   ("circle",    ((290, -4400), 800), 'blue')): "keep",             # BLU Base at (-290, -4400) with 500 radius and color blue
    ("Middle Town", ("circle",    ((290, -4900), 800), 'mediumvioletred')): "keep",  # Middle Town at (-290, 4900) with 500 radius and color green
    ("PURPLE Base", ("circle",    ((290, -5400), 800), 'purple')): "keep",           # PURPLE Base at (-290, 5400) with 500 radius and color purple

    ("Gesh's Base", ("rectangle", ((8900, 2600), (8550, 2100)), 'orange')): "keep",     # Example rectangular base with color red
    ("Gesh's Base", ("circle",    ((8800, 2200), 300), 'orange')): "keep",             # GeshGiezel's Base at (8800, 2200) with 300 radius and color darkred
    ("Rose Base",   ("circle",    ((3495, -3275), 1000), 'darkgreen')): "keep",        # Rose Base at (3495, -3275) with 300 radius and color darkgreen
    ("Poppie's Base", ("circle",    ((-1100, -700), 1000), 'turquoise')): "keep",     # Bizzie (Poppie)'s Base at (-1100, -700) with 300 radius and color turquoise
    ("Hiteshi's Base", ("circle",    ((505, 315), 1000), 'chartreuse')): "keep",       # Hiteshi's Base at (505, 315) with 300 radius and color chartreuse
    ("Bomberbird's Base", ("circle",    ((1650, 100), 1000), 'limegreen')): "keep",    # Bomberbird248's Base at (1650, 100) with 300 radius and color limegreen
    ("How2Fall's Base", ("circle",    ((-1520, 1420), 1000), 'gold')): "keep",         # How2Fall's Base (Andereiriby & How2Fly) at (-1520, 1420) with 300 radius and color gold
    ("Shmoops & Dara's Base", ("circle",    ((360, 820), 1000), 'orchid')): "keep",   # ☆ & Dara's Base at (360, 820) with 300 radius and color orchid

    ("Neko's Base", ("circle",    ((-400, -2350), 1000), 'slategray')): "keep",       # Neko ko's Base at (-400, -2350) with 300 radius and color slategray
    ("Warfburger's Base", ("circle",    ((330, -840), 1000), 'indigo')): "keep",      # Warfburger's Base at (330, -840) with 300 radius and color indigo
    ("Trelly's Base", ("circle",    ((-1340, 450), 1000), 'teal')): "keep",           # Trelly's Base at (-1340, 450) with 300 radius and color teal
    ("Cozy Base", ("circle",    ((54, -5090), 1000), 'crimson')): "keep",           # Trelly's Base at (-1340, 450) with 300 radius and color teal

    # New Locations for shops and spawn
    ("Shops", ("circle", ((275, 350), 300), 'lightgreen')): "keep",  # Shops at (275, 350) with 300 radius and lightgreen color
    ("Spawn", ("circle", ((5, 22), 300), 'cyan')): "keep",          # Spawn at (5, 22) with 300 radius and cyan color
    ("Gesh Trial Chamber Farm", ("circle", ((9480, 1871), 300), 'brown')): "keep",          # Spawn at (5, 22) with 300 radius and cyan color

    # Mushroom Island
    ("Mushroom Island", ("circle", ((16600, -5200), 2000), 'hotpink')): "process",  # Mushroom Island at (-6000, -6000) with 1000 radius and brown color
    ("Mushroom Island", ("circle", ((1728, 6552), 300), 'plum')): "keep",  # Mushroom Island at (-6000, -6000) with 1000 radius and brown color
    ("Poppie Frog Farm", ("circle", ((-4032, 10236), 300), 'gold')): "keep",  # Mushroom Island at (-6000, -6000) with 1000 radius and brown color
    # Add more base locations here as needed
}

# predefined_colors = [
#     'darkblue', 'darkorange', 'darkviolet', 'forestgreen', 'saddlebrown', '', 
#     'gold', 'turquoise', 'darkred', 'darkgray', 'indigo', 'crimson', 'springgreen', 
#     'deepskyblue', 'mediumvioletred', 'lightseagreen', 'slateblue', 'orchid', 
#     'plum', 'limegreen', 'teal'
# ]

# Constants for pruning decision thresholds
PRUNE_THRESHOLD = 8000  # Prune chunks farther than this distance in blocks
KEEP_THRESHOLD = 5000  # Keep chunks closer than this distance in blocks

def make_location_decision(cx, cz):
    """
    Decides whether to prune, keep, or continue scanning based on location rules.
    This function first checks if the chunk is inside a base location (either rectangle or circle)
    before applying the distance-based rule.

    Parameters:
        cx (int): The X coordinate of the chunk.
        cz (int): The Z coordinate of the chunk.

    Returns:
        str: One of "prune" or "keep" to control the chunk processing.
    """
    # Convert base location coordinates (in block coordinates) to chunk coordinates
    def block_to_chunk(x, z):
        return (x // 16, z // 16)

    # Check if the chunk is inside one of the base location boxes or circles
    for (name, location_info), status in base_locations.items():  # Correct unpacking of base_locations items
        location_type, location_data, color = location_info  # Extract location type, data, and color
        
        if location_type == "rectangle":
            ((x1, z1), (x2, z2)) = location_data
            # Convert block coordinates to chunk coordinates
            chunk_x1, chunk_z1 = block_to_chunk(x1, z1)
            chunk_x2, chunk_z2 = block_to_chunk(x2, z2)

            # Check if the chunk is inside the rectangular box
            if min(chunk_x1, chunk_x2) <= cx <= max(chunk_x1, chunk_x2) and min(chunk_z1, chunk_z2) <= cz <= max(chunk_z1, chunk_z2):
                return status  # Return "keep" or "prune"
        elif location_type == "circle":
            (center, radius) = location_data
            (cx_center, cz_center) = block_to_chunk(*center)  # Convert center to chunk coordinates
            distance = math.sqrt((cx - cx_center)**2 + (cz - cz_center)**2)
            # Check if the chunk is within the circle
            if distance <= radius / 16:  # Convert radius to chunks (divide by 16)
                return status  # Return "keep" or "prune"

    # If not inside any base location, apply distance-based rule
    distance = math.sqrt(cx**2 + cz**2)

    # Prune chunks that are farther than the PRUNE_THRESHOLD (in blocks)
    if distance > PRUNE_THRESHOLD / 16:
        return "prune"
    
    # Keep chunks within the KEEP_THRESHOLD (in blocks)
    elif distance <= KEEP_THRESHOLD / 16:
        return "keep"
    
    # For chunks in between, continue processing (implicitly)
    return None  # No explicit "continue" needed; simply no decision to prune or keep
