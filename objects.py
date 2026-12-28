# -*- coding: utf-8 -*-
"""Деревья-объекты: кубики с цветом коры."""

import random

TREES = {
    "ель":       dict(char="□", color=94,  biomes=("forest", "mountains"), max_size=3, density=0.22),
    "сосна":     dict(char="□", color=130, biomes=("forest",), max_size=3, density=0.22),
    "дуб":       dict(char="□", color=59,  biomes=("forest", "plains"), max_size=3, density=0.08),
    "берёза":    dict(char="□", color=231, biomes=("forest", "plains"), max_size=2, density=0.08),
    "орешник":   dict(char="□", color=240, biomes=("forest",), max_size=1, density=0.22),
    "клён":      dict(char="□", color=137, biomes=("forest",), max_size=2, density=0.22),
    "осина":     dict(char="□", color=244, biomes=("forest", "swamp", "plains"), max_size=2, density=0.12),
    "рябина":    dict(char="□", color=137, biomes=("forest",), max_size=1, density=0.22),
    "кедр":      dict(char="□", color=94,  biomes=("mountains",), max_size=3, density=0.10),
    "акация":    dict(char="□", color=240, biomes=("desert",), max_size=2, density=0.03),
    "пальма":    dict(char="□", color=130, biomes=("coast",), max_size=3, density=0.06),
    "ива":       dict(char="□", color=137, biomes=("swamp", "coast"), max_size=1, density=0.12),
    "тополь":    dict(char="□", color=59,  biomes=("swamp", "coast"), max_size=1, density=0.12),
    "тик":       dict(char="□", color=130, biomes=("coast",), max_size=2, density=0.06),
    "красное":   dict(char="□", color=124, biomes=("coast",), max_size=3, density=0.06),
}

SHORE_TREES = {"ива", "тополь", "пальма"}
MIN_TREE_DIST = 3
SPAWN_CLEAR = 4


def generate_trees(world, key):
    bx, by, ax, ay, lx, ly = key
    bkey = world.biome_at(bx, by)
    species = [name for name, t in TREES.items() if bkey in t["biomes"]]
    if not species:
        return {}
    
    seed = world.seed_c ^ (bx * 10007 + by * 101 + ax * 31 + ay * 7 + lx * 13 + ly * 17)
    rng = random.Random(seed)
    
    trees = {}
    occupied = set()
    entrance = world.entrance_by_cell.get(key)
    ex, ey = entrance[:2] if entrance else (None, None)
    spawn_x, spawn_y = 30, 15
    
    attempts = 0
    while attempts < 500:
        attempts += 1
        x = rng.randrange(0, 60)
        y = rng.randrange(0, 30)
        
        if abs(x - spawn_x) <= SPAWN_CLEAR and abs(y - spawn_y) <= SPAWN_CLEAR:
            continue
        if entrance and abs(x - ex) <= 1 and abs(y - ey) <= 1:
            continue
        
        v = world.water.paint_cell(key, 0, 0)[0][y][x]
        if v and (v & 3) in (1, 2):
            continue
        if (x, y) in world.river_index.get(key, set()):
            continue
        
        too_close = False
        for (tx, ty) in occupied:
            if abs(x - tx) < MIN_TREE_DIST and abs(y - ty) < MIN_TREE_DIST:
                too_close = True
                break
        if too_close:
            continue
        
        species_name = rng.choice(species)
        spec = TREES[species_name]
        size = rng.randint(1, spec["max_size"])
        
        if x + size > 60 or y + size > 30:
            continue
        
        for dy in range(size):
            for dx in range(size):
                trees[(x + dx, y + dy)] = (species_name, size)
                occupied.add((x + dx, y + dy))
    
    return trees


def is_solid(trees, x, y):
    return (x, y) in trees


def describe_tree(trees, x, y):
    if (x, y) not in trees:
        return None
    species, size = trees[(x, y)]
    size_name = {1: "маленькое", 2: "обычное", 3: "большое"}[size]
    return f"{species} ({size_name})"