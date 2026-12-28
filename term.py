# -*- coding: utf-8 -*-
"""Вывод в терминал: цвет, кадр, альтернативный экран."""

import sys

RESET = "\033[0m"


def col(n):
    return "\033[38;5;%dm" % n


def frame(lines):
    buf = ["\033[H"]
    last = len(lines) - 1
    for i, ln in enumerate(lines):
        buf.append(ln)
        buf.append(RESET)
        buf.append("\033[K")
        if i != last:
            buf.append("\n")
    buf.append("\033[J")
    sys.stdout.write("".join(buf))
    sys.stdout.flush()


def screen_on():
    sys.stdout.write("\033[?1049h\033[?25l")
    sys.stdout.flush()


def screen_off():
    sys.stdout.write(RESET + "\033[?25h\033[?1049l")
    sys.stdout.flush()