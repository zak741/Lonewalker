# -*- coding: utf-8 -*-
"""Экраны: Бк (с переключением биомов) → Ок."""

from config import LW, LH, AREAS, LOCALS, PORT, BIOMES, WATER
from term import col, RESET, frame
from keys import read_key
from coords import global_to_cell
from render import portrait_grid_lines
from water import names_of


class Quit(Exception):
    pass


def menu_area(w, p, bx, by, ax, ay):
    pc = global_to_cell(p.gx, p.gy)
    inside = pc[:4] == (bx, by, ax, ay)
    cx, cy = (pc[4], pc[5]) if inside else (LOCALS // 2, LOCALS // 2)
    while True:
        b = BIOMES[w.biome_at(bx, by)]
        head = [col(250) + "=== ОБЛАСТНАЯ КАРТА · 3×3 ЛК ===" + RESET,
                col(250) + f"Биом ({bx},{by}) {b['name']} · Область ({ax},{ay})" + RESET, ""]
        mb = (pc[4], pc[5]) if inside else None
        mp = (min(PORT - 1, pc[6] * PORT // LW), min(PORT - 1, pc[7] * PORT // LH)) if inside else None
        body = portrait_grid_lines(lambda i, j: w.lk_portrait((bx, by, ax, ay, i, j)), cx, cy, mb, mp)
        kinds = names_of(w.water.kinds_in_cell((bx, by, ax, ay, cx, cy)))
        water_line = col(39) + ("здесь " + kinds if kinds else "воды нет") + RESET
        frame(head + body + [col(250) + f"Курсор: ЛК ({cx},{cy})" + RESET, water_line,
                             "Enter — перейти сюда   M/X — назад   Q — выход"])
        k = read_key()
        if k == "quit":
            raise Quit
        if k in ("back", "map"):
            return False
        if k == "up":
            cy = max(0, cy - 1)
        elif k == "down":
            cy = min(LOCALS - 1, cy + 1)
        elif k == "left":
            cx = max(0, cx - 1)
        elif k == "right":
            cx = min(LOCALS - 1, cx + 1)
        elif k == "enter":
            p.goto(bx, by, ax, ay, cx, cy)
            return True


def menu_biome(w, p):
    """БК текущего биома. Стрелки — курсор по областям; выход за край — соседний биом."""
    pc = global_to_cell(p.gx, p.gy)
    bx, by = pc[0], pc[1]
    cx, cy = pc[2], pc[3]
    while True:
        b = BIOMES[w.biome_at(bx, by)]
        inside = (pc[0], pc[1]) == (bx, by)
        head = [col(250) + f"=== БИОМНАЯ КАРТА · биом ({bx},{by}) {b['name']} · 3×3 областей ===" + RESET, ""]
        if any((bx, by, i, j) not in w.area_port for j in range(3) for i in range(3)):
            frame(head + [col(250) + "Строю портреты областей…" + RESET])
        mb = (pc[2], pc[3]) if inside else None
        mp = (pc[4] * PORT // LOCALS, pc[5] * PORT // LOCALS) if inside else None
        body = portrait_grid_lines(lambda i, j: w.area_portrait(bx, by, i, j), cx, cy, mb, mp)
        acc = set()
        for ly in range(LOCALS):
            for lx in range(LOCALS):
                acc |= w.water.kinds_in_cell((bx, by, cx, cy, lx, ly))
        kinds = names_of(acc)
        water_line = col(39) + ("здесь " + kinds if kinds else "воды нет") + RESET
        frame(head + body + [col(250) + f"Курсор: область ({cx},{cy})" + RESET, water_line,
                             "Enter — войти   M/X — назад   G/C/V/B у края — соседний биом"])
        k = read_key()
        if k == "quit":
            raise Quit
        if k in ("back", "map"):
            return False
        if k == "up":
            if cy == 0:
                by = max(0, by - 1); cy = AREAS - 1
            else:
                cy -= 1
        elif k == "down":
            if cy == AREAS - 1:
                by = min(w.n - 1, by + 1); cy = 0
            else:
                cy += 1
        elif k == "left":
            if cx == 0:
                bx = max(0, bx - 1); cx = AREAS - 1
            else:
                cx -= 1
        elif k == "right":
            if cx == AREAS - 1:
                bx = min(w.n - 1, bx + 1); cx = 0
            else:
                cx += 1
        elif k == "enter":
            if menu_area(w, p, bx, by, cx, cy):
                return True