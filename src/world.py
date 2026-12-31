"""Neighborhood world generator: Geula / Bnei Brak top-down open world."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pygame

from src.config import COLORS, WORLD_HEIGHT, WORLD_WIDTH

# Road centerlines and widths
H_ROADS: List[Tuple[str, int, int]] = [
    ("Yeshiva Ln", 200, 124),
    ("Malchei Yisrael Blvd", 640, 148),
    ("Rabbi Akiva Ave", 1080, 148),
    ("Shmuel HaNavi St", 1480, 118),
    ("Chazon Ish Rd", 1820, 124),
]

V_ROADS: List[Tuple[str, int, int]] = [
    ("West Border St", 180, 124),
    ("Yechezkel St", 680, 140),
    ("Mea Shearim Alley", 1140, 112),
    ("Kikar Shabbat Rd", 1660, 148),
    ("Torah VeAvodah St", 2160, 118),
    ("East Border St", 2620, 124),
]


@dataclass
class RoadSegment:
    name: str
    orientation: str  # "H" or "V"
    center: int
    width: int
    rect: pygame.Rect


@dataclass
class Building:
    rect: pygame.Rect
    color: Tuple[int, int, int]
    kind: str  # "apartment", "bakery", "synagogue", "shtiebel", "falafel", "gemach", "shop", "family", "hatshop", "rugshop"
    label: str = ""
    sublabel: str = ""
    awning_color: Optional[Tuple[int, int, int]] = None
    awning_side: str = "S"  # "N", "S", "E", "W"
    landmark_id: str = ""
    roof_details: List[Tuple[str, float, float, float, float]] = field(default_factory=list)
    seed: int = 0


@dataclass
class CurbZone:
    rect: pygame.Rect
    kind: str  # "red_white" (no parking), "blue_white" (legal parking), "bus_stop"
    label: str = ""


@dataclass
class LaundryLine:
    start: Tuple[float, float]
    end: Tuple[float, float]
    colors: List[Tuple[int, int, int]]
    seed: int


@dataclass
class Tree:
    x: float
    y: float
    radius: float
    kind: str  # "palm", "olive", "cypress"
    seed: int


@dataclass
class SpeedBump:
    rect: pygame.Rect
    orientation: str  # "H" or "V" road direction it slows


@dataclass
class Prop:
    x: float
    y: float
    kind: str  # "bench", "umbrella", "lamp", "cone", "chairs_stack", "bus_shelter", "rug_display", "fountain", "challah_crate"
    angle: float = 0.0
    color: Tuple[int, int, int] = (200, 160, 80)


@dataclass
class LandmarkPoint:
    id: str
    name: str
    x: float
    y: float
    radius: float
    color: Tuple[int, int, int]
    kind: str  # "bakery", "synagogue", "gemach", "family", "friend", "bus_stop", "falafel", "park"


class World:
    """Constructs the entire neighborhood geometry, roads, curbs, props, and landmarks."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.width = WORLD_WIDTH
        self.height = WORLD_HEIGHT
        self.roads: List[RoadSegment] = []
        self.road_rects: List[pygame.Rect] = []
        self.sidewalk_blocks: List[pygame.Rect] = []
        self.park_rects: List[pygame.Rect] = []
        self.buildings: List[Building] = []
        self.building_rects: List[pygame.Rect] = []
        self.curb_zones: List[CurbZone] = []
        self.crosswalks: List[Tuple[pygame.Rect, str]] = []
        self.bus_stops: List[Tuple[float, float, str]] = []
        self.laundry_lines: List[LaundryLine] = []
        self.trees: List[Tree] = []
        self.speed_bumps: List[SpeedBump] = []
        self.props: List[Prop] = []
        self.landmarks: Dict[str, LandmarkPoint] = {}
        self.spawn_vehicles: List[Tuple[str, float, float, float, Tuple[int, int, int]]] = []
        self.player_spawn: Tuple[float, float] = (900.0, 704.0)
        self.sidewalk_waypoints: List[pygame.Rect] = []

        self._build_roads()
        self._build_blocks()
        self._build_crosswalks_and_curbs()
        self._build_laundry_and_bumps()
        self._build_perimeter_buildings()
        self._build_spawn_vehicles()
        self._build_landmarks()

    def _build_roads(self) -> None:
        for name, cy, w in H_ROADS:
            r = pygame.Rect(0, cy - w // 2, self.width, w)
            self.roads.append(RoadSegment(name, "H", cy, w, r))
            self.road_rects.append(r)
        for name, cx, w in V_ROADS:
            r = pygame.Rect(cx - w // 2, 0, w, self.height)
            self.roads.append(RoadSegment(name, "V", cx, w, r))
            self.road_rects.append(r)

    def _block_bounds(self, col: int, row: int) -> pygame.Rect:
        x0 = V_ROADS[col][1] + V_ROADS[col][2] // 2
        x1 = V_ROADS[col + 1][1] - V_ROADS[col + 1][2] // 2
        y0 = H_ROADS[row][1] + H_ROADS[row][2] // 2
        y1 = H_ROADS[row + 1][1] - H_ROADS[row + 1][2] // 2
        return pygame.Rect(x0, y0, x1 - x0, y1 - y0)

    def _make_roof_details(self, rect: pygame.Rect, kind: str) -> List[Tuple[str, float, float, float, float]]:
        details: List[Tuple[str, float, float, float, float]] = []
        if kind in ("synagogue", "shtiebel"):
            return details
        w, h = rect.width, rect.height
        # Iconic Israeli rooftop solar water heaters (dudei shemesh)
        if w > 90 and h > 80:
            count = self.rng.randint(2, 4)
            for i in range(count):
                dx = 18 + (i % 2) * (w * 0.42) + self.rng.uniform(0, 10)
                dy = 18 + (i // 2) * (h * 0.42) + self.rng.uniform(0, 8)
                if dx + 34 < w and dy + 28 < h:
                    details.append(("solar", dx, dy, 26, 18))
            # AC unit or skylight
            ac_x = w - 34
            ac_y = h - 32
            if ac_x > 20 and ac_y > 20:
                details.append(("ac", ac_x, ac_y, 18, 16))
        elif w > 60 and h > 60:
            details.append(("solar", 14, 14, 24, 16))
        return details

    def _add_building(
        self,
        rect: pygame.Rect,
        kind: str,
        label: str = "",
        sublabel: str = "",
        awning_color: Optional[Tuple[int, int, int]] = None,
        awning_side: str = "S",
        landmark_id: str = "",
        color: Optional[Tuple[int, int, int]] = None,
    ) -> Building:
        if color is None:
            stone_pool = [COLORS["stone_1"], COLORS["stone_2"], COLORS["stone_3"], COLORS["stone_4"]]
            color = self.rng.choice(stone_pool)
        b = Building(
            rect=rect,
            color=color,
            kind=kind,
            label=label,
            sublabel=sublabel,
            awning_color=awning_color,
            awning_side=awning_side,
            landmark_id=landmark_id,
            roof_details=self._make_roof_details(rect, kind),
            seed=self.rng.randint(0, 99999),
        )
        self.buildings.append(b)
        self.building_rects.append(rect)
        return b

    def _build_blocks(self) -> None:
        pad = 36  # sidewalk width around buildings inside each block

        # Map each (col, row) block to a distinct neighborhood theme
        for row in range(len(H_ROADS) - 1):
            for col in range(len(V_ROADS) - 1):
                blk = self._block_bounds(col, row)
                self.sidewalk_blocks.append(blk)
                self.sidewalk_waypoints.append(blk)
                inner = blk.inflate(-pad * 2, -pad * 2)

                # Street lamps on block corners
                for lx, ly in [
                    (blk.left + 12, blk.top + 12),
                    (blk.right - 12, blk.top + 12),
                    (blk.left + 12, blk.bottom - 12),
                    (blk.right - 12, blk.bottom - 12),
                ]:
                    self.props.append(Prop(lx, ly, "lamp"))

                if (col, row) == (1, 1):
                    # Zalman's Bakery (heart of Geula!) + Rug & Challah display
                    top_b = pygame.Rect(inner.left, inner.top, inner.width, inner.height - 8)
                    self._add_building(
                        top_b,
                        kind="bakery",
                        label="ZALMAN'S BAKERY",
                        sublabel="Challah • Kugel • Rugelach & Rugs",
                        awning_color=COLORS["burgundy"],
                        awning_side="S",
                        landmark_id="bakery",
                        color=(244, 232, 204),
                    )
                    # Sidewalk challah crates & playful rolled woven rug display
                    self.props.append(Prop(inner.left + 34, inner.bottom + 14, "challah_crate"))
                    self.props.append(Prop(inner.left + 68, inner.bottom + 14, "challah_crate"))
                    self.props.append(Prop(inner.right - 40, inner.bottom + 12, "rug_display", color=(166, 54, 58)))
                    self.props.append(Prop(inner.right - 68, inner.bottom + 12, "rug_display", color=(58, 92, 138)))

                elif (col, row) == (2, 0):
                    # Grand Synagogue: Beit Midrash Or Shalom
                    self.park_rects.append(blk.inflate(-10, -10))
                    syn = pygame.Rect(inner.left + 20, inner.top + 6, inner.width - 40, inner.height - 22)
                    self._add_building(
                        syn,
                        kind="synagogue",
                        label="BEIT MIDRASH",
                        sublabel="OR SHALOM",
                        awning_color=COLORS["royal_blue"],
                        awning_side="S",
                        landmark_id="synagogue",
                        color=(246, 239, 222),
                    )
                    # Courtyard benches & cypress trees
                    self.props.append(Prop(blk.left + 30, blk.bottom - 20, "bench", 0))
                    self.props.append(Prop(blk.right - 30, blk.bottom - 20, "bench", 0))
                    self.trees.append(Tree(blk.left + 26, blk.top + 56, 20, "cypress", 11))
                    self.trees.append(Tree(blk.right - 26, blk.top + 56, 20, "cypress", 12))

                elif (col, row) == (2, 1):
                    # Kikar Shabbat Square (central plaza with fountain, palms & benches)
                    self.park_rects.append(blk.inflate(-8, -8))
                    self.props.append(Prop(blk.centerx, blk.centery, "fountain"))
                    for dx, dy in [(-88, -62), (88, -62), (-88, 62), (88, 62)]:
                        self.trees.append(Tree(blk.centerx + dx, blk.centery + dy, 24, "palm", self.rng.randint(0, 999)))
                    for bx, by, ang in [
                        (blk.centerx - 62, blk.centery, 90),
                        (blk.centerx + 62, blk.centery, 90),
                        (blk.centerx, blk.centery - 58, 0),
                        (blk.centerx, blk.centery + 58, 0),
                    ]:
                        self.props.append(Prop(bx, by, "bench", ang))

                elif (col, row) == (3, 1):
                    # Avi's Falafel & Goldy's Kugel stands
                    w1 = (inner.width - 18) // 2
                    r1 = pygame.Rect(inner.left, inner.top, w1, inner.height - 20)
                    r2 = pygame.Rect(inner.left + w1 + 18, inner.top, inner.width - w1 - 18, inner.height - 20)
                    self._add_building(
                        r1, "falafel", "AVI'S FALAFEL", "Hot Pita & Tehina",
                        awning_color=(46, 138, 86), awning_side="S", color=(240, 228, 202),
                    )
                    self._add_building(
                        r2, "shop", "GOLDY'S KUGEL", "Yerushalmi • Potato",
                        awning_color=(214, 132, 38), awning_side="S", color=(236, 222, 194),
                    )
                    # Outdoor dining umbrellas
                    for ux in (inner.left + 32, inner.left + 90, inner.right - 88, inner.right - 34):
                        col_u = (52, 146, 94) if ux < blk.centerx else (226, 142, 48)
                        self.props.append(Prop(ux, inner.bottom - 2, "umbrella", color=col_u))

                elif (col, row) == (0, 2):
                    # Gemach Chesed Le'Avraham (chairs & tables center)
                    g_rect = pygame.Rect(inner.left, inner.top, inner.width - 28, inner.height - 16)
                    self._add_building(
                        g_rect, "gemach", "GEMACH CHESED", "Chairs & Simcha Tables",
                        awning_color=COLORS["emerald"], awning_side="E", landmark_id="gemach",
                        color=(236, 232, 220),
                    )
                    # Visible chair stacks outside!
                    self.props.append(Prop(g_rect.right + 16, g_rect.top + 38, "chairs_stack"))
                    self.props.append(Prop(g_rect.right + 16, g_rect.top + 88, "chairs_stack"))
                    self.props.append(Prop(g_rect.right + 16, g_rect.top + 138, "chairs_stack"))

                elif (col, row) == (4, 0):
                    # Shtiebel Ha'Giv'a (Gemach destination + east synagogue)
                    self.park_rects.append(blk.inflate(-10, -10))
                    st = pygame.Rect(inner.left + 12, inner.top + 12, inner.width - 24, inner.height - 24)
                    self._add_building(
                        st, "shtiebel", "SHTIEBEL HA'GIV'A", "Simcha Hall & Minyan",
                        awning_color=(48, 118, 128), awning_side="S", landmark_id="shtiebel",
                        color=(244, 236, 214),
                    )
                    self.trees.append(Tree(blk.left + 22, blk.bottom - 28, 19, "olive", 33))
                    self.trees.append(Tree(blk.right - 22, blk.bottom - 28, 19, "olive", 34))

                elif (col, row) == (0, 0):
                    # Cohen Family Home
                    h1 = pygame.Rect(inner.left, inner.top, inner.width // 2 - 8, inner.height)
                    h2 = pygame.Rect(inner.left + inner.width // 2 + 8, inner.top, inner.width // 2 - 8, inner.height)
                    self._add_building(
                        h1, "family", "COHEN FAMILY", "Apt 4 • Floor 2",
                        awning_color=(196, 108, 48), awning_side="S", landmark_id="family_cohen",
                        color=(242, 230, 206),
                    )
                    self._add_building(h2, "apartment", "GEULA HEIGHTS", "Residences", awning_color=(82, 98, 122), awning_side="S")

                elif (col, row) == (4, 2):
                    # Levy Family Home
                    h1 = pygame.Rect(inner.left, inner.top, inner.width, inner.height - 8)
                    self._add_building(
                        h1, "family", "LEVY FAMILY", "Apt 2 • Shabbat Table",
                        awning_color=(142, 76, 128), awning_side="W", landmark_id="family_levy",
                        color=(238, 226, 202),
                    )

                elif (col, row) == (2, 3):
                    # Goldstein Family Home
                    w1 = (inner.width - 14) // 2
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, w1, inner.height),
                        "family", "GOLDSTEIN", "Apt 7 • Ring Twice!",
                        awning_color=(58, 122, 168), awning_side="N", landmark_id="family_goldstein",
                        color=(240, 232, 212),
                    )
                    self._add_building(
                        pygame.Rect(inner.left + w1 + 14, inner.top, inner.width - w1 - 14, inner.height),
                        "shop", "MAKOLET CHANI", "Milk • Grape Juice",
                        awning_color=(188, 72, 68), awning_side="N",
                    )

                elif (col, row) == (1, 2):
                    # Makolet Grocery & Sfarim Bookshop (Chaim pickup near here)
                    w1 = (inner.width - 12) // 2
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, w1, inner.height),
                        "shop", "YESHIVA SFARIM", "Books & Tallit",
                        awning_color=(54, 72, 118), awning_side="N",
                    )
                    self._add_building(
                        pygame.Rect(inner.left + w1 + 12, inner.top, inner.width - w1 - 12, inner.height),
                        "shop", "MAKOLET EXPRESS", "Fresh Groceries",
                        awning_color=(64, 134, 88), awning_side="N",
                    )

                elif (col, row) == (3, 2):
                    # Hat Shop & Shtreimel / Judaica Boutique
                    w1 = (inner.width - 14) // 2
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, w1, inner.height),
                        "hatshop", "BORSALINO PALACE", "Black Hats & Caps",
                        awning_color=(38, 42, 54), awning_side="N",
                    )
                    self._add_building(
                        pygame.Rect(inner.left + w1 + 14, inner.top, inner.width - w1 - 14, inner.height),
                        "rugshop", "GEULA RUGS", "Woven Rugs & Carpets",
                        awning_color=(148, 56, 52), awning_side="N",
                    )
                    self.props.append(Prop(inner.right - 26, inner.top - 12, "rug_display", color=(156, 56, 62)))
                    self.props.append(Prop(inner.right - 56, inner.top - 12, "rug_display", color=(52, 82, 128)))

                elif (col, row) == (0, 1):
                    # Yeshiva & Kollel campus
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, inner.width, inner.height),
                        "apartment", "KOLLEL TIFERET", "Torah Study Center",
                        awning_color=(64, 84, 124), awning_side="E",
                    )

                elif (col, row) == (1, 0):
                    # Residential block with pocket garden
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, inner.width - 78, inner.height),
                        "apartment", "RABBI MEIR APTS", "No. 14 - 18",
                        awning_color=(118, 92, 68), awning_side="S",
                    )
                    self.trees.append(Tree(inner.right - 34, inner.top + 48, 22, "olive", 77))
                    self.trees.append(Tree(inner.right - 34, inner.bottom - 52, 20, "palm", 78))

                elif (col, row) == (3, 0):
                    # Residential + Modest Fashion Boutique
                    h1 = (inner.height - 14) // 2
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, inner.width, h1),
                        "apartment", "MIRIAM HOUSE", "Residences",
                        awning_color=(104, 72, 108), awning_side="S",
                    )
                    self._add_building(
                        pygame.Rect(inner.left, inner.top + h1 + 14, inner.width, inner.height - h1 - 14),
                        "shop", "SHIRAZ BOUTIQUE", "Modest Apparel & Tichels",
                        awning_color=(138, 72, 88), awning_side="S",
                    )

                elif (col, row) == (4, 1):
                    # Residential + Tailor
                    self._add_building(
                        pygame.Rect(inner.left, inner.top, inner.width, inner.height),
                        "apartment", "MOSHE'S TAILOR", "Suits & Pressed Shirts",
                        awning_color=(48, 62, 88), awning_side="W",
                    )

                elif (col, row) == (2, 2):
                    # Pocket kids park & shade trees
                    self.park_rects.append(blk.inflate(-10, -10))
                    self.trees.append(Tree(blk.left + 58, blk.centery, 26, "olive", 81))
                    self.trees.append(Tree(blk.right - 58, blk.centery, 26, "olive", 82))
                    self.trees.append(Tree(blk.centerx, blk.top + 52, 22, "palm", 83))
                    self.props.append(Prop(blk.centerx - 48, blk.bottom - 34, "bench", 0))
                    self.props.append(Prop(blk.centerx + 48, blk.bottom - 34, "bench", 0))
                    self.props.append(Prop(blk.centerx, blk.centery + 18, "umbrella", color=(72, 128, 178)))

                else:
                    # Southern residential row (0,3), (1,3), (3,3), (4,3)
                    names = {
                        (0, 3): ("CHAZON ISH 12", "Family Flats", (88, 102, 74)),
                        (1, 3): ("BNEI BRAK COURTS", "Apartments", (128, 86, 62)),
                        (3, 3): ("SHTREIMEL CRAFT", "Festive Hats", (92, 62, 42)),
                        (4, 3): ("SHALOM PHARMACY", "Open Fri 14:00", (54, 134, 132)),
                    }
                    lbl, sub, awn = names.get((col, row), ("GEULA BUILDING", "", (100, 90, 76)))
                    self._add_building(inner, "apartment", lbl, sub, awning_color=awn, awning_side="N")

    def _build_perimeter_buildings(self) -> None:
        # Outer rim stone buildings strictly inside non-road segments with sidewalk margin
        pad = 16
        # North & South outer bands between each pair of vertical roads
        for col in range(len(V_ROADS) - 1):
            x0 = V_ROADS[col][1] + V_ROADS[col][2] // 2 + pad
            x1 = V_ROADS[col + 1][1] - V_ROADS[col + 1][2] // 2 - pad
            seg_w = x1 - x0
            n_b = max(1, seg_w // 175)
            bw = (seg_w - (n_b - 1) * 14) // n_b
            for i in range(n_b):
                bx = x0 + i * (bw + 14)
                self._add_building(pygame.Rect(bx, 10, bw, 110), "apartment", "", "")
                self._add_building(pygame.Rect(bx, 1900, bw, 90), "apartment", "", "")
        # West & East outer bands between each pair of horizontal roads
        for row in range(len(H_ROADS) - 1):
            y0 = H_ROADS[row][1] + H_ROADS[row][2] // 2 + pad
            y1 = H_ROADS[row + 1][1] - H_ROADS[row + 1][2] // 2 - pad
            seg_h = y1 - y0
            n_b = max(1, seg_h // 155)
            bh = (seg_h - (n_b - 1) * 14) // n_b
            for i in range(n_b):
                by = y0 + i * (bh + 14)
                self._add_building(pygame.Rect(10, by, 90, bh), "apartment", "", "")
                self._add_building(pygame.Rect(2700, by, 90, bh), "apartment", "", "")

    def _build_crosswalks_and_curbs(self) -> None:
        # Zebra crosswalks around every intersection
        for _, hy, hw in H_ROADS:
            for _, vx, vw in V_ROADS:
                # Top & bottom crosswalks (spanning vertical road)
                if hy - hw // 2 - 22 > 20:
                    self.crosswalks.append((pygame.Rect(vx - vw // 2 + 8, hy - hw // 2 - 20, vw - 16, 18), "H"))
                if hy + hw // 2 + 4 < self.height - 20:
                    self.crosswalks.append((pygame.Rect(vx - vw // 2 + 8, hy + hw // 2 + 2, vw - 16, 18), "H"))
                # Left & right crosswalks (spanning horizontal road)
                if vx - vw // 2 - 22 > 20:
                    self.crosswalks.append((pygame.Rect(vx - vw // 2 - 20, hy - hw // 2 + 8, 18, hw - 16), "V"))
                if vx + vw // 2 + 4 < self.width - 20:
                    self.crosswalks.append((pygame.Rect(vx + vw // 2 + 2, hy - hw // 2 + 8, 18, hw - 16), "V"))

        # Curb zones along main streets (red-white illegal, blue-white legal parking, yellow-red bus stops)
        # Legal blue-white parking bays (safe spot near bakery, synagogue, park, gemach)
        blue_bays = [
            (pygame.Rect(830, 714 - 22, 160, 22), "Legal Parking"),  # South of bakery (Malchei Yisrael)
            (pygame.Rect(1280, 714 - 22, 160, 22), "Legal Parking"), # By Kikar Shabbat
            (pygame.Rect(1280, 566, 160, 22), "Synagogue Parking"),  # South side of Beit Midrash
            (pygame.Rect(588, 1210, 22, 140), "Gemach Loading"),     # Near Gemach
            (pygame.Rect(1840, 1006, 140, 22), "Parking"),           # Rabbi Akiva Ave
            (pygame.Rect(2280, 566, 150, 22), "Shtiebel Parking"),   # Near Shtiebel
            (pygame.Rect(340, 566, 140, 22), "Parking"),             # Near Cohen Family
            (pygame.Rect(830, 1421, 140, 22), "Parking"),            # Shmuel HaNavi
        ]
        for r, lbl in blue_bays:
            self.curb_zones.append(CurbZone(r, "blue_white", lbl))

        # Red-white NO PARKING zones (strictly enforced by Wardens!)
        red_zones = [
            (pygame.Rect(1010, 714 - 22, 62, 22), "No Parking - Corner"),
            (pygame.Rect(1490, 714 - 22, 78, 22), "No Parking - Kikar"),
            (pygame.Rect(1755, 714 - 22, 120, 22), "No Parking - Falafel"),
            (pygame.Rect(780, 1006, 120, 22), "No Parking - Hydrant"),
            (pygame.Rect(1440, 1006, 120, 22), "No Parking - Fire Lane"),
            (pygame.Rect(1196, 620, 22, 70), "No Parking - Alley"),
            (pygame.Rect(2101 - 22, 310, 22, 140), "No Parking - Narrow St"),
            (pygame.Rect(1586 - 22, 360, 22, 130), "No Parking - Beit Midrash"),
        ]
        for r, lbl in red_zones:
            self.curb_zones.append(CurbZone(r, "red_white", lbl))

        # Bus stops (yellow-red curb + blue bus shelter on sidewalk!)
        bus_stop_defs = [
            (920, 1006, "Rabbi Akiva Stop", "S"),
            (1940, 1154 - 22, "Malchei / Kikar Stop", "N"),
            (1420, 262 - 22, "Yeshiva Stop", "S"),
            (460, 714 - 22, "Kollel Stop", "S"),
        ]
        for bx, by, name, side in bus_stop_defs:
            r = pygame.Rect(bx - 64, by, 128, 24)
            self.curb_zones.append(CurbZone(r, "bus_stop", name))
            self.bus_stops.append((float(bx), float(by + 12), name))
            sy = by - 22 if side == "N" else by + 36
            self.props.append(Prop(bx, sy, "bus_shelter"))

    def _build_laundry_and_bumps(self) -> None:
        # Colorful hanging laundry lines draping across narrow streets (iconic!)
        laundry_defs = [
            ((1080, 320), (1200, 345)),
            ((1080, 420), (1200, 405)),
            ((1080, 820), (1200, 845)),
            ((1080, 920), (1200, 900)),
            ((1080, 1250), (1200, 1275)),
            ((1080, 1340), (1200, 1320)),
            ((2098, 330), (2222, 355)),
            ((2098, 460), (2222, 442)),
            ((2098, 810), (2222, 832)),
            ((2098, 920), (2222, 904)),
            ((2098, 1230), (2222, 1252)),
            ((2098, 1340), (2222, 1318)),
            ((350, 1418), (370, 1542)),
            ((860, 1418), (885, 1542)),
            ((1860, 1418), (1890, 1542)),
        ]
        palette = COLORS["laundry_colors"]
        for p1, p2 in laundry_defs:
            cols = [self.rng.choice(palette) for _ in range(7)]
            self.laundry_lines.append(LaundryLine(p1, p2, cols, self.rng.randint(0, 9999)))

        # Speed bumps (authentic Israeli 'bamperim'!) near synagogues, schools & markets
        bumps = [
            (pygame.Rect(1480, 566 + 10, 18, 128), "H"),
            (pygame.Rect(1020, 566 + 10, 18, 128), "H"),
            (pygame.Rect(1910, 566 + 10, 18, 128), "H"),
            (pygame.Rect(1360, 1006 + 10, 18, 128), "H"),
            (pygame.Rect(1840, 1006 + 10, 18, 128), "H"),
            (pygame.Rect(1586 + 10, 440, 128, 18), "V"),
            (pygame.Rect(1586 + 10, 880, 128, 18), "V"),
            (pygame.Rect(2101 + 10, 420, 98, 18), "V"),
            (pygame.Rect(610 + 10, 890, 120, 18), "V"),
            (pygame.Rect(1400, 1421 + 10, 18, 98), "H"),
        ]
        for rect, orient in bumps:
            self.speed_bumps.append(SpeedBump(rect, orient))

    def _build_spawn_vehicles(self) -> None:
        # Player's starting family minivan parked neatly outside Zalman's Bakery!
        self.player_spawn = (875.0, 742.0)
        self.spawn_vehicles = [
            # Parked cars ready to drive!
            ("minivan", 910.0, 692.0, 0.0, (198, 206, 214)),     # Silver Mazda 5 right by bakery!
            ("ebike", 815.0, 698.0, -10.0, (58, 158, 152)),     # Teal E-bike beside bakery!
            ("taxi", 1360.0, 694.0, 0.0, (246, 243, 232)),      # Old Taxi by Kikar Shabbat!
            ("van", 590.0, 1280.0, -90.0, (244, 240, 232)),     # Delivery van at Gemach!
            ("minivan", 1350.0, 586.0, 180.0, (62, 86, 126)),   # Navy Minivan by Beit Midrash!
            ("ebike", 1785.0, 698.0, 0.0, (218, 116, 52)),      # Orange E-bike by Falafel!
            ("taxi", 1900.0, 1026.0, 180.0, (246, 243, 232)),   # Second Taxi on Rabbi Akiva!
            ("bus", 920.0, 1034.0, 180.0, (56, 134, 88)),       # Parked Line 402 City Bus!
        ]

    def _build_landmarks(self) -> None:
        defs = [
            LandmarkPoint("bakery", "Zalman's Bakery", 910, 686, 58, COLORS["amber"], "bakery"),
            LandmarkPoint("synagogue", "Beit Midrash Or Shalom", 1390, 594, 68, COLORS["royal_blue"], "synagogue"),
            LandmarkPoint("gemach", "Gemach Chesed", 632, 1288, 62, COLORS["emerald"], "gemach"),
            LandmarkPoint("shtiebel", "Shtiebel Ha'Giv'a", 2390, 594, 68, (48, 138, 148), "synagogue"),
            LandmarkPoint("family_cohen", "Cohen Family", 360, 592, 56, (218, 114, 52), "family"),
            LandmarkPoint("family_levy", "Levy Family", 2180, 860, 56, (166, 82, 148), "family"),
            LandmarkPoint("family_goldstein", "Goldstein Family", 1320, 1450, 56, (66, 138, 196), "family"),
            LandmarkPoint("friend_yossi", "Yossi (Avi's Falafel)", 1810, 696, 54, (46, 152, 96), "friend"),
            LandmarkPoint("friend_mendel", "Mendel (Bus Stop)", 1940, 1126, 54, (62, 118, 196), "friend"),
            LandmarkPoint("friend_chaim", "Chaim (Makolet)", 950, 1126, 54, (196, 142, 48), "friend"),
            LandmarkPoint("park", "Kikar Shabbat Square", 1390, 860, 80, (124, 164, 96), "park"),
        ]
        for lm in defs:
            self.landmarks[lm.id] = lm

    def is_on_road(self, x: float, y: float) -> bool:
        for r in self.road_rects:
            if r.collidepoint(x, y):
                return True
        return False

    def is_on_speed_bump(self, x: float, y: float) -> bool:
        for sb in self.speed_bumps:
            if sb.rect.collidepoint(x, y):
                return True
        return False

    def get_curb_zone(self, x: float, y: float) -> Optional[CurbZone]:
        for cz in self.curb_zones:
            if cz.rect.collidepoint(x, y):
                return cz
        return None

    def get_road_name(self, x: float, y: float) -> str:
        for seg in self.roads:
            if seg.rect.collidepoint(x, y):
                return seg.name
        return "Sidewalk / Courtyard"

    def collide_circle_buildings(self, x: float, y: float, radius: float) -> Tuple[float, float, bool]:
        """Push a circle out of any building rect and world boundaries."""
        hit = False
        margin = radius + 8
        if x < margin:
            x, hit = margin, True
        elif x > self.width - margin:
            x, hit = self.width - margin, True
        if y < margin:
            y, hit = margin, True
        elif y > self.height - margin:
            y, hit = self.height - margin, True

        for b in self.building_rects:
            cx = max(b.left, min(x, b.right))
            cy = max(b.top, min(y, b.bottom))
            dx = x - cx
            dy = y - cy
            dist_sq = dx * dx + dy * dy
            if dist_sq < radius * radius:
                hit = True
                if dist_sq > 0.0001:
                    dist = dist_sq ** 0.5
                    overlap = radius - dist
                    x += (dx / dist) * overlap
                    y += (dy / dist) * overlap
                else:
                    # Inside rect — push to nearest edge
                    dl = abs(x - b.left)
                    dr = abs(b.right - x)
                    dt = abs(y - b.top)
                    db = abs(b.bottom - y)
                    m = min(dl, dr, dt, db)
                    if m == dl:
                        x = b.left - radius
                    elif m == dr:
                        x = b.right + radius
                    elif m == dt:
                        y = b.top - radius
                    else:
                        y = b.bottom + radius
        return x, y, hit

    def random_road_spawn(self, rng: random.Random) -> Tuple[float, float, float, str, int]:
        """Return (x, y, angle_deg, orientation, lane_idx) on a right-hand traffic lane."""
        if rng.random() < 0.55:
            idx = rng.randrange(len(H_ROADS))
            _, hy, hw = H_ROADS[idx]
            eastbound = rng.random() < 0.5
            y = hy + hw * 0.25 if eastbound else hy - hw * 0.25
            x = rng.uniform(220, self.width - 220)
            angle = 0.0 if eastbound else 180.0
            return x, y, angle, "H", idx
        else:
            idx = rng.randrange(len(V_ROADS))
            _, vx, vw = V_ROADS[idx]
            southbound = rng.random() < 0.5
            x = vx - vw * 0.25 if southbound else vx + vw * 0.25
            y = rng.uniform(240, self.height - 240)
            angle = 90.0 if southbound else -90.0
            return x, y, angle, "V", idx

    def nearest_intersection(self, x: float, y: float) -> Tuple[int, int]:
        vx = min(V_ROADS, key=lambda r: abs(r[1] - x))[1]
        hy = min(H_ROADS, key=lambda r: abs(r[1] - y))[1]
        return vx, hy
