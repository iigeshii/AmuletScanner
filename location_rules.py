import math

# Base locations with both boxes (rectangles) and circles
# Format: { (name, (type, data)): "keep" or "prune" }
# type = "rectangle" or "circle", data = (coordinates for rectangle or center and radius for circle)
base_locations = {
    ("Gesh's Base", ("rectangle", ((8900, 2600), (8550, 2100)))): "keep",  # Example rectangular base
    ("BLUE Base",   ("circle",    ((-290, 4400), 800))): "keep",  # BLU Base at (-290, -4400) with 500 radius
    ("Middle Town", ("circle",    ((-290, 4900), 800))): "keep",  # Middle Town at (-290, 4900) with 500 radius
    ("PURPLE Base", ("circle",    ((-290, 5400), 800))): "keep",  # RED Base at (-290, 5400) with 500 radius

    # Add more base locations here as needed
}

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
    for name, (location_type, location_data) in base_locations.keys():
        if location_type == "rectangle":
            ((x1, z1), (x2, z2)) = location_data
            # Convert block coordinates to chunk coordinates
            chunk_x1, chunk_z1 = block_to_chunk(x1, z1)
            chunk_x2, chunk_z2 = block_to_chunk(x2, z2)

            # Check if the chunk is inside the rectangular box
            if min(chunk_x1, chunk_x2) <= cx <= max(chunk_x1, chunk_x2) and min(chunk_z1, chunk_z2) <= cz <= max(chunk_z1, chunk_z2):
                return base_locations[(name, (location_type, location_data))]  # Return "keep" or "prune"
        elif location_type == "circle":
            (center, radius) = location_data
            (cx_center, cz_center) = block_to_chunk(*center)  # Convert center to chunk coordinates
            distance = math.sqrt((cx - cx_center)**2 + (cz - cz_center)**2)
            # Check if the chunk is within the circle
            if distance <= radius / 16:  # Convert radius to chunks (divide by 16)
                return base_locations[(name, (location_type, location_data))]  # Return "keep" or "prune"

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
