# -*- coding: utf-8 -*-
"""Мир: климат, водоёмы, реки, пещеры, локальные карты, декор, деревья, портреты."""

import math
import random
import time
from collections import OrderedDict

from config import (LW, LH, AREAS, LOCALS, PORT, SIZES, DEFAULT_SIZE,
                    BIOMES, ZONES, RIVER_CHAR, RIVER_COLOR,
                    RIVER_MAX_W, RIVER_GROW_STEPS,
                    LOCAL_CACHE_MAX, LK_PORT_CACHE_MAX, AREA_PORT_CACHE_MAX,
                    WATER, WATER_CODE, RIM_PAIRS, DECOR,
                    FALLEN_SIZES, FALLEN_PER_LK, ROCK_PER_LK, ROCK_LEN, ROCK_WID,
                    POND_PER_LK, MARSH_PER_LK, OASIS_PER_BIOME, LAKE_PER_AREA,
                    LAKE_MIN_N, SEA_MIN_N, SEA_INTERNAL_N,
                    CAVE_COLOR, CAVE_ENTRANCE_SYMBOLS,
                    TREES, MIN_TREE_DIST, SPAWN_CLEAR)
from noise import noise_field
from water import (Water, make_body, ckey, cell_origin, KIND_BY_CODE,
                   PORTRAIT_THRESH_LK, PORTRAIT_THRESH_AREA, WATER_PRIORITY)


def river_width_at(steps, total=0):
    grow = RIVER_GROW_STEPS or max(1, total // max(1, RIVER_MAX_W - 1))
    return min(RIVER_MAX_W, 1 + steps // grow)


def _put(cache, key, val, limit):
    cache[key] = val
    if len(cache) > limit:
        cache.popitem(last=False)


class World:
    def __init__(self, size_key=DEFAULT_SIZE, seed=None):
        if seed is None:
            seed = random.randrange(1, 10 ** 9)
        self.size_key = DEFAULT_SIZE
        self.seed = 12345
        self.last_build_ms = 0.0
        self.reset(size_key, seed)

    def reset(self, size_key=None, seed=None):
        if size_key is not None:
            self.size_key = size_key
        if seed is None:
            seed = random.randrange(1, 10 ** 9)
        self.seed = int(seed)
        self.n = SIZES[self.size_key]
        side = self.n * AREAS * LOCALS
        self.w_tiles, self.h_tiles = side * LW, side * LH
        self.max_gx, self.max_gy = self.w_tiles - 1, self.h_tiles - 1
        self.seed_e = (self.seed * 1000003) & 0xFFFFFFFFFFFF
        self.seed_c = ((self.seed * 7919) ^ 0xC0105) & 0xFFFFFFFFFFFF
        self.biome_cache = {}
        self.local_cache = OrderedDict()
        self.lk_port = OrderedDict()
        self.area_port = OrderedDict()
        self.last_build_ms = 0.0
        self.water = Water(self.max_gx, self.max_gy)
        rng = random.Random(self.seed ^ 0x2B7E1516)
        self._gen_biomes()
        self._gen_seas(rng)
        self._apply_coast()
        self._gen_lakes(rng)
        self._gen_rivers()
        self._gen_small(rng)
        self._gen_caves(rng)

    def _gen_biomes(self):
        for by in range(self.n):
            lat = (by + 0.5) / self.n
            zone = 0 if lat < 1 / 3 else (1 if lat < 2 / 3 else 2)
            for bx in range(self.n):
                r = random.Random(self.seed * 7919 + bx * 104729 + by * 1299709)
                self.biome_cache[(bx, by)] = r.choice(ZONES[zone])

    def biome_at(self, bx, by):
        return self.biome_cache[(bx, by)]

    def _gen_seas(self, rng):
        if self.n < SEA_MIN_N:
            return
        count = max(1, self.n - SEA_MIN_N + 1)
        cap = int(self.w_tiles * self.h_tiles * 0.12)
        for _ in range(count):
            for _try in range(30):
                area = min(cap, rng.uniform(WATER["sea"]["min_area"], WATER["sea"]["max_area"]))
                if self.n < SEA_INTERNAL_N:
                    edge = rng.randrange(4)
                    if edge == 0:
                        cx, cy = 0.0, rng.uniform(0, self.h_tiles)
                    elif edge == 1:
                        cx, cy = float(self.max_gx), rng.uniform(0, self.h_tiles)
                    elif edge == 2:
                        cx, cy = rng.uniform(0, self.w_tiles), 0.0
                    else:
                        cx, cy = rng.uniform(0, self.w_tiles), float(self.max_gy)
                else:
                    cx = rng.uniform(0, self.w_tiles)
                    cy = rng.uniform(0, self.h_tiles)
                body = make_body(rng, "sea", cx, cy, area)
                if body.x1 < 0 or body.x0 > self.max_gx or body.y1 < 0 or body.y0 > self.max_gy:
                    continue
                if not self.water.fits(body):
                    continue
                self.water.add(body)
                break

    def _apply_coast(self):
        for by in range(self.n):
            for bx in range(self.n):
                if "sea" in self.water.biome_kinds(bx, by):
                    self.biome_cache[(bx, by)] = "coast"

    def _gen_lakes(self, rng):
        if self.n < LAKE_MIN_N:
            return
        count = max(1, int((self.n * AREAS) ** 2 * LAKE_PER_AREA))
        spec = WATER["lake"]
        for _ in range(count):
            for _try in range(25):
                cx = rng.uniform(0, self.w_tiles)
                cy = rng.uniform(0, self.h_tiles)
                area = spec["min_area"] + (spec["max_area"] - spec["min_area"]) * rng.random() ** 1.6
                body = make_body(rng, "lake", cx, cy, area)
                if self._desert_touch(body):
                    continue
                if not self.water.fits(body):
                    continue
                self.water.add(body)
                break

    def _desert_touch(self, body):
        pts = ((body.x0, body.y0), (body.x1, body.y0), (body.x0, body.y1),
               (body.x1, body.y1), ((body.x0 + body.x1) // 2, (body.y0 + body.y1) // 2))
        bw, bh = AREAS * LOCALS * LW, AREAS * LOCALS * LH
        for gx, gy in pts:
            bx = min(self.n - 1, max(0, gx // bw))
            by = min(self.n - 1, max(0, gy // bh))
            if self.biome_cache[(bx, by)] == "desert":
                return True
        return False

    def _gen_rivers(self):
        rng = random.Random(self.seed ^ 0x5A5A5A5A)
        n = max(2, min(7, self.n))
        max_steps = min(5000, self.h_tiles * 2)
        aw = LW * LOCALS
        occupied = set()
        index = {}
        info = []
        for k in range(n):
            start = None
            for _ in range(60):
                if k == 0:
                    sx = rng.randrange(min(aw * AREAS, self.w_tiles))
                    sy = rng.randrange(max(1, self.h_tiles // 6))
                else:
                    sx = rng.randrange(self.w_tiles)
                    sy = rng.randrange(max(1, self.h_tiles // 4))
                if (sx, sy) not in occupied and not self.water.contains(sx, sy):
                    start = (sx, sy)
                    break
            if start is None:
                continue
            path = [start]
            path_set = {start}
            angle = rng.uniform(0.30 * math.pi, 0.70 * math.pi)
            merged = False
            for _ in range(max_steps):
                angle += rng.uniform(-0.45, 0.45)
                angle = max(0.12 * math.pi, min(0.88 * math.pi, angle))
                dx = int(round(math.cos(angle)))
                dy = int(round(math.sin(angle)))
                if dx == 0 and dy == 0:
                    dy = 1
                if dy < 0:
                    dy = 0
                nx, ny = path[-1][0] + dx, path[-1][1] + dy
                if nx < 0 or nx > self.max_gx or ny < 0 or ny > self.max_gy:
                    break
                if (nx, ny) in path_set:
                    break
                if self.water.contains(nx, ny):
                    merged = True
                    break
                joins = (nx, ny) in occupied
                path.append((nx, ny))
                path_set.add((nx, ny))
                if joins:
                    merged = True
                    break
            for i, (gx, gy) in enumerate(path):
                w_ = river_width_at(i, len(path))
                if i + 1 < len(path):
                    ddx, ddy = path[i + 1][0] - gx, path[i + 1][1] - gy
                elif i > 0:
                    ddx, ddy = gx - path[i - 1][0], gy - path[i - 1][1]
                else:
                    ddx, ddy = 0, 1
                half = w_ // 2
                horiz = abs(ddy) >= abs(ddx)
                for off in range(-half, w_ - half):
                    cx, cy = (gx + off, gy) if horiz else (gx, gy + off)
                    if not (0 <= cx <= self.max_gx and 0 <= cy <= self.max_gy):
                        continue
                    if (cx, cy) in occupied:
                        continue
                    if self.water.contains(cx, cy):
                        continue
                    occupied.add((cx, cy))
                    tx, ty = cx // LW, cy // LH
                    key = (tx // (AREAS * LOCALS), ty // (AREAS * LOCALS),
                           (tx // LOCALS) % AREAS, (ty // LOCALS) % AREAS,
                           tx % LOCALS, ty % LOCALS)
                    s = index.get(key)
                    if s is None:
                        s = index[key] = set()
                    s.add((cx % LW, cy % LH))
            info.append(dict(start=start, length=len(path), merged=merged))
        self.river_index = index
        self.rivers = info
        self.river_tiles = len(occupied)

    def _gen_small(self, rng):
        side = self.n * AREAS * LOCALS
        for ty in range(side):
            for tx in range(side):
                key = (tx // (AREAS * LOCALS), ty // (AREAS * LOCALS),
                       (tx // LOCALS) % AREAS, (ty // LOCALS) % AREAS,
                       tx % LOCALS, ty % LOCALS)
                b = self.biome_cache[(key[0], key[1])]
                kind = None
                if b in ("forest", "plains"):
                    if rng.random() < POND_PER_LK:
                        kind = "pond"
                elif b == "swamp":
                    if rng.random() < MARSH_PER_LK:
                        kind = "marsh"
                if kind:
                    self._place_small(rng, kind, tx * LW, ty * LH)
        for by in range(self.n):
            for bx in range(self.n):
                if self.biome_cache[(bx, by)] != "desert":
                    continue
                for _ in range(OASIS_PER_BIOME):
                    tx = (bx * AREAS + rng.randrange(AREAS)) * LOCALS + rng.randrange(LOCALS)
                    ty = (by * AREAS + rng.randrange(AREAS)) * LOCALS + rng.randrange(LOCALS)
                    self._place_small(rng, "oasis", tx * LW, ty * LH)

    def _place_small(self, rng, kind, gx0, gy0):
        spec = WATER[kind]
        for _ in range(14):
            area = rng.uniform(spec["min_area"], spec["max_area"])
            cx = gx0 + rng.uniform(6, LW - 6)
            cy = gy0 + rng.uniform(4, LH - 4)
            body = make_body(rng, kind, cx, cy, area)
            for _s in range(4):
                if (body.x0 >= gx0 + 1 and body.x1 <= gx0 + LW - 2 and
                        body.y0 >= gy0 + 1 and body.y1 <= gy0 + LH - 2):
                    break
                body.scale(cx, cy, 0.82)
            else:
                continue
            if not self.water.fits(body):
                continue
            if self._hits_river(body):
                continue
            self.water.add(body)
            return

    def _hits_river(self, body):
        for key, gx0, gy0 in self.water.cells_of(body):
            rs = self.river_index.get(key)
            if not rs:
                continue
            for (x, y) in rs:
                if body.is_water(gx0 + x, gy0 + y):
                    return True
        return False

    def _gen_caves(self, rng):
        from caves import generate_entrances
        self.cave_entrances, self.entrance_by_cell = generate_entrances(self, rng)
        self.cave_cache = {}

    def cave_at(self, key):
        if key not in self.cave_cache:
            from caves import generate_cave
            cave_rng = random.Random(hash(key) ^ self.seed)
            self.cave_cache[key] = generate_cave(key, cave_rng)
        return self.cave_cache[key]

    def entrance_at(self, bx, by, ax, ay, lx, ly, x, y):
        cell_key = (bx, by, ax, ay, lx, ly)
        entrance = self.entrance_by_cell.get(cell_key)
        if entrance and entrance[:2] == (x, y):
            from caves import cave_key
            return cave_key(bx, by, ax, ay, lx, ly, x, y)
        return None

    def local(self, key):
        lm = self.local_cache.get(key)
        if lm is not None:
            self.local_cache.move_to_end(key)
            self.last_build_ms = 0.0
            return lm
        t0 = time.perf_counter()
        bx, by, ax, ay, lx, ly = key
        bkey = self.biome_at(bx, by)
        spec = BIOMES[bkey]
        base, a1, a2 = spec["chars"]
        c1, c2, c3 = spec["colors"]
        gx0 = ((bx * AREAS + ax) * LOCALS + lx) * LW
        gy0 = ((by * AREAS + ay) * LOCALS + ly) * LH

        e1 = noise_field(self.seed_e, gx0, gy0, LW, LH, 10.0)
        e2 = noise_field(self.seed_e ^ 0x9E3779B9, gx0, gy0, LW, LH, 4.0)
        cn = noise_field(self.seed_c, gx0, gy0, LW, LH, 7.0)

        tiles, colors = [], []
        for y in range(LH):
            r1, r2, rc = e1[y], e2[y], cn[y]
            trow, crow = [base] * LW, [c1] * LW
            for x in range(LW):
                e = 0.6 * r1[x] + 0.4 * r2[x]
                if e < 0.30:
                    trow[x] = a1
                elif e > 0.70:
                    trow[x] = a2
                v = rc[x]
                crow[x] = c1 if v < 0.33 else (c2 if v < 0.66 else c3)
            tiles.append(trow)
            colors.append(crow)

        wg, rg = self.water.paint_cell(key, gx0, gy0)

        if any(any(r) for r in rg):
            for y in range(LH):
                rr, trow, crow = rg[y], tiles[y], colors[y]
                for x in range(LW):
                    v = rr[x]
                    if v:
                        trow[x], crow[x] = RIM_PAIRS[v - 1]

        for (x, y) in self.river_index.get(key, ()):
            tiles[y][x] = RIVER_CHAR
            colors[y][x] = RIVER_COLOR

        if any(any(r) for r in wg):
            for y in range(LH):
                wr, trow, crow = wg[y], tiles[y], colors[y]
                for x in range(LW):
                    v = wr[x]
                    if v and (v & 3) in (1, 2):
                        sp = WATER[KIND_BY_CODE[v >> 2]]
                        trow[x] = sp["char"]
                        crow[x] = sp["deep"] if (v & 3) == 2 else sp["shallow"]

        entrance = self.entrance_by_cell.get(key)
        ex = ey = None
        if entrance:
            ex, ey, symbol = entrance
            tiles[ey][ex] = symbol
            colors[ey][ex] = CAVE_COLOR

        # --- декор ---
        decor = [[None] * LW for _ in range(LH)]
        decor_seed = self.seed_c ^ (bx * 10007 + by * 101 + ax * 31 + ay * 7 + lx * 13 + ly * 17)
        rng = random.Random(decor_seed)
        spawn_x, spawn_y = LW // 2, LH // 2
        spawn_clear = 3

        def blocked(x, y):
            if entrance and x == ex and y == ey:
                return True
            if abs(x - spawn_x) <= spawn_clear and abs(y - spawn_y) <= spawn_clear:
                return True
            if tiles[y][x] == RIVER_CHAR:
                return True
            v = wg[y][x]
            if v and (v & 3) in (1, 2):
                return True
            return False

        for y in range(LH):
            for x in range(LW):
                if blocked(x, y):
                    continue
                for name, d in DECOR.items():
                    if d.get("blob"):
                        continue
                    if bkey not in d["biomes"]:
                        continue
                    is_water = (wg[y][x] != 0 and (wg[y][x] & 3) in (1, 2))
                    is_river = (tiles[y][x] == RIVER_CHAR)
                    if (is_water or is_river) and not d.get("water_ok", False):
                        continue
                    if rng.random() < d["density"]:
                        decor[y][x] = name
                        break

        # многотайловые объекты (поваленные, скалы)
        def place_rect(name, w, h):
            if w > LW or h > LH:
                return False
            x0 = rng.randrange(1, LW - w)
            y0 = rng.randrange(1, LH - h)
            for yy in range(y0, y0 + h):
                for xx in range(x0, x0 + w):
                    if blocked(xx, yy) or decor[yy][xx] is not None:
                        return False
            for yy in range(y0, y0 + h):
                for xx in range(x0, x0 + w):
                    decor[yy][xx] = name
            return True

        if bkey in DECOR["fallen"]["biomes"]:
            for _ in range(rng.randint(*FALLEN_PER_LK)):
                w, h = rng.choice(FALLEN_SIZES)
                if rng.random() < 0.5:
                    w, h = h, w
                for _try in range(8):
                    if place_rect("fallen", w, h):
                        break

        if bkey in DECOR["rock"]["biomes"]:
            for _ in range(ROCK_PER_LK):
                L = rng.randint(*ROCK_LEN)
                Wd = rng.randint(*ROCK_WID)
                horiz = rng.random() < 0.5
                bw, bh = (L, Wd) if horiz else (Wd, L)
                if bw > LW or bh > LH:
                    continue
                x0 = rng.randrange(1, LW - bw)
                y0 = rng.randrange(1, LH - bh)
                cells = []
                for yy in range(bh):
                    for xx in range(bw):
                        u = (xx + 0.5) / bw - 0.5
                        v = (yy + 0.5) / bh - 0.5
                        d = math.sqrt(u * u + v * v)
                        if d <= 0.5 + rng.uniform(-0.12, 0.06):
                            cells.append((x0 + xx, y0 + yy))
                if not cells:
                    continue
                if any(blocked(cx, cy) or decor[cy][cx] is not None for cx, cy in cells):
                    continue
                for cx, cy in cells:
                    decor[cy][cx] = "rock"

        # --- деревья ---
        from objects import generate_trees
        trees = generate_trees(self, key)

        lm = dict(tiles=tiles, colors=colors, biome=bkey, wg=wg, decor=decor, trees=trees)
        _put(self.local_cache, key, lm, LOCAL_CACHE_MAX)
        self.last_build_ms = (time.perf_counter() - t0) * 1000.0
        return lm

    def lk_portrait(self, key):
        p = self.lk_port.get(key)
        if p is not None:
            self.lk_port.move_to_end(key)
            return p
        lm = self.local(key)
        tiles, colors, wg = lm["tiles"], lm["colors"], lm["wg"]
        grid = []
        for j in range(PORT):
            y0, y1 = j * LH // PORT, (j + 1) * LH // PORT
            row = []
            for i in range(PORT):
                x0, x1 = i * LW // PORT, (i + 1) * LW // PORT
                cc, colc = {}, {}
                water_count = {"sea": 0, "lake": 0, "marsh": 0, "pond": 0, "oasis": 0}
                river_count = 0
                block_size = 0
                for yy in range(y0, y1):
                    trow, crow, wrow = tiles[yy], colors[yy], wg[yy]
                    for xx in range(x0, x1):
                        block_size += 1
                        v = wrow[xx]
                        if v and (v & 3) in (1, 2):
                            kind = KIND_BY_CODE[v >> 2]
                            water_count[kind] = water_count.get(kind, 0) + 1
                            continue
                        ch = trow[xx]
                        if ch == RIVER_CHAR:
                            river_count += 1
                        else:
                            cc[ch] = cc.get(ch, 0) + 1
                        c = crow[xx]
                        colc[c] = colc.get(c, 0) + 1
                pick = None
                for kind in ("sea", "lake", "marsh", "river", "pond", "oasis"):
                    count = river_count if kind == "river" else water_count.get(kind, 0)
                    frac = count / block_size if block_size else 0
                    thresh = PORTRAIT_THRESH_LK.get(kind, 0.1)
                    if frac >= thresh:
                        if kind == "river":
                            pick = (RIVER_CHAR, RIVER_COLOR)
                        else:
                            pick = (WATER[kind]["icon"], WATER[kind]["icon_color"])
                        break
                if pick is None:
                    for ch in CAVE_ENTRANCE_SYMBOLS:
                        if cc.get(ch, 0) > 0:
                            pick = (ch, CAVE_COLOR)
                            break
                if pick is None:
                    pick = (max(cc, key=cc.get) if cc else "·",
                            max(colc, key=colc.get) if colc else 250)
                row.append(pick)
            grid.append(row)
        _put(self.lk_port, key, grid, LK_PORT_CACHE_MAX)
        return grid

    def area_portrait(self, bx, by, ax, ay):
        key = (bx, by, ax, ay)
        p = self.area_port.get(key)
        if p is not None:
            self.area_port.move_to_end(key)
            return p
        icons = {WATER[k]["icon"]: k for k in WATER}
        grid = []
        for j in range(LOCALS):
            row = []
            for i in range(LOCALS):
                lp = self.lk_portrait((bx, by, ax, ay, i, j))
                cc, colc = {}, {}
                water_count = {"sea": 0, "lake": 0, "marsh": 0, "pond": 0, "oasis": 0}
                river_count = 0
                block_size = 0
                for r in lp:
                    for ch, c in r:
                        block_size += 1
                        if ch in icons:
                            kind = icons[ch]
                            water_count[kind] = water_count.get(kind, 0) + 1
                            continue
                        if ch == RIVER_CHAR:
                            river_count += 1
                        else:
                            cc[ch] = cc.get(ch, 0) + 1
                        colc[c] = colc.get(c, 0) + 1
                pick = None
                for kind in ("sea", "lake", "marsh", "river", "pond", "oasis"):
                    count = river_count if kind == "river" else water_count.get(kind, 0)
                    frac = count / block_size if block_size else 0
                    thresh = PORTRAIT_THRESH_AREA.get(kind, 0.1)
                    if frac >= thresh:
                        if kind == "river":
                            pick = (RIVER_CHAR, RIVER_COLOR)
                        else:
                            pick = (WATER[kind]["icon"], WATER[kind]["icon_color"])
                        break
                if pick is None:
                    for ch in CAVE_ENTRANCE_SYMBOLS:
                        if cc.get(ch, 0) > 0:
                            pick = (ch, CAVE_COLOR)
                            break
                if pick is None:
                    pick = (max(cc, key=cc.get) if cc else "·",
                            max(colc, key=colc.get) if colc else 250)
                row.append(pick)
            grid.append(row)
        _put(self.area_port, key, grid, AREA_PORT_CACHE_MAX)
        return grid