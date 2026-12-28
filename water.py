# -*- coding: utf-8 -*-
"""Водоёмы: фигуры (сросшиеся овалы с шумом по углу), растеризация по ЛК, индексы."""

import math
from collections import OrderedDict

from config import (LW, LH, AREAS, LOCALS, WATER, WATER_CODE, WATER_GAP,
                    WATER_ASPECT, WATER_DEEP_T, WATER_IRR)

TAU = math.pi * 2.0
NANG = 128
ANG_K = NANG / TAU
CELL_CACHE_MAX = 2048
KIND_BY_CODE = {v: k for k, v in WATER_CODE.items()}
KIND_ORDER = ("sea", "lake", "marsh", "oasis", "pond")

PORTRAIT_THRESH_LK = {
    "sea": 0.03, "lake": 0.05, "marsh": 0.08,
    "river": 0.05, "pond": 0.10, "oasis": 0.10,
}
PORTRAIT_THRESH_AREA = {
    "sea": 0.02, "lake": 0.03, "marsh": 0.05,
    "river": 0.03, "pond": 0.08, "oasis": 0.08,
}
WATER_PRIORITY = {"sea": 0, "lake": 1, "marsh": 2, "river": 3, "pond": 4, "oasis": 5}


def names_of(kinds):
    return ", ".join(WATER[k]["name"] for k in KIND_ORDER if k in kinds)


def ckey(gx, gy):
    tx, ty = gx // LW, gy // LH
    return (tx // (AREAS * LOCALS), ty // (AREAS * LOCALS),
            (tx // LOCALS) % AREAS, (ty // LOCALS) % AREAS,
            tx % LOCALS, ty % LOCALS)


def cell_origin(key):
    bx, by, ax, ay, lx, ly = key
    return (((bx * AREAS + ax) * LOCALS + lx) * LW,
            ((by * AREAS + ay) * LOCALS + ly) * LH)


class Blob:
    __slots__ = ("bx", "by", "rx", "ry", "a1", "a2", "a3", "p1", "p2", "p3",
                 "td", "ti", "tm", "to", "rmax2", "x0", "y0", "x1", "y1")

    def __init__(self, rng, bx, by, rx, ry, irr, rim):
        self.bx, self.by, self.rx, self.ry = bx, by, rx, ry
        self.p1, self.p2, self.p3 = rng.uniform(0, TAU), rng.uniform(0, TAU), rng.uniform(0, TAU)
        self.a1 = irr * rng.uniform(0.7, 1.0)
        self.a2 = irr * 0.5 * rng.uniform(0.5, 1.0)
        self.a3 = irr * 0.28 * rng.uniform(0.5, 1.0)
        self.build(rim)

    def build(self, rim):
        rx, ry = self.rx, self.ry
        kr = 1.0 + rim / max(1.0, rx)
        km = 1.0 + 0.5 * rim / max(1.0, rx)
        td, ti, tm, to = [], [], [], []
        mmax = 0.0
        for k in range(NANG):
            th = k * TAU / NANG
            m = (1.0 + self.a1 * math.sin(3 * th + self.p1)
                 + self.a2 * math.sin(5 * th + self.p2)
                 + self.a3 * math.sin(7 * th + self.p3))
            if m < 0.45:
                m = 0.45
            if m > mmax:
                mmax = m
            td.append((m * WATER_DEEP_T) ** 2)
            ti.append(m * m)
            tm.append((m * km) ** 2)
            to.append((m * kr) ** 2)
        self.td, self.ti, self.tm, self.to = td, ti, tm, to
        self.rmax2 = (mmax * kr) ** 2
        self.x0 = int(math.floor(self.bx - rx * mmax * kr))
        self.x1 = int(math.ceil(self.bx + rx * mmax * kr))
        self.y0 = int(math.floor(self.by - ry * mmax * kr))
        self.y1 = int(math.ceil(self.by + ry * mmax * kr))

    def scale(self, cx, cy, s, rim):
        self.bx = cx + (self.bx - cx) * s
        self.by = cy + (self.by - cy) * s
        self.rx *= s
        self.ry *= s
        self.build(rim)

    def sub(self, gx, gy):
        u = (gx - self.bx) / self.rx
        v = (gy - self.by) / self.ry
        d2 = u * u + v * v
        if d2 > self.rmax2:
            return 0
        k = int((math.atan2(v, u) + math.pi) * ANG_K) % NANG
        if d2 <= self.ti[k]:
            return 2 if d2 <= self.td[k] else 1
        if d2 <= self.to[k]:
            return 3 if d2 <= self.tm[k] else 4
        return 0


class Body:
    __slots__ = ("kind", "blobs", "prio", "rim", "x0", "y0", "x1", "y1")

    def __init__(self, kind, blobs):
        self.kind = kind
        self.blobs = blobs
        self.prio = WATER_CODE[kind]
        self.rim = WATER[kind]["rim"]
        self.rebbox()

    def rebbox(self):
        self.x0 = min(b.x0 for b in self.blobs)
        self.x1 = max(b.x1 for b in self.blobs)
        self.y0 = min(b.y0 for b in self.blobs)
        self.y1 = max(b.y1 for b in self.blobs)

    def scale(self, cx, cy, s):
        for b in self.blobs:
            b.scale(cx, cy, s, self.rim)
        self.rebbox()

    def sub(self, gx, gy):
        best = 0
        for b in self.blobs:
            s = b.sub(gx, gy)
            if s == 2:
                return 2
            if s and (best == 0 or s < best):
                best = s
        return best

    def is_water(self, gx, gy):
        for b in self.blobs:
            if b.sub(gx, gy) in (1, 2):
                return True
        return False


def make_body(rng, kind, cx, cy, area):
    spec = WATER[kind]
    nb = spec["blobs"]
    nb = rng.randint(*nb) if isinstance(nb, tuple) else nb
    elong = rng.uniform(*spec["elong"])
    irr = WATER_IRR[kind]
    rim = spec["rim"]
    r = math.sqrt(area / (math.pi * WATER_ASPECT))
    rb = r / math.sqrt(nb) * 1.18
    ang = rng.uniform(0, TAU)
    blobs = []
    for i in range(nb):
        t = (i - (nb - 1) / 2.0) * rb * 0.9
        bx = cx + math.cos(ang) * t + rng.uniform(-rb * 0.25, rb * 0.25)
        by = cy + math.sin(ang) * t * WATER_ASPECT + rng.uniform(-rb * 0.15, rb * 0.15)
        e = elong ** rng.uniform(0.3, 1.0)
        rx = rb * math.sqrt(e) * rng.uniform(0.85, 1.15)
        ry = rb * WATER_ASPECT / math.sqrt(e) * rng.uniform(0.85, 1.15)
        blobs.append(Blob(rng, bx, by, rx, ry, irr, rim))
    body = Body(kind, blobs)
    est = _estimate(body)
    if est > 0:
        s = math.sqrt(area / est)
        if not (0.92 < s < 1.08):
            body.scale(cx, cy, s)
    return body


def _estimate(body):
    n = 0
    for gy in range(body.y0, body.y1 + 1, 2):
        for gx in range(body.x0, body.x1 + 1, 3):
            if body.is_water(gx, gy):
                n += 1
    return n * 6


class Water:
    def __init__(self, max_gx, max_gy):
        self.max_gx, self.max_gy = max_gx, max_gy
        self.side_x = max_gx // LW + 1
        self.side_y = max_gy // LH + 1
        self.bodies = []
        self.cell_bodies = {}
        self.cell_kinds = {}
        self._cache = OrderedDict()
        self._biome = {}

    def cells_of(self, body):
        tx0 = max(0, body.x0 // LW); tx1 = min(self.side_x - 1, body.x1 // LW)
        ty0 = max(0, body.y0 // LH); ty1 = min(self.side_y - 1, body.y1 // LH)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                key = (tx // (AREAS * LOCALS), ty // (AREAS * LOCALS),
                       (tx // LOCALS) % AREAS, (ty // LOCALS) % AREAS,
                       tx % LOCALS, ty % LOCALS)
                yield key, tx * LW, ty * LH

    def fits(self, body):
        g = WATER_GAP
        pair = {body.kind}
        for o in self.bodies:
            if {body.kind, o.kind} == {"lake", "sea"}:
                continue
            if (body.x0 - g <= o.x1 and o.x0 - g <= body.x1 and
                    body.y0 - g <= o.y1 and o.y0 - g <= body.y1):
                return False
        return True

    def add(self, body):
        self.bodies.append(body)
        for key, gx0, gy0 in self.cells_of(body):
            self.cell_bodies.setdefault(key, []).append(body)
            if self._touches(body, gx0, gy0):
                self.cell_kinds.setdefault(key, set()).add(body.kind)
        self._biome.clear()

    def _touches(self, body, gx0, gy0):
        xa = max(body.x0, gx0); xb = min(body.x1, gx0 + LW - 1)
        ya = max(body.y0, gy0); yb = min(body.y1, gy0 + LH - 1)
        if xa > xb or ya > yb:
            return False
        sx = max(1, (xb - xa) // 10)
        sy = max(1, (yb - ya) // 6)
        for gy in range(ya, yb + 1, sy):
            for gx in range(xa, xb + 1, sx):
                if body.is_water(gx, gy):
                    return True
        return body.is_water((xa + xb) // 2, (ya + yb) // 2)

    def contains(self, gx, gy):
        for b in self.cell_bodies.get(ckey(gx, gy), ()):
            if b.is_water(gx, gy):
                return True
        return False

    def kinds_in_cell(self, key):
        return self.cell_kinds.get(key, frozenset())

    def biome_kinds(self, bx, by):
        k = (bx, by)
        got = self._biome.get(k)
        if got is not None:
            return got
        acc = set()
        for ay in range(AREAS):
            for ax in range(AREAS):
                for ly in range(LOCALS):
                    for lx in range(LOCALS):
                        acc |= self.cell_kinds.get((bx, by, ax, ay, lx, ly), frozenset())
        self._biome[k] = acc
        return acc

    def paint_cell(self, key, gx0, gy0):
        hit = self._cache.get(key)
        if hit is not None:
            self._cache.move_to_end(key)
            return hit
        wg = [bytearray(LW) for _ in range(LH)]
        rg = [bytearray(LW) for _ in range(LH)]
        bodies = sorted(self.cell_bodies.get(key, ()), key=lambda b: b.prio)
        for body in bodies:
            code = body.prio << 2
            rt = WATER[body.kind]["rim_type"]
            rbase = 0 if rt == "sand" else 2
            for b in body.blobs:
                xa = max(b.x0, gx0); xb = min(b.x1, gx0 + LW - 1)
                ya = max(b.y0, gy0); yb = min(b.y1, gy0 + LH - 1)
                if xa > xb or ya > yb:
                    continue
                for gy in range(ya, yb + 1):
                    y = gy - gy0
                    v = (gy - b.by) / b.ry
                    v2 = v * v
                    wrow, rrow = wg[y], rg[y]
                    for gx in range(xa, xb + 1):
                        x = gx - gx0
                        u = (gx - b.bx) / b.rx
                        d2 = u * u + v2
                        if d2 > b.rmax2:
                            continue
                        k = int((math.atan2(v, u) + math.pi) * ANG_K) % NANG
                        if d2 <= b.ti[k]:
                            sub = 2 if d2 <= b.td[k] else 1
                            old = wrow[x]
                            if old and (old >> 2) == body.prio and (old & 3) == 2 and sub == 1:
                                continue
                            wrow[x] = code | sub
                        elif rt and d2 <= b.to[k]:
                            rrow[x] = rbase + (1 if d2 <= b.tm[k] else 2)
        for y in range(LH):
            wrow, rrow = wg[y], rg[y]
            for x in range(LW):
                if wrow[x]:
                    rrow[x] = 0
        if len(self._cache) >= CELL_CACHE_MAX:
            self._cache.popitem(last=False)
        self._cache[key] = (wg, rg)
        return wg, rg