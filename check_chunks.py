import amulet

world_path = r"WorldFile"
level = amulet.load_level(world_path)

print(level.level_wrapper.platform)
print(level.level_wrapper.version)