# -*- coding: utf-8 -*-
"""Все настройки и данные."""

from collections import OrderedDict

LW, LH = 60, 30
STEP = 1
AREAS = 3
LOCALS = 3
PORT = 3
CELL_W, CELL_H = 3, 3
GRID_RULE_COLOR = 238

PLAYER_CHAR = "@"
RIVER_CHAR = "~"
RIVER_COLOR = 39

RIVER_MAX_W = 9
RIVER_GROW_STEPS = 40

SIZES = OrderedDict((("SS", 1), ("S", 2), ("SM", 3), ("M", 4), ("LM", 5),
                     ("L", 6), ("VL", 7), ("XL", 8), ("XXL", 9)))
DEFAULT_SIZE = "XL"

LOCAL_CACHE_MAX = 512
LK_PORT_CACHE_MAX = 4096
AREA_PORT_CACHE_MAX = 1024

BIOMES = {
    "forest":    dict(name="Лес",       mark="Λ", chars=("·", "∴", "‥"), colors=(28, 34, 40)),
    "mountains": dict(name="Горы",      mark="▲", chars=("∴", "∵", "▪"), colors=(240, 244, 248)),
    "plains":    dict(name="Равнина",   mark="·", chars=("·", "˙", "‥"), colors=(70, 76, 82)),
    "desert":    dict(name="Пустыня",   mark="∴", chars=("∶", "⋮", "⋰"), colors=(178, 184, 190)),
    "swamp":     dict(name="Болото",    mark="≈", chars=("≈", "≋", "∽"), colors=(22, 28, 34)),
    "coast":     dict(name="Побережье", mark="∼", chars=("∼", "≈", "⌇"), colors=(94, 100, 136)),
}

ZONES = (("forest", "mountains"),
         ("plains", "forest", "swamp"),
         ("desert", "swamp"))

WATER_ASPECT = 0.5
WATER_DEEP_T = 0.72
WATER_GAP = 4
WATER_IRR = {"pond": 0.26, "oasis": 0.24, "marsh": 0.22, "lake": 0.30, "sea": 0.34}
WATER_CODE = {"pond": 1, "oasis": 2, "marsh": 3, "lake": 4, "sea": 5}

WATER = {
    "pond":  dict(name="пруд",  char="~", shallow=45, deep=39,
                  rim=0,  rim_type=None,    icon="○", icon_color=45,
                  min_area=25,    max_area=90,    blobs=1,       elong=(1.0, 1.6), port_min=6),
    "oasis": dict(name="оазис", char="~", shallow=45, deep=39,
                  rim=5,  rim_type="green", icon="⊙", icon_color=76,
                  min_area=14,    max_area=48,    blobs=1,       elong=(1.0, 1.5), port_min=5),
    "marsh": dict(name="топь",  char="≋", shallow=65, deep=58,
                  rim=0,  rim_type=None,    icon="≒", icon_color=65,
                  min_area=250,   max_area=800,   blobs=2,       elong=(1.0, 1.3), port_min=15),
    "lake":  dict(name="озеро", char="≈", shallow=33, deep=26,
                  rim=2,  rim_type="sand",  icon="◍", icon_color=33,
                  min_area=3600,  max_area=16200, blobs=(2, 5),  elong=(1.2, 2.5), port_min=20),
    "sea":   dict(name="море",  char="≋", shallow=24, deep=18,
                  rim=10, rim_type="sand",  icon="▓", icon_color=25,
                  min_area=97200, max_area=486000, blobs=(3, 6), elong=(1.2, 2.2), port_min=15),
}

RIM = {"sand": (("∙", 137), ("·", 180)), "green": (("˙", 34), ("·", 70))}
RIM_PAIRS = (RIM["sand"][0], RIM["sand"][1], RIM["green"][0], RIM["green"][1])

POND_PER_LK = 0.18
MARSH_PER_LK = 0.15
OASIS_PER_BIOME = 2
LAKE_PER_AREA = 0.15
LAKE_MIN_N = 4
SEA_MIN_N = 7
SEA_INTERNAL_N = 8

DECOR = {
    "grass":   dict(name="трава",             char=",",  biomes=("forest", "plains", "mountains"), density=0.04),
    "bush":    dict(name="куст",              char="Ψ",  biomes=("forest", "plains", "desert", "mountains"), density=0.03),
    "flower":  dict(name="цветы",             char="°",  biomes=("plains", "forest"), density=0.02),
    "dead":    dict(name="сухостой",          char="†",  biomes=("forest", "swamp", "plains"), density=0.02),
    "algae":   dict(name="водоросли",         char="≀",  biomes=("coast",), density=0.04),
    "reed":    dict(name="камыш",             char="‖",  biomes=("swamp",), density=0.04),
    "moss":    dict(name="мох",               char="░",  biomes=("swamp", "forest"), density=0.03, water_ok=True),
    "branch":  dict(name="сухая ветка",       char="╲",  biomes=("desert", "mountains"), density=0.02),
    "hummock": dict(name="кочка",             char="⌒",  biomes=("swamp", "plains"), density=0.02, water_ok=True, solid=True),
    "fallen":  dict(name="поваленное дерево", char="╨",  biomes=("forest", "swamp"), density=0.0, solid=True, blob=True),
    "rock":    dict(name="скала",             char="∧",  biomes=("mountains", "desert"), density=0.0, solid=True, blob=True),
}

FALLEN_SIZES = [(1, 2), (1, 3), (1, 4), (2, 4), (3, 5), (4, 8)]
FALLEN_PER_LK = (1, 2)
ROCK_PER_LK = 1
ROCK_LEN = (6, 10)
ROCK_WID = (2, 4)

CAVE_COLOR = 196
CAVE_ENTRANCE_SYMBOLS = {"◊", "⊗", "⌐", "⊙"}

START_DATE = (4, 5, 1256, 8, 0)
DAYS_PER_MONTH = 30
MONTHS_PER_YEAR = 12
HOURS_PER_DAY = 12
MIN_PER_HOUR = 60

START_HP, START_MAX_HP = 100, 100
START_XP, START_XP_NEXT, START_LEVEL = 0, 100, 1
BAR_W = 20
HP_COLOR, XP_COLOR, SEP_COLOR = 196, 45, 238

SAVE_DIR = "saves"
SAVE_SLOTS = 5

from objects import TREES, MIN_TREE_DIST, SPAWN_CLEAR