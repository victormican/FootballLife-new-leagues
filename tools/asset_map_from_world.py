import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import giga_visuals as G

world = sys.argv[1]
plan = sys.argv[2]
teams, leagues = G.map_from_world(plan, world)
path = os.path.join(world, G.MAP_FILE)
if os.path.isfile(path):
    os.replace(path, path + ".before-name-map")
with open(path, "w", encoding="utf-8") as f:
    json.dump({"teams": teams, "leagues": leagues}, f, ensure_ascii=False)
print("map written", path)
print("carried", G.carry(world, visual_map=path))
