"""Core game engine: state machine, GTA-style arcade physics, AI, missions, and wardens."""

from __future__ import annotations

import math
import random
import sys
from typing import List, Optional, Tuple

import pygame

from src.config import (
    COLORS,
    FPS,
    ILLEGAL_PARK_GRACE,
    MISSION_META,
    PEDESTRIAN_LINES,
    PLAYER_JOG_SPEED,
    PLAYER_WALK_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHAILAH_COOL_RATE,
    SHAILAH_EVADE_COOL_RATE,
    SHAILAH_MAX,
    SPEED_LIMIT_NEIGHBORHOOD,
    TITLE,
    VEHICLE_SPECS,
    WARDEN_LINES,
    WARDEN_WARNING_COOLDOWN,
)
from src.entities import (
    DroppedItem,
    FloatingText,
    Particle,
    Pedestrian,
    Player,
    Vehicle,
    Warden,
    make_random_pedestrian,
)
from src.missions import MissionManager
from src.renderer import WorldRenderer
from src.sound import SoundManager
from src.ui import GameUI
from src.world import H_ROADS, V_ROADS, World


def _angle_diff(a: float, b: float) -> float:
    return (b - a + 180.0) % 360.0 - 180.0


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


class Game:
    """Main Geula Rush game controller."""

    def __init__(self, headless: bool = False) -> None:
        if not pygame.get_init():
            pygame.init()
        flags = 0
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.headless = headless

        self.rng = random.Random(2026)
        self.world = World(seed=42)
        self.renderer = WorldRenderer(self.world)
        self.ui = GameUI(self.world)
        self.sound = SoundManager(enabled=not headless)
        self.missions = MissionManager(self.world)

        self.state = "menu"  # "menu", "playing", "paused", "result"
        self.show_controls = False
        self.running = True
        self.time_now = 0.0

        # Score & progression
        self.score = 0
        self.best_score = 0
        self.shailah = 0.0
        self.warden_msg = ""
        self.warden_msg_timer = 0.0
        self.warden_cooldown = 0.0
        self.last_mission_id = "challah"
        self.neat_park_rewarded = False
        self.parking_status = ""

        # World entities
        self.next_entity_id = 1
        self.player = Player(self.world.player_spawn[0], self.world.player_spawn[1])
        self.vehicles: List[Vehicle] = []
        self.pedestrians: List[Pedestrian] = []
        self.friend_peds: List[Pedestrian] = []
        self.wardens: List[Warden] = []
        self.dropped_items: List[DroppedItem] = []
        self.particles: List[Particle] = []
        self.floating_texts: List[FloatingText] = []

        # Camera
        self.cam_x = 1280.0
        self.cam_y = 740.0
        self.shake_timer = 0.0
        self.shake_mag = 0.0

        # Input debounce / beacon cooldown
        self.beacon_cooldown = 0.0
        self.speeding_timer = 0.0
        self.steam_timer = 0.0

        self._populate_world()
        self.sound.start_music()

    def _new_id(self) -> int:
        self.next_entity_id += 1
        return self.next_entity_id

    def _populate_world(self) -> None:
        self.vehicles.clear()
        self.pedestrians.clear()
        self.friend_peds.clear()
        self.wardens.clear()
        self.dropped_items.clear()
        self.particles.clear()
        self.floating_texts.clear()

        # Reset player outside Zalman's Bakery
        self.player = Player(self.world.player_spawn[0], self.world.player_spawn[1], angle=-90.0)

        # Parked player-usable vehicles
        for kind, x, y, ang, col in self.world.spawn_vehicles:
            self.vehicles.append(Vehicle(self._new_id(), kind, x, y, ang, col, is_ai=False))

        # Lively neighborhood AI traffic
        traffic_mix = ["minivan", "minivan", "taxi", "taxi", "ebike", "ebike", "van", "bus", "bus"]
        for i in range(13):
            kind = traffic_mix[i % len(traffic_mix)]
            x, y, ang, orient, ridx = self.world.random_road_spawn(self.rng)
            # Avoid overlapping another vehicle right on spawn
            if any(math.hypot(v.x - x, v.y - y) < 130 for v in self.vehicles):
                continue
            col = self.rng.choice(VEHICLE_SPECS[kind]["colors"])
            ai_dir = 1 if (orient == "H" and abs(ang) < 45) or (orient == "V" and ang > 0) else -1
            base_sp = 95.0 if kind == "bus" else 135.0 if kind == "ebike" else 120.0
            self.vehicles.append(
                Vehicle(
                    self._new_id(),
                    kind,
                    x,
                    y,
                    ang,
                    col,
                    speed=base_sp * 0.7,
                    is_ai=True,
                    ai_orientation=orient,
                    ai_road_idx=ridx,
                    ai_dir=ai_dir,
                    ai_target_speed=base_sp + self.rng.uniform(-14, 22),
                )
            )

        # Respectful Haredi pedestrians strolling every block sidewalk
        pid = 1
        for b_idx, blk in enumerate(self.world.sidewalk_blocks):
            count = 3 if b_idx in (6, 7, 8, 11) else 2  # busier around bakery, Kikar, falafel
            for _ in range(count):
                edge = self.rng.randrange(4)
                px, py = self._point_on_block_edge(blk, edge, self.rng.uniform(0.15, 0.85))
                self.pedestrians.append(make_random_pedestrian(pid, self.rng, px, py, b_idx, edge))
                pid += 1

    def _point_on_block_edge(self, blk: pygame.Rect, edge: int, frac: float) -> Tuple[float, float]:
        inset = 16
        if edge == 0:  # top sidewalk (west -> east)
            return blk.left + inset + (blk.width - inset * 2) * frac, blk.top + inset
        elif edge == 1:  # right sidewalk
            return blk.right - inset, blk.top + inset + (blk.height - inset * 2) * frac
        elif edge == 2:  # bottom sidewalk
            return blk.left + inset + (blk.width - inset * 2) * frac, blk.bottom - inset
        else:  # left sidewalk
            return blk.left + inset, blk.top + inset + (blk.height - inset * 2) * frac

    def start_free_roam(self) -> None:
        self.clear_mission_cargo()
        self.missions.cancel()
        self._clear_friends()
        self.state = "playing"
        self.show_controls = False
        self.beacon_cooldown = 1.5
        self.cam_x, self.cam_y = self.player.x, self.player.y
        self.sound.play("ui_click")

    def start_mission(self, mission_id: str) -> None:
        self.last_mission_id = mission_id
        self.clear_mission_cargo()
        self._clear_friends()
        self.dropped_items.clear()
        self.floating_texts.clear()
        m = self.missions.start(mission_id)
        self.state = "playing"
        self.show_controls = False
        self.sound.play("mission_start")

        # Conveniently put player in/next to an appropriate starting spot so play feels snappy!
        if mission_id == "challah":
            # Auto-pickup immediately if already parked right outside Zalman's Bakery!
            bk = self.world.landmarks["bakery"]
            px, py = self._player_pos()
            if math.hypot(px - bk.x, py - bk.y) < 120:
                self._load_challah()
        elif mission_id == "minyan":
            self._spawn_minyan_friends()
        elif mission_id == "gemach":
            self._spawn_gemach_hint_note()

        self._add_float(self._player_pos()[0], self._player_pos()[1] - 32, f"Mission: {m.title}!", m.color)

    def _spawn_minyan_friends(self) -> None:
        self._clear_friends()
        specs = [
            ("friend_yossi", "Yossi", "man_hat", COLORS["suit_black"], COLORS["hat_black"]),
            ("friend_mendel", "Mendel", "man_shtreimel", COLORS["suit_black"], COLORS["shtreimel_fur"]),
            ("friend_chaim", "Chaim", "man_kippah", COLORS["shirt_white"], (46, 94, 166)),
        ]
        for fid, fname, style, cloth, head in specs:
            lm = self.world.landmarks[fid]
            p = Pedestrian(
                id=self._new_id(),
                x=lm.x,
                y=lm.y,
                angle=90.0,
                style=style,
                clothing_color=cloth,
                head_color=head,
                skin_color=COLORS["skin_warm"],
                accessory="tallit_bag",
                speed=0.0,
                is_friend=True,
                friend_id=fid,
                friend_name=fname,
            )
            self.friend_peds.append(p)
            self.pedestrians.append(p)

    def _clear_friends(self) -> None:
        for fp in self.friend_peds:
            fp.active = False
        self.pedestrians = [p for p in self.pedestrians if not p.is_friend]
        self.friend_peds.clear()

    def _spawn_gemach_hint_note(self) -> None:
        if self.player.in_vehicle is not None and not self.player.in_vehicle.can_gemach:
            self.player.say("Need a Minivan, Van, or Bus for chairs!")

    def clear_mission_cargo(self) -> None:
        self.player.carrying = ""
        for v in self.vehicles:
            v.has_challah = False
            v.challah_crates = 0
            v.passengers.clear()
            v.cargo_items.clear()
            v.cargo_stability = 0.0
            v.cargo_shake = 0.0

    def _player_pos(self) -> Tuple[float, float]:
        if self.player.in_vehicle is not None:
            return self.player.in_vehicle.x, self.player.in_vehicle.y
        return self.player.x, self.player.y

    def _nearest_usable_vehicle(self, max_dist: float = 72.0) -> Optional[Vehicle]:
        best = None
        best_d = max_dist
        for v in self.vehicles:
            if v.is_inspector:
                continue
            d = math.hypot(v.x - self.player.x, v.y - self.player.y)
            reach = max_dist + (22.0 if v.kind == "bus" else 0.0)
            if d < reach and d < best_d:
                best = v
                best_d = d
        return best

    def _try_toggle_vehicle(self) -> None:
        if self.player.in_vehicle is not None:
            v = self.player.in_vehicle
            # Exit slightly to driver's left side; if blocked, try right/behind
            rad = math.radians(v.angle)
            offsets = [
                (math.sin(rad) * (v.width * 0.72 + 12), -math.cos(rad) * (v.width * 0.72 + 12)),
                (-math.sin(rad) * (v.width * 0.72 + 12), math.cos(rad) * (v.width * 0.72 + 12)),
                (-math.cos(rad) * (v.length * 0.65 + 10), -math.sin(rad) * (v.length * 0.65 + 10)),
            ]
            ex, ey = v.x + offsets[0][0], v.y + offsets[0][1]
            for ox, oy in offsets:
                cx, cy = v.x + ox, v.y + oy
                px, py, hit = self.world.collide_circle_buildings(cx, cy, self.player.radius)
                if not hit:
                    ex, ey = px, py
                    break
            self.player.x = ex
            self.player.y = ey
            self.player.angle = v.angle
            self.player.in_vehicle = None
            v.brake_lights = False
            self.sound.play("exit_car")
            if v.has_challah:
                self.player.carrying = "challah"
        else:
            cand = self._nearest_usable_vehicle()
            if cand is not None:
                cand.is_ai = False
                cand.speed *= 0.25
                self.player.in_vehicle = cand
                if self.player.carrying == "challah":
                    cand.has_challah = True
                    cand.challah_crates = 3
                    self.player.carrying = ""
                self.sound.play("enter_car")
                self._add_float(cand.x, cand.y - 26, cand.spec["short_name"], COLORS["gold_bright"])
                if cand.kind == "ebike":
                    self.player.say("Zoom zoom on the E-Bike!")
                elif cand.kind == "bus":
                    self.player.say("All aboard Line 402!")
                elif cand.kind == "taxi":
                    self.player.say("Shalom! Where to?")

    def _honk(self) -> None:
        if self.player.in_vehicle is not None:
            v = self.player.in_vehicle
            if v.horn_timer > 0.05:
                return
            v.horn_timer = 0.45
            htype = v.spec["horn_type"]
            self.sound.play(f"horn_{htype}", volume=0.85)
            # Polite pedestrian reaction + Minyan friends waving!
            for p in self.pedestrians:
                if not p.active:
                    continue
                d = math.hypot(p.x - v.x, p.y - v.y)
                if p.is_friend and d < 180:
                    p.hop_timer = 0.45
                    p.say("Over here! Hurry!")
                elif d < 130 and p.hop_cooldown <= 0:
                    p.hop_timer = 0.42
                    p.hop_cooldown = 3.0
                    if self.rng.random() < 0.65:
                        p.say(self.rng.choice(PEDESTRIAN_LINES))
            # AI traffic politely nudges speed down briefly if directly in front
            fx, fy = v.forward_vec()
            for o in self.vehicles:
                if o is v or not o.is_ai:
                    continue
                dx, dy = o.x - v.x, o.y - v.y
                if 0 < dx * fx + dy * fy < 160 and abs(dx * (-fy) + dy * fx) < 42:
                    o.ai_target_speed = max(o.ai_target_speed, 130.0)
        else:
            self.player.say("Excuse me! Shalom!")
            self.sound.play("ped_hop", volume=0.5)

    def _add_float(self, x: float, y: float, text: str, color: Tuple[int, int, int]) -> None:
        # Stack vertically if another floating popup is already nearby
        adjusted_y = y
        for _ in range(5):
            if any(abs(ft.x - x) < 120 and abs(ft.y - adjusted_y) < 22 for ft in self.floating_texts):
                adjusted_y -= 24
            else:
                break
        self.floating_texts.append(FloatingText(x, adjusted_y, text, color))

    def _add_score(self, pts: int, x: float, y: float, label: str = "") -> None:
        self.score = max(0, self.score + pts)
        if self.score > self.best_score:
            self.best_score = self.score
        msg = f"+{pts} {label}".strip() if pts > 0 else f"{pts} {label}".strip()
        col = COLORS["gold_bright"] if pts > 0 else COLORS["crimson"]
        self._add_float(x, y, msg, col)

    def _spawn_confetti(self, x: float, y: float, count: int = 24) -> None:
        palette = [COLORS["gold_bright"], COLORS["emerald"], COLORS["royal_blue"], COLORS["amber"], COLORS["cream"]]
        for _ in range(count):
            ang = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(45, 165)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(ang) * sp,
                    vy=math.sin(ang) * sp - 25,
                    radius=self.rng.uniform(3, 6),
                    color=self.rng.choice(palette),
                    life=self.rng.uniform(0.55, 1.15),
                    max_life=1.15,
                    alpha=240,
                )
            )

    def _handle_button(self, bid: str) -> None:
        self.sound.play("ui_click")
        if bid == "start_free":
            self.start_free_roam()
        elif bid.startswith("mission_"):
            self.start_mission(bid.replace("mission_", ""))
        elif bid.startswith("quick_"):
            self.start_mission(bid.replace("quick_", ""))
        elif bid == "controls":
            self.show_controls = not self.show_controls
        elif bid == "close_controls":
            self.show_controls = False
        elif bid in ("toggle_sound", "hud_sound"):
            self.sound.toggle()
        elif bid == "hud_pause":
            self.state = "paused"
            self.show_controls = False
        elif bid == "resume":
            self.state = "playing"
            self.show_controls = False
        elif bid == "restart_mission":
            self.start_mission(self.missions.active.id if self.missions.active else self.last_mission_id)
        elif bid == "free_roam":
            self.start_free_roam()
        elif bid == "main_menu":
            self.state = "menu"
            self.show_controls = False
        elif bid == "result_retry":
            mid = self.missions.last_result.mission_id if self.missions.last_result else self.last_mission_id
            self.start_mission(mid)
        elif bid == "result_continue":
            self.start_free_roam()
        elif bid == "quit":
            self.running = False

    def handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
                return
            elif ev.type == pygame.MOUSEMOTION:
                self.ui.update_hover(ev.pos)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                bid = self.ui.handle_click(ev.pos)
                if bid:
                    self._handle_button(bid)
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_m:
                    self.sound.toggle()
                elif self.state == "menu":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.start_free_roam()
                    elif ev.key == pygame.K_1:
                        self.start_mission("challah")
                    elif ev.key == pygame.K_2:
                        self.start_mission("minyan")
                    elif ev.key == pygame.K_3:
                        self.start_mission("gemach")
                    elif ev.key == pygame.K_ESCAPE:
                        if self.show_controls:
                            self.show_controls = False
                        else:
                            self.running = False
                elif self.state == "playing":
                    if ev.key in (pygame.K_p, pygame.K_ESCAPE):
                        self.state = "paused"
                        self.show_controls = False
                    elif ev.key in (pygame.K_e, pygame.K_f, pygame.K_RETURN):
                        self._try_toggle_vehicle()
                    elif ev.key == pygame.K_h:
                        self._honk()
                    elif ev.key == pygame.K_1 and self.missions.active is None:
                        self.start_mission("challah")
                    elif ev.key == pygame.K_2 and self.missions.active is None:
                        self.start_mission("minyan")
                    elif ev.key == pygame.K_3 and self.missions.active is None:
                        self.start_mission("gemach")
                elif self.state == "paused":
                    if ev.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                        if self.show_controls:
                            self.show_controls = False
                        else:
                            self.state = "playing"
                elif self.state == "result":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.start_free_roam()
                    elif ev.key == pygame.K_r:
                        mid = self.missions.last_result.mission_id if self.missions.last_result else self.last_mission_id
                        self.start_mission(mid)

    def update(self, dt: float) -> None:
        dt = min(dt, 0.05)
        self.time_now += dt

        if self.state == "paused":
            return

        if self.state == "menu":
            # Gentle live showcase pan around Geula/Bnei Brak
            self.cam_x = 1320.0 + math.sin(self.time_now * 0.16) * 320.0
            self.cam_y = 780.0 + math.cos(self.time_now * 0.12) * 180.0
            self._update_ai_traffic(dt)
            self._update_pedestrians(dt)
            self._update_particles(dt)
            return

        if self.state == "result":
            self._update_ai_traffic(dt)
            self._update_pedestrians(dt)
            self._update_particles(dt)
            return

        # PLAYING state
        keys = pygame.key.get_pressed()
        self.beacon_cooldown = max(0.0, self.beacon_cooldown - dt)
        self.warden_cooldown = max(0.0, self.warden_cooldown - dt)
        if self.warden_msg_timer > 0:
            self.warden_msg_timer -= dt
            if self.warden_msg_timer <= 0:
                self.warden_msg = ""
        if self.player.speech_timer > 0:
            self.player.speech_timer -= dt

        self._update_player(dt, keys)
        self._update_ai_traffic(dt)
        self._update_vehicle_collisions(dt)
        self._update_pedestrians(dt)
        self._update_shailah_and_wardens(dt)
        self._update_missions(dt)
        self._update_dropped_items(dt)
        self._update_particles(dt)
        self._update_camera(dt)

    def _update_player(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        self.parking_status = ""
        if self.player.in_vehicle is None:
            mx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0)
            my = (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0) - (1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0)
            jog = bool(keys[pygame.K_SPACE] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
            self.player.jogging = jog
            if mx != 0 or my != 0:
                mag = math.hypot(mx, my)
                mx /= mag
                my /= mag
                spd = PLAYER_JOG_SPEED if jog else PLAYER_WALK_SPEED
                nx = self.player.x + mx * spd * dt
                ny = self.player.y + my * spd * dt
                nx, ny, _ = self.world.collide_circle_buildings(nx, ny, self.player.radius)
                self.player.x, self.player.y = nx, ny
                self.player.angle = math.degrees(math.atan2(my, mx))
                self.player.walk_phase += dt * (11.5 if jog else 7.8)
            else:
                self.player.walk_phase *= 0.85
            return

        # Driving player vehicle
        v = self.player.in_vehicle
        spec = v.spec
        v.horn_timer = max(0.0, v.horn_timer - dt)
        v.bump_cooldown = max(0.0, v.bump_cooldown - dt)

        throttle = (1.0 if keys[pygame.K_w] or keys[pygame.K_UP] else 0.0) - (1.0 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0.0)
        steer = (1.0 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0.0) - (1.0 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0.0)
        handbrake = bool(keys[pygame.K_SPACE])
        v.steer_input = steer
        v.brake_lights = handbrake or (throttle < 0 and v.speed > 10)

        prev_speed = v.speed
        if handbrake:
            drag = spec["brake"] * 1.35 * dt
            if abs(v.speed) <= drag:
                v.speed = 0.0
            else:
                v.speed -= math.copysign(drag, v.speed)
            if abs(prev_speed) > 130 and self.rng.random() < 0.25:
                self.sound.play("brake_chirp", volume=0.35)
                self.particles.append(Particle(v.x, v.y, self.rng.uniform(-16, 16), self.rng.uniform(-16, 16), 5, (218, 214, 206), 0.35, 0.35, 110))
        elif throttle > 0:
            if v.speed < 0:
                v.speed += spec["brake"] * dt
            else:
                v.speed += spec["accel"] * dt
        elif throttle < 0:
            if v.speed > 0:
                v.speed -= spec["brake"] * dt
            else:
                v.speed -= spec["accel"] * 0.68 * dt
        else:
            # Gentle rolling friction
            roll = 135.0 * dt
            if abs(v.speed) <= roll:
                v.speed = 0.0
            else:
                v.speed -= math.copysign(roll, v.speed)

        # Slightly slower off-road (sidewalks/parks) for realism!
        on_road = self.world.is_on_road(v.x, v.y)
        max_spd = spec["max_speed"] * (1.0 if on_road else 0.72)
        v.speed = _clamp(v.speed, -spec["reverse_speed"], max_spd)

        # Smooth steering response scaled by speed
        if abs(v.speed) > 4.0 and steer != 0.0:
            dir_sign = 1.0 if v.speed >= 0 else -1.0
            speed_factor = _clamp(abs(v.speed) / 95.0, 0.35, 1.05)
            v.angle = (v.angle + steer * math.degrees(spec["turn_rate"]) * speed_factor * dir_sign * dt) % 360.0

        # Arcade forward + slight lateral drift blending
        fx, fy = v.forward_vec()
        target_vx = fx * v.speed
        target_vy = fy * v.speed
        grip = (spec["grip"] * (0.45 if handbrake else 1.0)) * dt
        v.vx += (target_vx - v.vx) * min(1.0, grip)
        v.vy += (target_vy - v.vy) * min(1.0, grip)

        nx = v.x + v.vx * dt
        ny = v.y + v.vy * dt
        nx, ny, hit = self.world.collide_circle_buildings(nx, ny, v.collision_radius)
        if hit:
            if abs(v.speed) > 55 and v.bump_cooldown <= 0:
                self.sound.play("bump", volume=0.7)
                v.bump_cooldown = 0.35
                self.shake_timer, self.shake_mag = 0.16, 4.5
                self._jolt_cargo(v, 0.52)
            v.speed *= -0.25 if abs(v.speed) > 40 else 0.0
            v.vx *= 0.2
            v.vy *= 0.2
        v.x, v.y = nx, ny

        # Speed bump ('bamper') jolt!
        if self.world.is_on_speed_bump(v.x, v.y) and abs(v.speed) > 105 and v.bump_cooldown <= 0:
            v.bump_cooldown = 0.45
            self.sound.play("curb_jolt", volume=0.65)
            self.shake_timer, self.shake_mag = 0.12, 3.8
            self._jolt_cargo(v, 0.40 if abs(v.speed) > 165 else 0.22)
            if v.cargo_items:
                self._add_float(v.x, v.y - 28, "Bump! Slow down!", COLORS["amber"])

        # Continuous Gemach cargo stability physics (sharp turns + braking + off-road!)
        if v.cargo_items:
            turn_stress = abs(steer) * (abs(v.speed) / max_spd) * 0.48
            brake_stress = (0.35 if (handbrake and abs(v.speed) > 85) else 0.0)
            offroad_stress = (0.28 if (not on_road and abs(v.speed) > 55) else 0.0)
            stress = (turn_stress + brake_stress + offroad_stress) * dt
            cool = 0.22 * dt if (turn_stress < 0.08 and offroad_stress == 0.0) else 0.0
            v.cargo_stability = _clamp(v.cargo_stability + stress - cool, 0.0, 1.0)
            v.cargo_shake = max(v.cargo_shake * 0.88, v.cargo_stability * 0.85)
            if v.cargo_stability >= 0.99:
                self._drop_one_cargo_item(v)
        else:
            v.cargo_shake = 0.0

        # Steam puffs when hauling hot Challah!
        if v.has_challah:
            self.steam_timer -= dt
            if self.steam_timer <= 0:
                self.steam_timer = 0.18
                self.particles.append(
                    Particle(v.x + self.rng.uniform(-6, 6), v.y + self.rng.uniform(-6, 6), self.rng.uniform(-8, 8), -22, 6, (252, 246, 234), 0.7, 0.7, 130, "steam")
                )

        # Parking zone check & Shkoyach / Shailah tracking
        cz = self.world.get_curb_zone(v.x, v.y)
        if cz is not None:
            if cz.kind == "blue_white":
                self.parking_status = "Legal P"
                if abs(v.speed) < 12:
                    v.legal_park_timer += dt
                    if v.legal_park_timer > 1.2 and not self.neat_park_rewarded:
                        self.neat_park_rewarded = True
                        self._add_score(25, v.x, v.y - 24, "Neat Parking!")
                v.illegal_park_timer = 0.0
            elif cz.kind in ("red_white", "bus_stop"):
                self.parking_status = "No Park!" if cz.kind == "red_white" else "Bus Stop!"
                if abs(v.speed) < 18:
                    v.illegal_park_timer += dt
                    if v.illegal_park_timer > ILLEGAL_PARK_GRACE:
                        v.illegal_park_timer = 0.0
                        self._raise_shailah(1.1, "Red-white curb!" if cz.kind == "red_white" else "Not by the bus stop!")
                self.neat_park_rewarded = False
        else:
            v.illegal_park_timer = max(0.0, v.illegal_park_timer - dt)
            v.legal_park_timer = 0.0
            if abs(v.speed) > 40:
                self.neat_park_rewarded = False

        # Speeding warning check
        if abs(v.speed) > SPEED_LIMIT_NEIGHBORHOOD:
            self.speeding_timer += dt
            if self.speeding_timer > 2.6:
                self.speeding_timer = 0.0
                self._raise_shailah(0.9, "Shkoyach, slow down!")
        else:
            self.speeding_timer = max(0.0, self.speeding_timer - dt * 0.6)

        # Update player coords to stay synced with vehicle
        self.player.x, self.player.y, self.player.angle = v.x, v.y, v.angle

    def _jolt_cargo(self, v: Vehicle, amount: float) -> None:
        if not v.cargo_items:
            return
        v.cargo_stability = _clamp(v.cargo_stability + amount, 0.0, 1.0)
        v.cargo_shake = 1.0
        if v.cargo_stability >= 0.96:
            self._drop_one_cargo_item(v)

    def _drop_one_cargo_item(self, v: Vehicle) -> None:
        if not v.cargo_items:
            return
        item_kind = v.cargo_items.pop()
        v.cargo_stability = 0.35
        ang = math.radians(v.angle + self.rng.choice([-110, 110, 180]))
        self.dropped_items.append(
            DroppedItem(
                x=v.x + math.cos(ang) * 18,
                y=v.y + math.sin(ang) * 18,
                vx=math.cos(ang) * self.rng.uniform(45, 78),
                vy=math.sin(ang) * self.rng.uniform(45, 78),
                z=12.0,
                vz=80.0,
                angle=self.rng.uniform(0, 360),
                kind=item_kind,
            )
        )
        self.sound.play("chair_drop", volume=0.85)
        self._add_float(v.x, v.y - 34, "CLATTER! Dropped a " + item_kind + "!", COLORS["crimson"])
        if self.missions.active and self.missions.active.id == "gemach":
            self.missions.active.cargo_lost += 1

    def _update_ai_traffic(self, dt: float) -> None:
        for v in self.vehicles:
            if not v.is_ai or v.is_inspector:
                continue
            v.horn_timer = max(0.0, v.horn_timer - dt)
            v.ai_turn_cooldown = max(0.0, v.ai_turn_cooldown - dt)

            if v.ai_stop_timer > 0:
                v.ai_stop_timer -= dt
                v.speed = max(0.0, v.speed - 240 * dt)
                v.brake_lights = True
                continue

            # Check obstacles directly ahead (player, other vehicles)
            fx, fy = v.forward_vec()
            blocked = False
            look_dist = 96.0 if v.kind == "bus" else 74.0
            for o in self.vehicles:
                if o is v:
                    continue
                dx, dy = o.x - v.x, o.y - v.y
                ahead = dx * fx + dy * fy
                side = abs(dx * (-fy) + dy * fx)
                if 8 < ahead < look_dist + o.collision_radius and side < (v.width * 0.65 + o.width * 0.5):
                    blocked = True
                    break

            target_sp = 0.0 if blocked else v.ai_target_speed
            v.brake_lights = blocked
            if v.speed < target_sp:
                v.speed = min(target_sp, v.speed + 165 * dt)
            else:
                v.speed = max(target_sp, v.speed - 290 * dt)

            # Intersection lane turning / wrapping cleanly
            if v.ai_orientation == "H":
                hy_name, hy, hw = H_ROADS[v.ai_road_idx]
                _ = hy_name
                lane_y = hy + hw * 0.25 if v.ai_dir > 0 else hy - hw * 0.25
                desired_ang = 0.0 if v.ai_dir > 0 else 180.0
                v.y += (lane_y - v.y) * min(1.0, 5.0 * dt)
                v.angle = (v.angle + _angle_diff(v.angle, desired_ang) * min(1.0, 8.0 * dt)) % 360.0
                v.x += v.ai_dir * v.speed * dt

                # Turn at random intersections!
                if v.ai_turn_cooldown <= 0:
                    for vidx, (_, vx, vw) in enumerate(V_ROADS):
                        if abs(v.x - vx) < 16 and 0 < vidx < len(V_ROADS) - 1:
                            if self.rng.random() < 0.34:
                                v.ai_orientation = "V"
                                v.ai_road_idx = vidx
                                v.ai_dir = 1 if self.rng.random() < 0.5 else -1
                                v.x = vx - vw * 0.25 if v.ai_dir > 0 else vx + vw * 0.25
                                v.angle = 90.0 if v.ai_dir > 0 else -90.0
                                v.ai_turn_cooldown = 1.6
                                break
                # Wrap seamlessly at road ends
                if v.x > self.world.width - 70 and v.ai_dir > 0:
                    v.ai_dir = -1
                    v.angle = 180.0
                    v.y = hy - hw * 0.25
                elif v.x < 70 and v.ai_dir < 0:
                    v.ai_dir = 1
                    v.angle = 0.0
                    v.y = hy + hw * 0.25
            else:
                _, vx, vw = V_ROADS[v.ai_road_idx]
                lane_x = vx - vw * 0.25 if v.ai_dir > 0 else vx + vw * 0.25
                desired_ang = 90.0 if v.ai_dir > 0 else -90.0
                v.x += (lane_x - v.x) * min(1.0, 5.0 * dt)
                v.angle = (v.angle + _angle_diff(v.angle, desired_ang) * min(1.0, 8.0 * dt)) % 360.0
                v.y += v.ai_dir * v.speed * dt

                if v.ai_turn_cooldown <= 0:
                    for hidx, (_, hy, hw) in enumerate(H_ROADS):
                        if abs(v.y - hy) < 16 and 0 < hidx < len(H_ROADS) - 1:
                            if self.rng.random() < 0.38:
                                v.ai_orientation = "H"
                                v.ai_road_idx = hidx
                                v.ai_dir = 1 if self.rng.random() < 0.5 else -1
                                v.y = hy + hw * 0.25 if v.ai_dir > 0 else hy - hw * 0.25
                                v.angle = 0.0 if v.ai_dir > 0 else 180.0
                                v.ai_turn_cooldown = 1.6
                                break
                if v.y > self.world.height - 70 and v.ai_dir > 0:
                    v.ai_dir = -1
                    v.angle = -90.0
                    v.x = vx + vw * 0.25
                elif v.y < 70 and v.ai_dir < 0:
                    v.ai_dir = 1
                    v.angle = 90.0
                    v.x = vx - vw * 0.25

            # Buses pause courteously at bus stops!
            if v.kind == "bus" and v.ai_turn_cooldown <= 0:
                for bx, by, _ in self.world.bus_stops:
                    if math.hypot(v.x - bx, v.y - by) < 34:
                        v.ai_stop_timer = 2.6
                        v.ai_turn_cooldown = 6.0
                        break

    def _update_vehicle_collisions(self, dt: float) -> None:
        _ = dt
        n = len(self.vehicles)
        for i in range(n):
            a = self.vehicles[i]
            for j in range(i + 1, n):
                b = self.vehicles[j]
                dx, dy = b.x - a.x, b.y - a.y
                dist = math.hypot(dx, dy)
                min_d = a.collision_radius + b.collision_radius
                if 0.01 < dist < min_d:
                    nx, ny = dx / dist, dy / dist
                    overlap = (min_d - dist) * 0.52
                    a.x -= nx * overlap
                    a.y -= ny * overlap
                    b.x += nx * overlap
                    b.y += ny * overlap

                    # Gentle non-violent fender-bender bounce!
                    involves_player = (a is self.player.in_vehicle) or (b is self.player.in_vehicle)
                    if involves_player:
                        pv = a if a is self.player.in_vehicle else b
                        other = b if pv is a else a
                        rel = abs(pv.speed) + abs(other.speed)
                        if rel > 48 and pv.bump_cooldown <= 0:
                            pv.bump_cooldown = 0.5
                            self.sound.play("bump", volume=0.72)
                            self.shake_timer, self.shake_mag = 0.14, 4.0
                            pv.speed *= 0.45
                            self._jolt_cargo(pv, 0.36)
                            if not other.is_inspector and rel > 95:
                                self._raise_shailah(0.75, "Oops! Excuse me!")
                            self._add_float((a.x + b.x) / 2, (a.y + b.y) / 2 - 22, "Boop!", COLORS["amber"])

    def _update_pedestrians(self, dt: float) -> None:
        pv = self.player.in_vehicle
        px, py = self._player_pos()
        for p in self.pedestrians:
            if not p.active:
                continue
            if p.hop_timer > 0:
                p.hop_timer = max(0.0, p.hop_timer - dt)
            if p.hop_cooldown > 0:
                p.hop_cooldown = max(0.0, p.hop_cooldown - dt)
            if p.speech_timer > 0:
                p.speech_timer = max(0.0, p.speech_timer - dt)

            if p.is_friend:
                # Face toward player eagerly!
                p.angle = math.degrees(math.atan2(py - p.y, px - p.x))
                continue

            # Polite comical dodge if any fast vehicle comes close (ZERO harm/violence!)
            for v in self.vehicles:
                if abs(v.speed) < 40 and v is not pv:
                    continue
                d = math.hypot(p.x - v.x, p.y - v.y)
                safe_r = v.collision_radius + 22.0
                if d < safe_r:
                    ang = math.atan2(p.y - v.y, p.x - v.x)
                    push = (safe_r - d) + 12.0 * dt
                    nx = p.x + math.cos(ang) * push
                    ny = p.y + math.sin(ang) * push
                    nx, ny, _ = self.world.collide_circle_buildings(nx, ny, 9.0)
                    p.x, p.y = nx, ny
                    if p.hop_cooldown <= 0:
                        p.hop_timer = 0.45
                        p.hop_cooldown = 2.8
                        if v is pv:
                            self.sound.play("ped_hop", volume=0.45)
                            p.say(self.rng.choice(PEDESTRIAN_LINES))

            # Patrol around assigned sidewalk block smoothly
            blk = self.world.sidewalk_blocks[p.block_idx]
            inset = 16
            corners = [
                (blk.left + inset, blk.top + inset),
                (blk.right - inset, blk.top + inset),
                (blk.right - inset, blk.bottom - inset),
                (blk.left + inset, blk.bottom - inset),
            ]
            next_idx = (p.edge + 1) % 4 if p.clockwise else (p.edge - 1) % 4
            tx, ty = corners[next_idx]
            dx, dy = tx - p.x, ty - p.y
            dist = math.hypot(dx, dy)
            if dist < 8.0:
                p.edge = next_idx
            else:
                p.angle = math.degrees(math.atan2(dy, dx))
                p.x += (dx / dist) * p.speed * dt
                p.y += (dy / dist) * p.speed * dt
                p.walk_phase += dt * (p.speed * 0.22)

    def _raise_shailah(self, amount: float, reason: str) -> None:
        if self.warden_cooldown > 0:
            return
        self.shailah = min(SHAILAH_MAX, self.shailah + amount)
        self.warden_msg = reason
        self.warden_msg_timer = 3.5
        self.sound.play("warden_alert", volume=0.65)
        self._ensure_wardens()

    def _ensure_wardens(self) -> None:
        px, py = self._player_pos()
        level = int(math.ceil(self.shailah))
        active_foot = sum(1 for w in self.wardens if w.active and w.vehicle is None)
        active_car = sum(1 for w in self.wardens if w.active and w.vehicle is not None)

        if level >= 1 and active_foot < 1:
            ang = self.rng.uniform(0, math.tau)
            wx, wy = self.world.collide_circle_buildings(px + math.cos(ang) * 280, py + math.sin(ang) * 280, 14)[:2]
            w = Warden(self._new_id(), wx, wy)
            w.say(self.rng.choice(WARDEN_LINES))
            self.wardens.append(w)
            self.sound.play("horn_megaphone", volume=0.7)

        if level >= 2 and active_car < 1:
            ang = self.rng.uniform(0, math.tau)
            cx = _clamp(px + math.cos(ang) * 380, 160, self.world.width - 160)
            cy = _clamp(py + math.sin(ang) * 380, 160, self.world.height - 160)
            cx, cy, _ = self.world.collide_circle_buildings(cx, cy, 24)
            insp_v = Vehicle(self._new_id(), "inspector", cx, cy, 0.0, (244, 245, 247), is_ai=True, is_inspector=True)
            self.vehicles.append(insp_v)
            w = Warden(self._new_id(), cx, cy, vehicle=insp_v)
            w.say("Inspector! Please pull over!")
            self.wardens.append(w)

    def _update_shailah_and_wardens(self, dt: float) -> None:
        px, py = self._player_pos()
        pv = self.player.in_vehicle
        calm = (pv is None) or (abs(pv.speed) < 165)

        if self.shailah > 0:
            # Check distance to closest warden
            min_wd = min(
                (math.hypot((w.vehicle.x if w.vehicle else w.x) - px, (w.vehicle.y if w.vehicle else w.y) - py) for w in self.wardens if w.active),
                default=9999.0,
            )
            cool = SHAILAH_EVADE_COOL_RATE if min_wd > 320 else (SHAILAH_COOL_RATE if calm else 0.04)
            self.shailah = max(0.0, self.shailah - cool * dt)

        for w in self.wardens:
            if not w.active:
                continue
            w.megaphone_timer = max(0.0, w.megaphone_timer - dt)
            if w.speech_timer > 0:
                w.speech_timer -= dt

            if self.shailah < 0.2:
                w.dismiss_timer += dt
                if w.dismiss_timer > 2.2:
                    w.active = False
                    if w.vehicle is not None and w.vehicle in self.vehicles:
                        self.vehicles.remove(w.vehicle)
                continue

            w.dismiss_timer = 0.0
            if w.vehicle is not None:
                v = w.vehicle
                dx, dy = px - v.x, py - v.y
                dist = math.hypot(dx, dy)
                desired = math.degrees(math.atan2(dy, dx))
                v.angle = (v.angle + _angle_diff(v.angle, desired) * min(1.0, 3.8 * dt)) % 360.0
                target_sp = 215.0 if dist > 110 else 95.0
                v.speed += (target_sp - v.speed) * min(1.0, 3.0 * dt)
                fx, fy = v.forward_vec()
                nx, ny, _ = self.world.collide_circle_buildings(v.x + fx * v.speed * dt, v.y + fy * v.speed * dt, v.collision_radius)
                v.x, v.y = nx, ny
                w.x, w.y, w.angle = v.x, v.y, v.angle
                if w.speech_timer <= 0 and dist < 240:
                    w.say(self.rng.choice(WARDEN_LINES))
                    self.sound.play("horn_megaphone", volume=0.45)
                # Gentle non-violent warning ticket if inspector pulls right beside slow/stopped player!
                if dist < 64 and self.warden_cooldown <= 0 and (pv is None or abs(pv.speed) < 95):
                    self._issue_friendly_ticket(w)
            else:
                dx, dy = px - w.x, py - w.y
                dist = math.hypot(dx, dy)
                if dist > 4:
                    w.angle = math.degrees(math.atan2(dy, dx))
                    sp = 96.0
                    nx, ny, _ = self.world.collide_circle_buildings(w.x + (dx / dist) * sp * dt, w.y + (dy / dist) * sp * dt, 12.0)
                    w.x, w.y = nx, ny
                    w.walk_phase += dt * 8.0
                if w.speech_timer <= 0 and dist < 200:
                    w.say(self.rng.choice(WARDEN_LINES))
                    self.sound.play("horn_megaphone", volume=0.42)
                if dist < 44 and self.warden_cooldown <= 0 and (pv is None or abs(pv.speed) < 75):
                    self._issue_friendly_ticket(w)

        self.wardens = [w for w in self.wardens if w.active]

    def _issue_friendly_ticket(self, w: Warden) -> None:
        self.warden_cooldown = WARDEN_WARNING_COOLDOWN
        self.shailah = 0.0
        self.warden_msg = "Friendly warning!"
        self.warden_msg_timer = 3.2
        px, py = self._player_pos()
        self._add_score(-40, px, py - 34, "Parking Warning!")
        w.say("Shkoyach! Please park neatly next time!")
        self.sound.play("ticket", volume=0.75)

    def _load_challah(self) -> None:
        if self.player.in_vehicle is not None:
            self.player.in_vehicle.has_challah = True
            self.player.in_vehicle.challah_crates = 3
        else:
            self.player.carrying = "challah"
        m = self.missions.active
        if m:
            m.stage = "deliver"
            m.targets = ["family_cohen", "family_levy", "family_goldstein"]
            m.objective_text = "Deliver hot Challah & kugel to Cohen, Levy & Goldstein!"
        self.sound.play("pickup")
        px, py = self._player_pos()
        self._add_float(px, py - 34, "Loaded warm Challah & Kugel!", COLORS["amber"])

    def _update_missions(self, dt: float) -> None:
        px, py = self._player_pos()
        m = self.missions.active

        # In Free Roam, driving/walking onto a glowing mission beacon launches that mission!
        if m is None:
            if self.beacon_cooldown <= 0:
                for bid, mid in [("bakery", "challah"), ("synagogue", "minyan"), ("gemach", "gemach")]:
                    lm = self.world.landmarks[bid]
                    if math.hypot(px - lm.x, py - lm.y) < lm.radius - 6:
                        self.start_mission(mid)
                        return
            return

        # Active mission countdown timer
        m.time_left -= dt
        m.hint_timer = max(0.0, m.hint_timer - dt)
        if m.id == "challah" and m.time_left < 14.0 and not m.siren_played:
            m.siren_played = True
            self.sound.play("shabbat_siren", volume=0.55)
            self._add_float(px, py - 42, "Shabbat Siren Soon! Hurry!", COLORS["gold_bright"])

        if m.time_left <= 0:
            res = self.missions.fail_timeout()
            self.clear_mission_cargo()
            self._clear_friends()
            self.sound.play("shabbat_siren" if m.id == "challah" else "ticket", volume=0.7)
            self.state = "result"
            return

        # Check objective triggers
        if m.id == "challah":
            if m.stage == "pickup":
                lm = self.world.landmarks["bakery"]
                if math.hypot(px - lm.x, py - lm.y) < lm.radius + 14:
                    self._load_challah()
            else:
                for tid in list(m.targets):
                    lm = self.world.landmarks[tid]
                    if math.hypot(px - lm.x, py - lm.y) < lm.radius + 18:
                        m.targets.remove(tid)
                        m.completed_count += 1
                        self._add_score(120, lm.x, lm.y - 24, f"Delivered! ({lm.name})")
                        self._spawn_confetti(lm.x, lm.y, 18)
                        self.sound.play("deliver")
                        if not m.targets:
                            res = self.missions.complete()
                            self._add_score(res.total_reward, px, py - 40, "SHABBAT SHALOM!")
                            self.clear_mission_cargo()
                            self.sound.play("mission_win")
                            self.state = "result"
                            return

        elif m.id == "minyan":
            if m.stage == "pickup":
                pv = self.player.in_vehicle
                for tid in list(m.targets):
                    lm = self.world.landmarks[tid]
                    d = math.hypot(px - lm.x, py - lm.y)
                    if d < lm.radius + 16:
                        if pv is None or not pv.can_minyan:
                            if m.hint_timer <= 0:
                                m.hint_timer = 2.5
                                self.player.say("Grab a Minivan, Taxi, Van or Bus for 3 friends!")
                            continue
                        m.targets.remove(tid)
                        m.completed_count += 1
                        pv.passengers.append(lm.name)
                        # Hide matching friend ped
                        for fp in self.friend_peds:
                            if fp.friend_id == tid:
                                fp.active = False
                        self._add_score(100, lm.x, lm.y - 24, "Friend aboard!")
                        self.player.say(self.missions.friend_line(m.completed_count))
                        self.sound.play("pickup")
                        if not m.targets:
                            m.stage = "return"
                            m.targets = ["synagogue"]
                            m.objective_text = "All 3 friends aboard! Hurry to Beit Midrash Or Shalom!"
            else:
                lm = self.world.landmarks["synagogue"]
                if math.hypot(px - lm.x, py - lm.y) < lm.radius + 20:
                    res = self.missions.complete()
                    self._add_score(res.total_reward, px, py - 40, "BORCHU!")
                    self._spawn_confetti(lm.x, lm.y, 28)
                    self.clear_mission_cargo()
                    self._clear_friends()
                    self.sound.play("mission_win")
                    self.state = "result"
                    return

        elif m.id == "gemach":
            pv = self.player.in_vehicle
            if m.stage == "pickup":
                lm = self.world.landmarks["gemach"]
                if math.hypot(px - lm.x, py - lm.y) < lm.radius + 22:
                    if pv is None or not pv.can_gemach:
                        if m.hint_timer <= 0:
                            m.hint_timer = 2.5
                            self.player.say("Need a Minivan, Van, or Bus to carry chairs!")
                    else:
                        pv.cargo_items = ["table", "table", "chair", "chair", "chair", "chair", "chair", "chair"]
                        pv.cargo_stability = 0.0
                        m.stage = "deliver"
                        m.targets = ["shtiebel"]
                        m.objective_text = "Drive smoothly to Shtiebel Ha'Giv'a! Watch speed bumps!"
                        self.sound.play("pickup")
                        self._add_float(px, py - 34, "Loaded 6 chairs & 2 tables!", COLORS["emerald"])
            else:
                lm = self.world.landmarks["shtiebel"]
                if math.hypot(px - lm.x, py - lm.y) < lm.radius + 26:
                    intact = max(0, m.cargo_total - m.cargo_lost)
                    extra = intact * 50
                    res = self.missions.complete(extra_bonus=extra, extra_label=f"Intact Furniture ({intact}/{m.cargo_total})")
                    self._add_score(res.total_reward, px, py - 40, "MAZAL TOV!")
                    self._spawn_confetti(lm.x, lm.y, 28)
                    self.clear_mission_cargo()
                    self.sound.play("mission_win")
                    self.state = "result"
                    return

    def _update_dropped_items(self, dt: float) -> None:
        for item in self.dropped_items:
            item.life -= dt
            item.x += item.vx * dt
            item.y += item.vy * dt
            item.vx *= 0.90
            item.vy *= 0.90
            item.vz -= 280.0 * dt
            item.z += item.vz * dt
            if item.z < 0:
                item.z = 0
                item.vz = -item.vz * 0.35 if not item.bounced else 0.0
                item.bounced = True
        self.dropped_items = [i for i in self.dropped_items if i.life > 0]

    def _update_particles(self, dt: float) -> None:
        for pt in self.particles:
            pt.life -= dt
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            if pt.kind == "steam":
                pt.radius += 7.0 * dt
        self.particles = [pt for pt in self.particles if pt.life > 0]

        for ft in self.floating_texts:
            ft.life -= dt
            ft.y += ft.vy * dt
        self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0]

    def _update_camera(self, dt: float) -> None:
        px, py = self._player_pos()
        # Subtle velocity look-ahead when driving (classic GTA feel!)
        tx, ty = px, py
        if self.player.in_vehicle is not None:
            v = self.player.in_vehicle
            tx += v.vx * 0.30
            ty += v.vy * 0.30
        self.cam_x += (tx - self.cam_x) * min(1.0, 6.2 * dt)
        self.cam_y += (ty - self.cam_y) * min(1.0, 6.2 * dt)
        # Clamp inside world boundaries cleanly
        self.cam_x = _clamp(self.cam_x, SCREEN_WIDTH / 2, self.world.width - SCREEN_WIDTH / 2)
        self.cam_y = _clamp(self.cam_y, SCREEN_HEIGHT / 2, self.world.height - SCREEN_HEIGHT / 2)

        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)

    def render(self) -> None:
        sx_off = self.rng.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0
        sy_off = self.rng.uniform(-self.shake_mag, self.shake_mag) if self.shake_timer > 0 else 0.0

        px, py = self._player_pos()
        m = self.missions.active
        mission_targets = self.missions.get_all_targets() if m else []
        nearest = self.missions.get_nearest_target(px, py) if m else None

        free_beacons: List[Tuple[str, float, float, str, Tuple[int, int, int]]] = []
        if m is None and self.state == "playing":
            for bid, label, col in [
                ("bakery", "Challah Rush [1]", COLORS["amber"]),
                ("synagogue", "Minyan Run [2]", COLORS["royal_blue"]),
                ("gemach", "Gemach Chairs [3]", COLORS["emerald"]),
            ]:
                lm = self.world.landmarks[bid]
                free_beacons.append((bid, lm.x, lm.y, label, col))

        urgent = 0.0
        if m is not None and m.time_left < 18.0:
            urgent = 1.0 - (m.time_left / 18.0)

        self.renderer.render_frame(
            self.screen,
            self.cam_x + sx_off,
            self.cam_y + sy_off,
            self.time_now,
            self.player,
            self.vehicles,
            self.pedestrians,
            self.wardens,
            self.dropped_items,
            self.particles,
            self.floating_texts,
            mission_targets,
            nearest,
            free_beacons,
            urgent_tint=urgent,
        )

        if self.state == "menu":
            self.ui.draw_main_menu(
                self.screen,
                self.sound.enabled,
                self.missions.completed_ids,
                self.best_score,
                self.show_controls,
                self.time_now,
            )
        elif self.state == "playing":
            self.ui.draw_hud(
                self.screen,
                self.score,
                self.shailah,
                self.warden_msg,
                self.player,
                m,
                self.vehicles,
                self.wardens,
                self.sound.enabled,
                self.world.get_road_name(px, py),
                self._nearest_usable_vehicle() if self.player.in_vehicle is None else None,
                self.parking_status,
                self.time_now,
            )
        elif self.state == "paused":
            self.ui.draw_hud(
                self.screen,
                self.score,
                self.shailah,
                self.warden_msg,
                self.player,
                m,
                self.vehicles,
                self.wardens,
                self.sound.enabled,
                self.world.get_road_name(px, py),
                None,
                self.parking_status,
                self.time_now,
            )
            self.ui.draw_pause_menu(self.screen, self.sound.enabled, m is not None, self.show_controls)
        elif self.state == "result" and self.missions.last_result is not None:
            self.ui.draw_mission_result(self.screen, self.missions.last_result)

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.render()
        self.sound.stop_music()
        pygame.quit()
