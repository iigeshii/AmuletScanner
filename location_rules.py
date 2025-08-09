# location_rules.py

import math

def make_location_decision(cx, cz):
    """
    Decides whether to prune, keep, or continue scanning based on location rules.
    
    Parameters:
        cx (int): The X coordinate of the chunk.
        cz (int): The Z coordinate of the chunk.
    
    Returns:
        str: One of "prune", "keep", or "continue" to control the chunk processing.
    """
    # Calculate the distance from the origin (0, 0) in the Overworld
    distance = math.sqrt(cx**2 + cz**2)

    # Prune chunks that are farther than 9000 blocks from the origin
    if distance > 9000/16:
        return "prune"
    # Keep chunks within 6000 blocks of the origin
    elif distance <= 6000/16:
        return "keep"
    # For chunks between 6000 and 9000 blocks, continue the regular scanning process
    else:
        return "continue"
