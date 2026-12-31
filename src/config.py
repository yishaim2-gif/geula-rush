"""Configuration, colors, physics specs, and neighborhood constants."""

from __future__ import annotations

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Geula Rush: Erev Shabbat"

# World size (top-down open neighborhood)
WORLD_WIDTH = 2800
WORLD_HEIGHT = 2000

# Road geometry
SIDEWALK_WIDTH = 36

# Warm sunlit Erev Shabbat Jerusalem-stone palette
COLORS = {
    "bg_ground": (219, 207, 183),
    "park_grass": (146, 174, 118),
    "park_grass_alt": (136, 165, 108),
    "park_tile": (228, 217, 196),
    "park_tile_alt": (216, 203, 180),
    "asphalt": (76, 80, 88),
    "asphalt_dark": (66, 70, 78),
    "asphalt_edge": (92, 96, 104),
    "lane_yellow": (235, 194, 78),
    "lane_white": (239, 236, 228),
    "sidewalk": (226, 216, 198),
    "sidewalk_line": (205, 194, 175),
    "curb_neutral": (188, 179, 164),
    "curb_red": (206, 68, 62),
    "curb_blue": (56, 120, 196),
    "curb_yellow": (232, 186, 52),
    "curb_white": (244, 240, 232),
    "shadow": (36, 30, 24, 75),
    "shadow_strong": (30, 24, 18, 105),
    # Stone buildings
    "stone_1": (239, 227, 200),
    "stone_2": (228, 210, 177),
    "stone_3": (217, 197, 161),
    "stone_4": (242, 234, 216),
    "stone_trim": (192, 170, 134),
    "stone_parapet": (206, 188, 156),
    "roof_inner": (224, 211, 186),
    # Accents
    "gold": (236, 186, 64),
    "gold_bright": (252, 216, 98),
    "navy": (24, 34, 58),
    "navy_panel": (22, 31, 52, 225),
    "cream": (250, 244, 230),
    "burgundy": (146, 44, 52),
    "emerald": (46, 138, 86),
    "royal_blue": (46, 104, 186),
    "amber": (232, 146, 38),
    "crimson": (212, 58, 58),
    "text_dark": (34, 32, 30),
    "text_light": (248, 244, 235),
    "text_muted": (190, 196, 208),
    # Characters (respectful, modest palette)
    "suit_black": (30, 32, 38),
    "suit_charcoal": (44, 48, 56),
    "shirt_white": (245, 243, 238),
    "hat_black": (20, 21, 26),
    "hat_band": (58, 60, 68),
    "shtreimel_fur": (118, 76, 42),
    "shtreimel_rim": (152, 102, 56),
    "skin_warm": (228, 188, 152),
    "skin_light": (238, 204, 174),
    "skin_olive": (204, 162, 126),
    "kippah_colors": [
        (46, 94, 166),
        (36, 42, 52),
        (225, 222, 214),
        (78, 114, 72),
        (124, 64, 72),
    ],
    "modest_dresses": [
        (46, 62, 98),    # navy
        (114, 48, 64),   # burgundy
        (56, 92, 74),    # forest green
        (92, 68, 106),   # plum
        (74, 96, 118),   # slate blue
        (128, 104, 82),  # warm taupe
        (148, 122, 72),  # mustard-brown
        (68, 76, 86),    # charcoal-blue
    ],
    "head_cover_colors": [
        (232, 222, 204),  # cream tichel
        (168, 138, 104),  # sand scarf
        (78, 56, 42),     # brunette sheitel
        (112, 78, 48),    # chestnut sheitel
        (48, 58, 86),     # navy beret
        (142, 68, 76),    # rose-burgundy tichel
        (62, 92, 78),     # sage scarf
    ],
    "laundry_colors": [
        (246, 244, 238),
        (106, 148, 198),
        (216, 118, 112),
        (238, 204, 112),
        (116, 174, 132),
        (182, 142, 196),
        (62, 78, 114),
    ],
    "vest_hivis": (214, 232, 54),
}

# Vehicle specifications (length along facing axis, width across)
VEHICLE_SPECS = {
    "minivan": {
        "name": "Mazda 5 Minivan",
        "short_name": "Minivan",
        "length": 64,
        "width": 32,
        "max_speed": 285.0,
        "reverse_speed": 105.0,
        "accel": 310.0,
        "brake": 460.0,
        "turn_rate": 2.9,
        "grip": 7.5,
        "seats": 6,
        "can_gemach": True,
        "can_minyan": True,
        "horn_type": "minivan",
        "colors": [(198, 206, 214), (62, 86, 126), (236, 232, 224), (118, 66, 72)],
    },
    "ebike": {
        "name": "Turbo E-Bike",
        "short_name": "E-Bike",
        "length": 34,
        "width": 16,
        "max_speed": 235.0,
        "reverse_speed": 65.0,
        "accel": 390.0,
        "brake": 520.0,
        "turn_rate": 4.2,
        "grip": 11.0,
        "seats": 1,
        "can_gemach": False,
        "can_minyan": False,
        "horn_type": "ebike",
        "colors": [(58, 158, 152), (48, 52, 60), (218, 116, 52)],
    },
    "van": {
        "name": "Bakery Delivery Van",
        "short_name": "Delivery Van",
        "length": 78,
        "width": 36,
        "max_speed": 250.0,
        "reverse_speed": 90.0,
        "accel": 250.0,
        "brake": 410.0,
        "turn_rate": 2.45,
        "grip": 6.8,
        "seats": 3,
        "can_gemach": True,
        "can_minyan": True,
        "horn_type": "van",
        "colors": [(244, 240, 232), (232, 222, 198)],
    },
    "bus": {
        "name": "Line 402 City Bus",
        "short_name": "City Bus",
        "length": 132,
        "width": 42,
        "max_speed": 210.0,
        "reverse_speed": 70.0,
        "accel": 175.0,
        "brake": 360.0,
        "turn_rate": 1.65,
        "grip": 6.2,
        "seats": 40,
        "can_gemach": True,
        "can_minyan": True,
        "horn_type": "bus",
        "colors": [(56, 134, 88), (58, 112, 168)],
    },
    "taxi": {
        "name": "Geula Old Taxi",
        "short_name": "Taxi",
        "length": 60,
        "width": 30,
        "max_speed": 310.0,
        "reverse_speed": 115.0,
        "accel": 345.0,
        "brake": 490.0,
        "turn_rate": 3.15,
        "grip": 7.8,
        "seats": 4,
        "can_gemach": False,
        "can_minyan": True,
        "horn_type": "taxi",
        "colors": [(246, 243, 232)],
    },
    "inspector": {
        "name": "Neighborhood Inspector",
        "short_name": "Inspector",
        "length": 62,
        "width": 31,
        "max_speed": 270.0,
        "reverse_speed": 100.0,
        "accel": 310.0,
        "brake": 480.0,
        "turn_rate": 3.0,
        "grip": 8.0,
        "seats": 2,
        "can_gemach": False,
        "can_minyan": False,
        "horn_type": "megaphone",
        "colors": [(244, 245, 247)],
    },
}

# Player foot movement
PLAYER_WALK_SPEED = 112.0
PLAYER_JOG_SPEED = 162.0
PLAYER_RADIUS = 10.0

# Gameplay tuning
SPEED_LIMIT_NEIGHBORHOOD = 235.0
ILLEGAL_PARK_GRACE = 3.2
SHAILAH_MAX = 5.0
SHAILAH_COOL_RATE = 0.24
SHAILAH_EVADE_COOL_RATE = 0.42
WARDEN_WARNING_COOLDOWN = 4.5

# Mission definitions
MISSION_META = {
    "challah": {
        "id": "challah",
        "key": "1",
        "title": "Erev Shabbat Rush",
        "short": "Challah Rush",
        "time_limit": 95.0,
        "reward": 500,
        "color": (232, 146, 38),
        "description": "Grab hot Challah & kugel from Zalman's Bakery and deliver to 3 families before the Shabbat siren!",
    },
    "minyan": {
        "id": "minyan",
        "key": "2",
        "title": "The Minyan Run",
        "short": "Minyan Run",
        "time_limit": 85.0,
        "reward": 450,
        "color": (46, 104, 186),
        "description": "Pick up Yossi, Mendel & Chaim in a multi-seat vehicle and reach Beit Midrash Or Shalom in time!",
    },
    "gemach": {
        "id": "gemach",
        "key": "3",
        "title": "Gemach Delivery",
        "short": "Gemach Chairs",
        "time_limit": 100.0,
        "reward": 400,
        "color": (46, 138, 86),
        "description": "Haul 6 chairs & 2 tables from Gemach Chesed to Shtiebel Ha'Giv'a smoothly without dropping them!",
    },
}

# Witty family-friendly dialogue snippets
PEDESTRIAN_LINES = [
    "Oy vey, slow down!",
    "Careful, the kugel!",
    "Shabbat is coming!",
    "Adoni, watch the curb!",
    "Where's the fire, b'ezrat Hashem?",
    "Yallah, easy on the gas!",
    "My challahs nearly flew!",
    "B'sha'a tova, drive safe!",
    "Wait—is that my uncle's Mazda?",
]

WARDEN_LINES = [
    "Adoni! Move the car!",
    "Red-white curb, please!",
    "Not by the bus stop!",
    "Shkoyach, slow down!",
    "Clear the crosswalk!",
    "Five minutes is not five seconds!",
    "Excuse me, double-parked!",
    "The bakery truck needs space!",
]

FRIEND_LINES = [
    "Shkoyach! Let's make Minyan!",
    "Baruch Hashem, you're here!",
    "Drive straight, no detours!",
    "I brought my siddur!",
    "Ashrei starts in a minute!",
]
