# -*- coding: utf-8 -*-
"""Value-noise. Чистая математика, ни от чего не зависит."""

import math


def hash2(seed, ix, iy):
    v = ((seed * 73856093) ^ (ix * 19349663) ^ (iy * 83492791)) & 0xFFFFFFFFFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFFFFFFFFFF
    v ^= v >> 16
    return (v & 0xFFFFFF) / 16777216.0


def noise_field(seed, gx0, gy0, w, h, scale):
    ix0 = int(math.floor(gx0 / scale))
    iy0 = int(math.floor(gy0 / scale))
    ix1 = int(math.floor((gx0 + w - 1) / scale))
    iy1 = int(math.floor((gy0 + h - 1) / scale))
    gw, gh = ix1 - ix0 + 2, iy1 - iy0 + 2
    lat = [[hash2(seed, ix0 + i, iy0 + j) for i in range(gw)] for j in range(gh)]

    xs = []
    for x in range(w):
        t = (gx0 + x) / scale - ix0
        i = int(t)
        f = t - i
        xs.append((i, f * f * (3.0 - 2.0 * f)))
    ys = []
    for y in range(h):
        t = (gy0 + y) / scale - iy0
        j = int(t)
        f = t - j
        ys.append((j, f * f * (3.0 - 2.0 * f)))

    out = []
    for j, v in ys:
        r0, r1 = lat[j], lat[j + 1]
        row = [0.0] * w
        for x, (i, u) in enumerate(xs):
            a = r0[i] + (r0[i + 1] - r0[i]) * u
            b = r1[i] + (r1[i + 1] - r1[i]) * u
            row[x] = a + (b - a) * v
        out.append(row)
    return out