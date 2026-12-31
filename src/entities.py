"""Game entities: Player, Vehicles, Pedestrians, Wardens, Cargo, Particles, Bubbles."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from src.config import COLORS, PLAYER_RADIUS, VEHICLE_SPECS


@dataclass
class Vehicle:
    id: int
    kind: str
    x: float
    y: float
    angle: float  # degrees, 0 = east (+x), 90 = south (+y)
    color: Tuple[int, int, int]
    speed: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    steer_input: float = 0.0
    is_ai: bool = False
    is_inspector: bool = False
    ai_orientation: str = "H"
    ai_road_idx: int = 0
    ai_dir: int = 1  # +1 east/south, -1 west/north
    ai_target_speed: float = 125.0
    ai_turn_cooldown: float = 0.0
    ai_stop_timer: float = 0.0
    # Visual & gameplay state
    horn_timer: float = 0.0
    siren_phase: float = 0.0
    brake_lights: bool = False
    illegal_park_timer: float = 0.0
    legal_park_timer: float = 0.0
    # Mission cargo / passengers
    has_challah: bool = False
    challah_crates: int = 0
    passengers: List[str] = field(default_factory=list)  # Minyan friend names
    cargo_items: List[str] = field(default_factory=list)  # "chair" / "table"
    cargo_stability: float = 0.0  # 0.0 calm .. 1.0 about to drop!
    cargo_shake: float = 0.0
    bump_cooldown: float = 0.0

    @property
    def spec(self) -> dict:
        return VEHICLE_SPECS[self.kind]

    @property
    def length(self) -> float:
        return float(self.spec["length"])

    @property
    def width(self) -> float:
        return float(self.spec["width"])

    @property
    def collision_radius(self) -> float:
        return (self.length * 0.36 + self.width * 0.42) * 0.52

    @property
    def can_gemach(self) -> bool:
        return bool(self.spec["can_gemach"])

    @property
    def can_minyan(self) -> bool:
        return bool(self.spec["can_minyan"])

    def forward_vec(self) -> Tuple[float, float]:
        rad = math.radians(self.angle)
        return math.cos(rad), math.sin(rad)

    def heading_to(self, tx: float, ty: float) -> float:
        return math.degrees(math.atan2(ty - self.y, tx - self.x))


@dataclass
class Player:
    x: float
    y: float
    angle: float = -90.0
    radius: float = PLAYER_RADIUS
    walk_phase: float = 0.0
    in_vehicle: Optional[Vehicle] = None
    carrying: str = ""  # "", "challah", "chairs"
    speech_text: str = ""
    speech_timer: float = 0.0
    jogging: bool = False

    def say(self, text: str, duration: float = 2.6) -> None:
        self.speech_text = text
        self.speech_timer = duration


@dataclass
class Pedestrian:
    id: int
    x: float
    y: float
    angle: float
    style: str  # "man_hat", "man_shtreimel", "man_kippah", "woman_tichel", "woman_sheitel", "woman_beret", "boy", "girl"
    clothing_color: Tuple[int, int, int]
    head_color: Tuple[int, int, int]
    skin_color: Tuple[int, int, int]
    accessory: str = "none"  # "none", "challah_bag", "tallit_bag", "stroller", "shopping_bag"
    speed: float = 34.0
    walk_phase: float = 0.0
    # Patrol around a sidewalk block perimeter
    block_idx: int = 0
    edge: int = 0  # 0=top, 1=right, 2=bottom, 3=left
    clockwise: bool = True
    # Polite humor reactions (never injured!)
    hop_timer: float = 0.0
    hop_cooldown: float = 0.0
    speech_text: str = ""
    speech_timer: float = 0.0
    # Mission friend flag
    is_friend: bool = False
    friend_id: str = ""
    friend_name: str = ""
    active: bool = True

    def say(self, text: str, duration: float = 2.5) -> None:
        self.speech_text = text
        self.speech_timer = duration


@dataclass
class Warden:
    id: int
    x: float
    y: float
    angle: float = 0.0
    walk_phase: float = 0.0
    megaphone_timer: float = 0.0
    speech_text: str = ""
    speech_timer: float = 0.0
    vehicle: Optional[Vehicle] = None
    active: bool = True
    dismiss_timer: float = 0.0

    def say(self, text: str, duration: float = 2.8) -> None:
        self.speech_text = text
        self.speech_timer = duration
        self.megaphone_timer = 1.4


@dataclass
class DroppedItem:
    x: float
    y: float
    vx: float
    vy: float
    z: float
    vz: float
    angle: float
    kind: str  # "chair" or "table"
    life: float = 18.0
    bounced: bool = False


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: Tuple[int, int, int]
    life: float
    max_life: float
    alpha: int = 200
    kind: str = "circle"  # "circle", "steam", "ring", "confetti"


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: Tuple[int, int, int]
    life: float = 1.6
    max_life: float = 1.6
    vy: float = -34.0


def make_random_pedestrian(
    ped_id: int,
    rng: random.Random,
    x: float,
    y: float,
    block_idx: int,
    edge: int,
) -> Pedestrian:
    roll = rng.random()
    skin = rng.choice([COLORS["skin_warm"], COLORS["skin_light"], COLORS["skin_olive"]])
    if roll < 0.24:
        style = "man_hat"
        cloth = rng.choice([COLORS["suit_black"], COLORS["suit_charcoal"]])
        head = COLORS["hat_black"]
        acc = rng.choice(["none", "none", "challah_bag", "tallit_bag"])
    elif roll < 0.34:
        style = "man_shtreimel"
        cloth = COLORS["suit_black"]
        head = COLORS["shtreimel_fur"]
        acc = rng.choice(["none", "tallit_bag"])
    elif roll < 0.50:
        style = "man_kippah"
        cloth = rng.choice([COLORS["shirt_white"], (54, 68, 96), (72, 76, 84)])
        head = rng.choice(COLORS["kippah_colors"])
        acc = rng.choice(["none", "challah_bag", "shopping_bag"])
    elif roll < 0.66:
        style = "woman_tichel"
        cloth = rng.choice(COLORS["modest_dresses"])
        head = rng.choice(COLORS["head_cover_colors"])
        acc = rng.choice(["none", "shopping_bag", "stroller"])
    elif roll < 0.80:
        style = "woman_sheitel"
        cloth = rng.choice(COLORS["modest_dresses"])
        head = rng.choice([(78, 56, 42), (112, 78, 48), (56, 42, 34), (92, 62, 40)])
        acc = rng.choice(["none", "shopping_bag", "stroller"])
    elif roll < 0.90:
        style = "woman_beret"
        cloth = rng.choice(COLORS["modest_dresses"])
        head = rng.choice([(48, 58, 86), (112, 54, 64), (64, 88, 74)])
        acc = rng.choice(["none", "shopping_bag"])
    elif roll < 0.95:
        style = "boy"
        cloth = COLORS["shirt_white"]
        head = rng.choice(COLORS["kippah_colors"])
        acc = "none"
    else:
        style = "girl"
        cloth = rng.choice([(132, 78, 102), (76, 108, 146), (86, 128, 98), (156, 118, 82)])
        head = rng.choice([(92, 64, 44), (66, 48, 34), (118, 84, 52)])
        acc = "none"

    speed = rng.uniform(26.0, 44.0) if "stroller" not in acc else rng.uniform(22.0, 30.0)
    return Pedestrian(
        id=ped_id,
        x=x,
        y=y,
        angle=0.0,
        style=style,
        clothing_color=cloth,
        head_color=head,
        skin_color=skin,
        accessory=acc,
        speed=speed,
        walk_phase=rng.uniform(0.0, math.tau),
        block_idx=block_idx,
        edge=edge,
        clockwise=rng.random() < 0.5,
    )
