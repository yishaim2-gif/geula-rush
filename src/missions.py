"""Mission state machines for Erev Shabbat Rush, Minyan Run, and Gemach Delivery."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from src.config import FRIEND_LINES, MISSION_META
from src.world import World


@dataclass
class MissionResult:
    mission_id: str
    title: str
    success: bool
    headline: str
    summary: str
    base_reward: int = 0
    time_bonus: int = 0
    extra_bonus: int = 0
    extra_label: str = ""
    total_reward: int = 0


@dataclass
class ActiveMission:
    id: str
    title: str
    stage: str  # "pickup" / "deliver" / "return"
    time_left: float
    time_limit: float
    objective_text: str
    targets: List[str] = field(default_factory=list)  # remaining landmark IDs
    completed_count: int = 0
    total_count: int = 3
    color: Tuple[int, int, int] = (232, 146, 38)
    siren_played: bool = False
    hint_timer: float = 0.0
    # Gemach specifics
    cargo_total: int = 8
    cargo_lost: int = 0

    def progress_text(self) -> str:
        if self.id == "gemach":
            if self.stage == "pickup":
                return "Load at Gemach"
            return f"{self.cargo_total - self.cargo_lost}/{self.cargo_total} items"
        if self.id == "minyan":
            if self.stage == "return":
                return "To Beit Midrash!"
            return f"{self.completed_count}/{self.total_count} friends"
        if self.stage == "pickup":
            return "Load Challah"
        return f"{self.completed_count}/{self.total_count} families"


class MissionManager:
    """Manages starting, updating, and completing the 3 neighborhood missions."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.active: Optional[ActiveMission] = None
        self.completed_ids: set[str] = set()
        self.last_result: Optional[MissionResult] = None

    def start(self, mission_id: str) -> ActiveMission:
        meta = MISSION_META[mission_id]
        self.last_result = None
        if mission_id == "challah":
            m = ActiveMission(
                id="challah",
                title=meta["title"],
                stage="pickup",
                time_left=meta["time_limit"],
                time_limit=meta["time_limit"],
                objective_text="Pick up hot Challah & kugel at Zalman's Bakery!",
                targets=["bakery"],
                completed_count=0,
                total_count=3,
                color=meta["color"],
            )
        elif mission_id == "minyan":
            m = ActiveMission(
                id="minyan",
                title=meta["title"],
                stage="pickup",
                time_left=meta["time_limit"],
                time_limit=meta["time_limit"],
                objective_text="Pick up 3 friends: Yossi, Mendel & Chaim!",
                targets=["friend_yossi", "friend_mendel", "friend_chaim"],
                completed_count=0,
                total_count=3,
                color=meta["color"],
            )
        else:
            m = ActiveMission(
                id="gemach",
                title=meta["title"],
                stage="pickup",
                time_left=meta["time_limit"],
                time_limit=meta["time_limit"],
                objective_text="Drive a Minivan, Van, or Bus to Gemach Chesed to load chairs & tables!",
                targets=["gemach"],
                completed_count=0,
                total_count=8,
                color=meta["color"],
                cargo_total=8,
                cargo_lost=0,
            )
        self.active = m
        return m

    def cancel(self) -> None:
        self.active = None

    def get_nearest_target(self, px: float, py: float) -> Optional[Tuple[str, float, float, str, Tuple[int, int, int]]]:
        if self.active is None or not self.active.targets:
            return None
        best = None
        best_d = 1e18
        for tid in self.active.targets:
            lm = self.world.landmarks.get(tid)
            if lm is None:
                continue
            d = math.hypot(lm.x - px, lm.y - py)
            if d < best_d:
                best_d = d
                best = (lm.id, lm.x, lm.y, lm.name, self.active.color)
        return best

    def get_all_targets(self) -> List[Tuple[str, float, float, str, Tuple[int, int, int]]]:
        if self.active is None:
            return []
        res = []
        for tid in self.active.targets:
            lm = self.world.landmarks.get(tid)
            if lm:
                res.append((lm.id, lm.x, lm.y, lm.name, self.active.color))
        return res

    def fail_timeout(self) -> MissionResult:
        m = self.active
        assert m is not None
        if m.id == "challah":
            headline = "Shabbat Siren Sounded!"
            summary = f"You delivered {m.completed_count}/3 families. Next time beat the siren!"
        elif m.id == "minyan":
            headline = "Minyan Started Early!"
            summary = f"Picked up {m.completed_count}/3 friends. Give them a quick honk next run!"
        else:
            headline = "Simcha Hall Closed!"
            summary = "Time ran out before the chairs arrived. Try taking Rabbi Akiva Ave!"
        res = MissionResult(
            mission_id=m.id,
            title=m.title,
            success=False,
            headline=headline,
            summary=summary,
        )
        self.last_result = res
        self.active = None
        return res

    def complete(self, extra_bonus: int = 0, extra_label: str = "") -> MissionResult:
        m = self.active
        assert m is not None
        meta = MISSION_META[m.id]
        base = int(meta["reward"])
        t_bonus = int(m.time_left * 6.0)
        total = base + t_bonus + extra_bonus
        self.completed_ids.add(m.id)

        if m.id == "challah":
            headline = "SHABBAT SHALOM!"
            summary = "All 3 families received warm Challah & kugel before the siren!"
        elif m.id == "minyan":
            headline = "BORCHU! Minyan Made!"
            summary = "Yossi, Mendel & Chaim arrived at Beit Midrash just in time!"
        else:
            intact = max(0, m.cargo_total - m.cargo_lost)
            headline = "MAZAL TOV!"
            summary = f"{intact}/{m.cargo_total} chairs & tables reached Shtiebel Ha'Giv'a safely!"

        res = MissionResult(
            mission_id=m.id,
            title=m.title,
            success=True,
            headline=headline,
            summary=summary,
            base_reward=base,
            time_bonus=t_bonus,
            extra_bonus=extra_bonus,
            extra_label=extra_label,
            total_reward=total,
        )
        self.last_result = res
        self.active = None
        return res

    @staticmethod
    def friend_line(idx: int) -> str:
        return FRIEND_LINES[idx % len(FRIEND_LINES)]
