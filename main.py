#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LW_V2 — точка входа: главное меню, игровой цикл, обзор, save/load."""

import json
import os
import random
import shutil
import sys

from config import (SIZES, DEFAULT_SIZE, STEP, LW, LH, AREAS, LOCALS,
                    SAVE_DIR, SAVE_SLOTS)
from term import col, RESET, frame, screen_on, screen_off
from keys import RawInput, read_key, read_char, DIRS
from world import World
from player import Player
from render import game_lines
from menus import Quit, menu_biome
from coords import global_to_cell, cell_to_global
from caves import CAVE_STEP, CAVE_EXIT


# ----------------------------- сохранения -----------------------------
def _save_path(slot):
    return os.path.join(SAVE_DIR, f"save_{slot}.json")


def save_game(w, p, slot):
    os.makedirs(SAVE_DIR, exist_ok=True)
    data = dict(size=w.size_key, seed=w.seed,
                gx=p.gx, gy=p.gy, hp=p.hp, max_hp=p.max_hp,
                xp=p.xp, xp_next=p.xp_next, level=p.level, ticks=p.ticks,
                in_cave=p.in_cave, cave_key=list(p.cave_key) if p.cave_key else None,
                cpx=p.cave_px, cpy=p.cave_py)
    with open(_save_path(slot), "w") as f:
        json.dump(data, f)


def load_game(slot):
    path = _save_path(slot)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        d = json.load(f)
    w = World(d["size"], d["seed"])
    p = Player()
    p.gx, p.gy = d["gx"], d["gy"]
    p.hp, p.max_hp = d["hp"], d["max_hp"]
    p.xp, p.xp_next, p.level = d["xp"], d["xp_next"], d["level"]
    p.ticks = d["ticks"]
    p.in_cave = d["in_cave"]
    p.cave_key = tuple(d["cave_key"]) if d["cave_key"] else None
    p.cave_px, p.cave_py = d["cpx"], d["cpy"]
    return w, p


def existing_slots():
    return [i for i in range(1, SAVE_SLOTS + 1) if os.path.exists(_save_path(i))]


# ----------------------------- главное меню -----------------------------
def main_menu():
    items = ["Новая игра", "Загрузка", "Настройки", "Выход"]
    idx = 0
    while True:
        lines = [col(226) + "=== LONEWALKER V2 ===" + RESET, ""]
        for i, it in enumerate(items):
            mark = col(255) + "> " if i == idx else col(250) + "  "
            lines.append(mark + it + RESET)
        lines += ["", col(250) + "G/V — выбор   Enter — принять   X — выход" + RESET]
        frame(lines)
        k = read_key()
        if k == "quit":
            return "quit"
        if k == "up":
            idx = max(0, idx - 1)
        elif k == "down":
            idx = min(len(items) - 1, idx + 1)
        elif k == "enter":
            return ["new", "load", "settings", "quit"][idx]


def settings_menu(cur_size, cur_seed):
    keys = list(SIZES)
    sidx = keys.index(cur_size)
    seed = str(cur_seed)
    while True:
        n = SIZES[keys[sidx]]
        side = n * AREAS * LOCALS
        lines = [col(250) + "=== НАСТРОЙКИ ===" + RESET, "",
                 col(255) + f"Размер: {keys[sidx]}  {n}×{n} биомов  {side}×{side} ЛК  {side * LW}×{side * LH} тайлов" + RESET,
                 col(250) + "цифра 1-9 — размер (1=SS 2=S 3=SM 4=M 5=LM 6=L 7=VL 8=XL 9=XXL)" + RESET, "",
                 col(255) + f"Сид: {seed if seed else '(рандом)'}" + RESET,
                 col(250) + "цифры — ввод сида   R — рандом   Del — стереть" + RESET, "",
                 col(250) + "Enter — применить   X/Esc — назад" + RESET]
        frame(lines)
        ch = read_char()
        if ch is None:
            continue
        if ch == "\x1b" or ch.lower() == "x":
            return cur_size, cur_seed
        if ch == "\r":
            return keys[sidx], (int(seed) if seed else None)
        if ch == "\x08":
            seed = seed[:-1]
        elif ch.lower() == "r":
            seed = str(random.randrange(1, 10 ** 9))
        elif ch.isdigit():
            if 1 <= int(ch) <= 9:
                sidx = int(ch) - 1
            elif len(seed) < 12:
                seed += ch


def load_menu():
    slots = existing_slots()
    if not slots:
        frame([col(250) + "Нет сохранений. X/Esc — назад" + RESET])
        while read_key() not in ("back", "quit", "enter"):
            pass
        return None
    idx = 0
    while True:
        lines = [col(250) + "=== ЗАГРУЗКА ===" + RESET, ""]
        for i, s in enumerate(slots):
            mark = col(255) + "> " if i == idx else col(250) + "  "
            lines.append(mark + f"Слот {s}" + RESET)
        lines += ["", col(250) + "G/V — выбор   Enter — загрузить   X/Esc — назад" + RESET]
        frame(lines)
        k = read_key()
        if k == "quit":
            raise Quit
        if k == "back":
            return None
        if k == "up":
            idx = max(0, idx - 1)
        elif k == "down":
            idx = min(len(slots) - 1, idx + 1)
        elif k == "enter":
            return load_game(slots[idx])


def save_menu(w, p):
    slots = existing_slots()
    cur = 1
    while True:
        lines = [col(250) + "=== СОХРАНЕНИЕ ===" + RESET, ""]
        for i in range(1, SAVE_SLOTS + 1):
            tag = "занято" if i in slots else "пусто"
            mark = col(255) + "> " if i == cur else col(250) + "  "
            lines.append(mark + f"Слот {i}  [{tag}]" + RESET)
        lines += ["", col(250) + "G/V — выбор   Enter — записать   X/Esc — отмена" + RESET]
        frame(lines)
        k = read_key()
        if k == "quit":
            raise Quit
        if k == "back":
            return False
        if k == "up":
            cur = max(1, cur - 1)
        elif k == "down":
            cur = min(SAVE_SLOTS, cur + 1)
        elif k == "enter":
            save_game(w, p, cur)
            return True


def black_screen(title):
    frame([col(250) + f"=== {title} ===" + RESET, "", col(250) + "в разработке…" + RESET,
           col(250) + "L/X/Esc — назад" + RESET])
    while True:
        k = read_key()
        if k == "quit":
            raise Quit
        if k in ("back", "map", "char", "skill", "inspect", "enter"):
            return


def inspect_loop(w, p):
    bx, by, ax, ay, lx, ly, px, py = global_to_cell(p.gx, p.gy)
    cx, cy = px, py
    while True:
        frame(game_lines(w, p, "", None, (cx, cy)))
        k = read_key()
        if k == "quit":
            raise Quit
        if k in ("inspect", "back", "map", "enter"):
            return
        if k == "up":
            cy = max(0, cy - 1)
        elif k == "down":
            cy = min(LH - 1, cy + 1)
        elif k == "left":
            cx = max(0, cx - 1)
        elif k == "right":
            cx = min(LW - 1, cx + 1)


# ----------------------------- игровой цикл -----------------------------
def run(w, p, note=""):
    while True:
        if p.in_cave:
            frame(game_lines(w, p, note, p.cave_key))
        else:
            frame(game_lines(w, p, note))
        note = ""
        k = read_key()
        if k == "quit":
            return "quit"
        if k == "home":
            return "home"
        if k == "map":
            menu_biome(w, p)
            continue
        if k == "char":
            black_screen("ПЕРСОНАЖ")
            continue
        if k == "skill":
            black_screen("СКИЛЛЫ")
            continue
        if k == "help":
            black_screen("СПРАВКА")
            continue
        if k == "inspect":
            inspect_loop(w, p)
            continue
        if k == "save":
            if save_menu(w, p):
                note = "Сохранено."
            continue
        if k == "load":
            res = load_menu()
            if res:
                return ("load", res[0], res[1])
            continue
        d = DIRS.get(k)
        if not d:
            continue
        reason = p.move(w, d[0] * (CAVE_STEP if p.in_cave else STEP),
                        d[1] * (CAVE_STEP if p.in_cave else STEP))
        if reason:
            note = "Прохода нет. впереди: " + reason
            continue
        p.tick()
        if p.in_cave:
            cave = w.cave_at(p.cave_key)
            if cave["tiles"][p.cave_py][p.cave_px] == CAVE_EXIT:
                bx, by, ax, ay, lx, ly, ex, ey = p.cave_key
                p.gx, p.gy = cell_to_global(bx, by, ax, ay, lx, ly, ex, ey)
                p.in_cave = False
                p.cave_key = None
                note = "Вышел из пещеры."
        else:
            bx, by, ax, ay, lx, ly, px, py = global_to_cell(p.gx, p.gy)
            cave_key = w.entrance_at(bx, by, ax, ay, lx, ly, px, py)
            if cave_key:
                p.in_cave = True
                p.cave_key = cave_key
                sp = w.cave_at(cave_key)["spawn"]
                p.cave_px, p.cave_py = sp


def game_loop(w, p):
    while True:
        r = run(w, p)
        if r == "quit":
            return "quit"
        if r == "home":
            return "home"
        if isinstance(r, tuple) and r[0] == "load":
            w, p = r[1], r[2]
            continue
        return "home"


def main():
    size, seed = DEFAULT_SIZE, None
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Нужен интерактивный терминал (TTY).")
        return 1
    if os.name == "nt":
        os.system("")
    try:
        with RawInput():
            screen_on()
            try:
                while True:
                    sel = main_menu()
                    if sel == "quit":
                        break
                    if sel == "settings":
                        size, seed = settings_menu(size, seed)
                        continue
                    if sel == "new":
                        frame([col(250) + "Генерация мира…" + RESET])
                        w = World(size, seed)
                        p = Player()
                    elif sel == "load":
                        res = load_menu()
                        if not res:
                            continue
                        w, p = res
                    else:
                        continue
                    t = shutil.get_terminal_size((80, 24))
                    note = "" if (t.columns >= 62 and t.lines >= 35) else "Терминал мал: нужно ≥62×35."
                    if game_loop(w, p) == "quit":
                        break
            finally:
                screen_off()
    except Quit:
        pass
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())