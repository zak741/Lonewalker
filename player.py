# -*- coding: utf-8 -*-
"""Игрок: позиция, время, характеристики."""

from config import (LW, LH, DECOR, START_HP, START_MAX_HP, START_XP,
                    START_XP_NEXT, START_LEVEL, START_DATE,
                    DAYS_PER_MONTH, MONTHS_PER_YEAR, HOURS_PER_DAY, MIN_PER_HOUR,
                    TREES)
from coords import cell_to_global, global_to_cell
from caves import CAVE_WALL


class Player:
    def __init__(self):
        self.gx, self.gy = LW // 2, LH // 2
        self.in_cave = False
        self.cave_key = None
        self.cave_px, self.cave_py = 0, 0
        self.hp, self.max_hp = START_HP, START_MAX_HP
        self.xp, self.xp_next, self.level = START_XP, START_XP_NEXT, START_LEVEL
        self.ticks = 0

    def goto(self, bx, by, ax, ay, lx, ly):
        self.gx, self.gy = cell_to_global(bx, by, ax, ay, lx, ly, LW // 2, LH // 2)

    def tick(self):
        self.ticks += 1

    def time_str(self):
        d0, mo0, y0, h0, mi0 = START_DATE
        mpp = HOURS_PER_DAY * MIN_PER_HOUR
        total = h0 * MIN_PER_HOUR + mi0 + self.ticks
        days = total // mpp
        rem = total % mpp
        hour = rem // MIN_PER_HOUR
        minute = rem % MIN_PER_HOUR
        day = d0 + days
        month = mo0
        year = y0
        while day > DAYS_PER_MONTH:
            day -= DAYS_PER_MONTH
            month += 1
            if month > MONTHS_PER_YEAR:
                month = 1
                year += 1
        return f"{day:02d}.{month:02d}.{year}  {hour:02d}:{minute:02d}"

    def move(self, w, dx, dy):
        if self.in_cave:
            return self.move_cave(w, dx, dy)
        nx = self.gx + dx
        ny = self.gy + dy
        if nx < 0 or nx > w.max_gx or ny < 0 or ny > w.max_gy:
            return "край мира"
        bx, by, ax, ay, lx, ly, x, y = global_to_cell(nx, ny)
        key = (bx, by, ax, ay, lx, ly)
        lm = w.local(key)
        # Проверка деревьев
        trees = lm.get("trees", {})
        if (x, y) in trees:
            species, size = trees[(x, y)]
            return species
        # Проверка decor
        decor = lm.get("decor")
        if decor and decor[y][x] is not None:
            d = DECOR[decor[y][x]]
            if d.get("solid", False):
                return d["name"]
        self.gx, self.gy = nx, ny
        return None

    def move_cave(self, w, dx, dy):
        cave = w.cave_at(self.cave_key)
        nx = max(0, min(cave["width"] - 1, self.cave_px + dx))
        ny = max(0, min(cave["height"] - 1, self.cave_py + dy))
        if (nx, ny) == (self.cave_px, self.cave_py):
            return "край пещеры"
        if cave["tiles"][ny][nx] == CAVE_WALL:
            return "стена пещеры"
        self.cave_px, self.cave_py = nx, ny
        return None