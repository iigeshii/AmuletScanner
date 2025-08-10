# block_definitions.py

OVERWORLD_NATURAL_BLOCKS = set([
    # --- Stone types ---
    "universal_minecraft:stone", "universal_minecraft:deepslate",
    "universal_minecraft:granite", "universal_minecraft:andesite", "universal_minecraft:diorite",
    "universal_minecraft:tuff", "universal_minecraft:smooth_basalt", "universal_minecraft:calcite",
    "universal_minecraft:raw_copper_block", "universal_minecraft:bedrock",

    # --- Dirt and gravel ---
    "universal_minecraft:gravel", "universal_minecraft:dirt", "universal_minecraft:clay",
    "universal_minecraft:grass_block", "universal_minecraft:podzol",

    # --- Air and fluids ---
    "universal_minecraft:air", "universal_minecraft:cave_air",
    "universal_minecraft:water", "universal_minecraft:lava",
    "universal_minecraft:bubble_column",

    # --- Lush cave vegetation ---
    "universal_minecraft:moss_block", "universal_minecraft:moss_carpet",
    "universal_minecraft:vine", "universal_minecraft:cave_vines", "universal_minecraft:cave_vines_plant",
    "universal_minecraft:azalea", "universal_minecraft:flowering_azalea",
    "universal_minecraft:small_dripleaf", "universal_minecraft:big_dripleaf",
    "universal_minecraft:spore_blossom",

    # --- Glow and dripstone features ---
    "universal_minecraft:glow_lichen",
    "universal_minecraft:dripstone_block", "universal_minecraft:pointed_dripstone",
    "universal_minecraft:big_dripleaf_stem",

    # --- Magma and infested blocks ---
    "universal_minecraft:magma_block",
    "universal_minecraft:infested_block", "universal_minecraft:infested_deepslate",

    # --- Ores ---
    "universal_minecraft:coal_ore", "universal_minecraft:deepslate_coal_ore",
    "universal_minecraft:iron_ore", "universal_minecraft:deepslate_iron_ore",
    "universal_minecraft:copper_ore", "universal_minecraft:deepslate_copper_ore",
    "universal_minecraft:gold_ore", "universal_minecraft:deepslate_gold_ore",
    "universal_minecraft:redstone_ore", "universal_minecraft:deepslate_redstone_ore",
    "universal_minecraft:lapis_ore", "universal_minecraft:deepslate_lapis_ore",
    "universal_minecraft:diamond_ore", "universal_minecraft:deepslate_diamond_ore",
    "universal_minecraft:emerald_ore", "universal_minecraft:obsidian",

    # --- Geode features ---
    "universal_minecraft:amethyst_block", "universal_minecraft:budding_amethyst",
    "universal_minecraft:medium_amethyst_bud",
    "universal_minecraft:amethyst_cluster",
    "universal_minecraft:large_amethyst_bud",
    "universal_minecraft:small_amethyst_bud",

    # --- Fallback/general vegetation ---
    "universal_minecraft:plant", "universal_minecraft:double_plant",
    "universal_minecraft:leaves", "universal_minecraft:log",

    # --- Ocean ---
    "universal_minecraft:sand",
    "universal_minecraft:seagrass",
    "universal_minecraft:tall_seagrass",
    "universal_minecraft:kelp",
    "universal_minecraft:kelp_plant",
    "universal_minecraft:bamboo",  # Bamboo is part of the world generation
    "universal_minecraft:fire",    # Fire is naturally generated in certain environments
    "universal_minecraft:podzol",  # Podzol is a naturally generated dirt block

    # --- Additional Blocks to Add ---
    "universal_minecraft:wheat",  # Wheat is part of the world generation and can be found in villages
    "universal_minecraft:wildflowers",  # Wildflowers are a part of world generation in certain biomes
    "universal_minecraft:wood",  # Wood is generated naturally in forests
    "universal_minecraft:suspicious_gravel",  # Suspicious gravel in the desert temple loot
    "universal_minecraft:sugar_cane",  # Sugar cane is part of world generation along water
    "universal_minecraft:snow",  # Snow is part of world generation in cold biomes
    "universal_minecraft:pumpkin",  # Pumpkins are naturally generated in plains and forest biomes

    # --- Special Blocks ---
    "universal_minecraft:raw_iron_block",  # New block for raw ore generation (iron)
    "universal_minecraft:red_mushroom",  # Red mushroom found in dark areas or swamp biomes
    "universal_minecraft:powder_snow",  # Powder snow generated in cold biomes
    "universal_minecraft:mossy_cobblestone",  # Naturally found in dungeons
    "universal_minecraft:hanging_roots",  # Found in the new mangrove biome
    "universal_minecraft:cobbled_deepslate",  # Found in the deep slate layers
    "universal_minecraft:cobblestone",  # Cobblestone generated when mining stone
    
    # --- Newly Added Blocks ---
    "universal_minecraft:leaf_litter",  # Fallen leaves from trees
    "universal_minecraft:sculk_vein",  # Sculk veins from the deep dark
    "universal_minecraft:sculk",  # Sculk block
    "universal_minecraft:cobweb",  # Cobweb, commonly found in caves
    "universal_minecraft:cocoa",  # Cocoa beans, used in crafting
    "universal_minecraft:melon",  # Melon, found in jungles and villages
    "universal_minecraft:sculk_sensor",  # Sculk sensor, used for redstone mechanics
    "universal_minecraft:sculk_catalyst",  # Sculk catalyst, found in the deep dark

    # --- Additional blocks from the new request ---
    "universal_minecraft:sandstone",  # Sandstone found in deserts and beaches
    "universal_minecraft:coral_block",  # Coral block found in underwater coral reefs
    "universal_minecraft:coral_fan",  # Coral fan found in underwater coral reefs
    "universal_minecraft:ice",  # Ice found in cold biomes
    "universal_minecraft:sea_pickle",  # Sea pickle found underwater
    "universal_minecraft:snow_block",  # Snow block found in cold biomes
    "universal_minecraft:packed_ice",  # Packed ice found in cold biomes
    "universal_minecraft:terracotta",  # Terracotta block from deserts and mesas
    "universal_minecraft:red_sand",  # Red sand found in deserts
    "universal_minecraft:mangrove_roots",  # Roots of mangrove trees
    "universal_minecraft:muddy_mangrove_roots",  # Muddy roots found in mangrove biomes
    "universal_minecraft:mud",  # Muddy roots found in mangrove biomes
    "universal_minecraft:mangrove_propagule",  # Mangrove sapling
    "universal_minecraft:sculk_shrieker",  # Sculk shrieker used for sculk mechanics
    "universal_minecraft:cactus",  # Cactus found in desert biomes
    "universal_minecraft:grass_path",  # Grass path block found in villages
    "universal_minecraft:coarse_dirt",  # Coarse dirt found in certain biomes
    "universal_minecraft:mushroom_stem",  # Mushroom stem found in mushroom biomes
    "universal_minecraft:lily_pad",  # Lily pad found in swamps and other bodies of water
    "universal_minecraft:mycelium",  # Mycelium found in mushroom biomes
    "universal_minecraft:brown_mushroom",  # Brown mushroom found in dark places
    "universal_minecraft:brown_mushroom_block",  # Brown mushroom block used for crafting
    "universal_minecraft:red_mushroom_block",  # Red mushroom block used for crafting
    "universal_minecraft:blue_ice",  # Blue ice found in cold biomes
    "universal_minecraft:pink_petals",  # Petals found in various biomes
    "universal_minecraft:prismarine",  # Prismarine block found underwater
    "universal_minecraft:prismarine_bricks",  # Prismarine bricks found underwater
    "universal_minecraft:dark_prismarine", # Dark prismarine found underwater
    "universal_minecraft:sponge", # Sponge block found underwater
    "universal_minecraft:sea_lantern:", # Sea lantern found underwater
    "universal_minecraft:gold_block", # Gold block used in crafting and decoration
    "universal_minecraft:bee_nest",  # Bee nest block found in forest biomes
    "universal_minecraft:beehive",  # Beehive block used for beekeeping
    "universal_minecraft:suspicious_sand",  # Suspicious sand found in desert temples
    "universal_minecraft:packed_mud",  # Packed mud found in warm biomes
    "universal_minecraft:beetroots",  # Beetroots found in villages and farms
    "universal_minecraft:rooted_dirt",  # Rooted dirt found near trees
    "universal_minecraft:carrots",  # Carrots found in villages and farms
    "universal_minecraft:mud_bricks",  # Mud bricks found in certain biomes
    "universal_minecraft:coal_block",  # Coal block used in crafting and mining
    "universal_minecraft:pumpkin_stem",  # Pumpkin stem found in farms
    "universal_minecraft:red_sandstone",  # Red sandstone found in desert biomes

    # usually not player placed.
    "universal_minecraft:bone_block",

    # not natural blocks: but definately not player placed
    "universal_minecraft:spawner"

])
