# -*- coding: utf-8 -*-
"""Отрисовка: ЛК, ДК, обзор, нижняя панель (время/HP/XP/кнопки)."""

from config import (LW, LH, PORT, PLAYER_CHAR, BIOMES, DECOR, WATER,
                    RIVER_CHAR, RIVER_COLOR, CAVE_COLOR, CAVE_ENTRANCE_SYMBOLS,
                    BAR_W, HP_COLOR, XP_COLOR, SEP_COLOR, TREES)
from term import col, RESET
from coords import global_to_cell
from water import names_of, KIND_BY_CODE


def paint_row(trow, crow, drow, trees, y, px=None, xcur=None):
    out, buf, cur = [], [], None
    for x, ch in enumerate(trow):
        if xcur is not None and x == xcur:
            ch, c = "X", 226
        elif px is not None and x == px:
            ch, c = PLAYER_CHAR, 255
        elif trees and (x, y) in trees:
            species, size = trees[(x, y)]
            ch = "□"
            c = TREES[species]["color"]
        else:
            c = crow[x]
            if drow and drow[x] is not None:
                ch = DECOR[drow[x]]["char"]
        if c != cur:
            if buf:
                out.append("".join(buf))
                buf = []
            out.append(col(c))
            cur = c
        buf.append(ch)
    if buf:
        out.append("".join(buf))
    out.append(RESET)
    return "".join(out)


def paint_row_cave(trow, crow, px=None, xcur=None):
    out, buf, cur = [], [], None
    for x, ch in enumerate(trow):
        if xcur is not None and x == xcur:
            ch, c = "X", 226
        elif px is not None and x == px:
            ch, c = PLAYER_CHAR, 255
        else:
            c = crow[x]
        if c != cur:
            if buf:
                out.append("".join(buf))
                buf = []
            out.append(col(c))
            cur = c
        buf.append(ch)
    if buf:
        out.append("".join(buf))
    out.append(RESET)
    return "".join(out)


def _bar(label, cur, mx, color):
    if mx <= 0:
        mx = 1
    filled = max(0, min(BAR_W, round(cur / mx * BAR_W)))
    return (col(color) + label + " " + "█" * filled + col(SEP_COLOR) +
            "░" * (BAR_W - filled) + RESET + col(250) + f" {cur}/{mx}" + RESET)


def bottom_panel(w, p):
    return [
        col(250) + "⏱ " + p.time_str() + RESET,
        _bar("HP", p.hp, p.max_hp, HP_COLOR),
        col(SEP_COLOR) + "─" * (BAR_W + 12) + RESET,
        _bar("XP", p.xp, p.xp_next, XP_COLOR),
    ]


def describe_tile(w, key, x, y, lm):
    trees = lm.get("trees", {})
    if (x, y) in trees:
        from objects import describe_tree
        return describe_tree(trees, x, y)
    v = lm["wg"][y][x]
    if v and (v & 3) in (1, 2):
        return "вода: " + WATER[KIND_BY_CODE[v >> 2]]["name"]
    if lm["tiles"][y][x] == RIVER_CHAR:
        return "река"
    ent = w.entrance_by_cell.get(key)
    if ent and (x, y) == ent[:2]:
        return "вход в пещеру"
    d = lm.get("decor")
    if d and d[y][x] is not None:
        return DECOR[d[y][x]]["name"]
    return BIOMES[lm["biome"]]["name"] + " (пусто)"


def game_lines(w, p, note="", cave_key=None, inspect=None):
    if cave_key is not None:
        cave = w.cave_at(cave_key)
        tiles, colors = cave["tiles"], cave["colors"]
        lines = []
        for y in range(LH):
            px_local = p.cave_px if y == p.cave_py else None
            lines.append(paint_row_cave(tiles[y], colors[y], px_local))
        lines += bottom_panel(w, p)
        lines.append(col(250) + "G/C/V/B — шаг   ◊ — выход из ДК   / — главное меню   X — выход" + RESET)
    elif inspect is not None:
        bx, by, ax, ay, lx, ly, _, _ = global_to_cell(p.gx, p.gy)
        key = (bx, by, ax, ay, lx, ly)
        lm = w.local(key)
        tiles, colors, decor = lm["tiles"], lm["colors"], lm.get("decor")
        trees = lm.get("trees", {})
        cx, cy = inspect
        lines = []
        for y in range(LH):
            lines.append(paint_row(tiles[y], colors[y], decor[y] if decor else None,
                                   trees, y, None, cx if y == cy else None))
        lines += bottom_panel(w, p)
        lines.append(col(226) + f"Обзор ({cx},{cy}): " + describe_tile(w, key, cx, cy, lm) + RESET)
        lines.append(col(250) + "G/C/V/B — курсор   L/X — выход из обзора" + RESET)
    else:
        bx, by, ax, ay, lx, ly, px, py = global_to_cell(p.gx, p.gy)
        lm = w.local((bx, by, ax, ay, lx, ly))
        tiles, colors, decor = lm["tiles"], lm["colors"], lm.get("decor")
        trees = lm.get("trees", {})
        lines = []
        for y in range(LH):
            lines.append(paint_row(tiles[y], colors[y], decor[y] if decor else None,
                                   trees, y, px if y == py else None))
        lines += bottom_panel(w, p)
        lines.append(col(250) + "0 помощь   M карта   P персонаж   K скиллы   L обзор   5 save   6 load   / меню" + RESET)
    if note:
        lines.append(col(214) + note + RESET)
    return lines


def block_lines(grid, cursor=False, mark=None):
    out = []
    for j, row in enumerate(grid):
        s = []
        for i, (ch, c) in enumerate(row):
            if mark is not None and (i, j) == mark:
                ch, c = PLAYER_CHAR, 255
            s.append(col(255 if cursor else c) + ch)
        out.append("".join(s) + RESET)
    return out


def portrait_grid_lines(get_block, cx, cy, mark_block=None, mark_pos=None):
    lines = []
    for j in range(3):
        blocks = []
        for i in range(3):
            mk = mark_pos if mark_block == (i, j) else None
            blocks.append(block_lines(get_block(i, j), cursor=(i == cx and j == cy), mark=mk))
        for r in range(PORT):
            lines.append(" ".join(bl[r] for bl in blocks))
        lines.append("")
    return lines


def legend_line():
    return "  ".join(col(BIOMES[k]["colors"][1]) + BIOMES[k]["mark"] + " " + BIOMES[k]["name"]
                     for k in ("forest", "mountains", "plains", "desert", "swamp", "coast")) + RESET