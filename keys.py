# -*- coding: utf-8 -*-
"""Клавиатура: раскладки, режим терминала, чтение клавиши."""

import os
import sys

try:
    import termios, tty, select
    POSIX = True
except ImportError:
    POSIX = False
    import msvcrt

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

KEYMAP = {
    "g": "up", "п": "up",
    "v": "down", "м": "down",
    "c": "left", "с": "left",
    "b": "right", "и": "right",
    "m": "map", "ь": "map",
    "o": "opts", "щ": "opts",
    "r": "reroll", "к": "reroll",
    "q": "quit", "й": "quit",
    "x": "quit",
    "0": "help",
    "p": "char", "з": "char",
    "k": "skill", "л": "skill",
    "l": "inspect", "д": "inspect",
    "5": "save",
    "6": "load",
    "/": "home", "=": "home", "÷": "home",
    "\r": "enter", "\n": "enter", " ": "enter",
}


class RawInput:
    def __enter__(self):
        if POSIX:
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        return self

    def __exit__(self, *exc):
        if POSIX:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        return False


def _read_raw():
    if POSIX:
        fd = sys.stdin.fileno()
        data = os.read(fd, 32)
        if data == b"\x1b":
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                data += os.read(fd, 32)
        return data.decode("utf-8", "ignore")
    else:
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            msvcrt.getwch()
            return ""
        return ch


def read_key():
    s = _read_raw()
    if not s:
        return None
    if s[0] == "\x1b":
        if len(s) >= 3 and s[1] in "[O":
            return None
        return "back"
    if s[0] == "\x03":
        return "quit"
    return KEYMAP.get(s[0].lower())


def read_char():
    s = _read_raw()
    if not s:
        return None
    if s[0] == "\x1b":
        return "\x1b"
    return s[0]