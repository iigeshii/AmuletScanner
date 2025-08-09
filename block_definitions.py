# block_definitions.py

OVERWORLD_NATURAL_BLOCKS = {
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
}
