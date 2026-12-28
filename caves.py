# -*- coding: utf-8 -*-
"""Пещеры (ДК): входы на ЛК и карты 60×30."""

import math
import random
from config import LW, LH, AREAS, LOCALS

CAVE_WALL = "█"
CAVE_FLOOR = "·"
CAVE_CORRIDOR = "·"
CAVE_EXIT = "◊"
CAVE_STALACTITE = "∨"
CAVE_STALAGMITE = "∧"
CAVE_CRYSTAL = "◇"
CAVE_MUSHROOM = "µ"
CAVE_BONE = "†"
CAVE_WEB = "╳"

CAVE_WALL_COLOR = 236
CAVE_FLOOR_COLOR = 240
CAVE_CORRIDOR_COLOR = 242
CAVE_EXIT_COLOR = 226
CAVE_STALACTITE_COLOR = 244
CAVE_STALAGMITE_COLOR = 244
CAVE_CRYSTAL_COLOR = 45
CAVE_MUSHROOM_COLOR = 113
CAVE_BONE_COLOR = 250
CAVE_WEB_COLOR = 248

CAVE_ENTRANCES = {
    "mountains": "◊",
    "swamp": "⊗",
    "plains": "⌐",
    "forest": "⊙",
}

CAVE_PER_BIOME = 4
CAVE_STEP = 1

TAU = math.pi * 2.0


def cave_key(bx, by, ax, ay, lx, ly, ex, ey):
    return (bx, by, ax, ay, lx, ly, ex, ey)


def generate_entrances(world, rng):
    entrances = {}
    entrance_by_cell = {}
    for by in range(world.n):
        for bx in range(world.n):
            biome = world.biome_at(bx, by)
            if biome not in CAVE_ENTRANCES:
                continue
            symbol = CAVE_ENTRANCES[biome]
            for _ in range(CAVE_PER_BIOME):
                for _try in range(20):
                    ax = rng.randrange(AREAS)
                    ay = rng.randrange(AREAS)
                    lx = rng.randrange(LOCALS)
                    ly = rng.randrange(LOCALS)
                    ex = rng.randrange(5, LW - 5)
                    ey = rng.randrange(5, LH - 5)
                    gx = ((bx * AREAS + ax) * LOCALS + lx) * LW + ex
                    gy = ((by * AREAS + ay) * LOCALS + ly) * LH + ey
                    if world.water.contains(gx, gy):
                        continue
                    if (ex, ey) in world.river_index.get((bx, by, ax, ay, lx, ly), ()):
                        continue
                    key = cave_key(bx, by, ax, ay, lx, ly, ex, ey)
                    cell_key = (bx, by, ax, ay, lx, ly)
                    if key not in entrances and cell_key not in entrance_by_cell:
                        entrances[key] = (bx, by, ax, ay, lx, ly, ex, ey)
                        entrance_by_cell[cell_key] = (ex, ey, symbol)
                        break
    return entrances, entrance_by_cell


def generate_cave(key, rng):
    width, height = LW, LH
    tiles = [[CAVE_WALL] * width for _ in range(height)]
    colors = [[CAVE_WALL_COLOR] * width for _ in range(height)]
    cx0, cy0 = width // 2, height // 2

    def carve(x0, y0, x1, y1, ch=CAVE_FLOOR, cc=CAVE_FLOOR_COLOR):
        for y in range(max(0, y0), min(height, y1)):
            row_t, row_c = tiles[y], colors[y]
            for x in range(max(0, x0), min(width, x1)):
                row_t[x] = ch
                row_c[x] = cc

    rw, rh = 12, 8
    carve(cx0 - rw // 2, cy0 - rh // 2, cx0 + rw // 2 + 1, cy0 + rh // 2 + 1)

    n = rng.randint(5, 7)
    for i in range(n):
        ang = (i / n) * TAU + rng.uniform(-0.3, 0.3)
        x, y = float(cx0), float(cy0)
        length = rng.randint(15, 25)
        for s in range(length):
            t = s / length
            w = max(1, 3 - int(t * 2))
            ang += rng.uniform(-0.4, 0.4)
            x += math.cos(ang)
            y += math.sin(ang) * 0.7
            if x < 2 or x > width - 3 or y < 2 or y > height - 3:
                break
            carve(int(x) - w // 2, int(y) - w // 2,
                  int(x) + w // 2 + 1, int(y) + w // 2 + 1,
                  CAVE_CORRIDOR, CAVE_CORRIDOR_COLOR)

    tiles[cy0][cx0] = CAVE_EXIT
    colors[cy0][cx0] = CAVE_EXIT_COLOR
    spawn = (cx0 + 1, cy0)

    for y in range(height):
        for x in range(width):
            if tiles[y][x] == CAVE_WALL:
                if rng.random() < 0.04:
                    tiles[y][x] = CAVE_STALACTITE if rng.random() < 0.5 else CAVE_STALAGMITE
                    colors[y][x] = CAVE_STALACTITE_COLOR
            elif tiles[y][x] in (CAVE_FLOOR, CAVE_CORRIDOR) and (x, y) != (cx0, cy0):
                r = rng.random()
                if r < 0.02:
                    tiles[y][x] = CAVE_CRYSTAL; colors[y][x] = CAVE_CRYSTAL_COLOR
                elif r < 0.035:
                    tiles[y][x] = CAVE_MUSHROOM; colors[y][x] = CAVE_MUSHROOM_COLOR
                elif r < 0.045:
                    tiles[y][x] = CAVE_BONE; colors[y][x] = CAVE_BONE_COLOR
                elif r < 0.055:
                    tiles[y][x] = CAVE_WEB; colors[y][x] = CAVE_WEB_COLOR

    return dict(tiles=tiles, colors=colors, width=width, height=height, spawn=spawn)