# -*- coding: utf-8 -*-
"""Перевод координат: тайл ↔ цепочка биом/область/ЛК."""

from config import LW, LH, AREAS, LOCALS


def cell_to_global(bx, by, ax, ay, lx, ly, x, y):
    return (((bx * AREAS + ax) * LOCALS + lx) * LW + x,
            ((by * AREAS + ay) * LOCALS + ly) * LH + y)


def global_to_cell(GX, GY):
    tx, x = divmod(GX, LW)
    ty, y = divmod(GY, LH)
    lx = tx % LOCALS
    ax = (tx // LOCALS) % AREAS
    bx = tx // (LOCALS * AREAS)
    ly = ty % LOCALS
    ay = (ty // LOCALS) % AREAS
    by = ty // (LOCALS * AREAS)
    return (bx, by, ax, ay, lx, ly, x, y)