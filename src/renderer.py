"""Procedural top-down 2D renderer with cached Jerusalem-stone world layer."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

import pygame

from src.config import COLORS, MISSION_META, SCREEN_HEIGHT, SCREEN_WIDTH
from src.entities import (
    DroppedItem,
    FloatingText,
    Particle,
    Pedestrian,
    Player,
    Vehicle,
    Warden,
)
from src.world import H_ROADS, V_ROADS, Building, CurbZone, Prop, World


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    try:
        return pygame.font.SysFont("segoeui,dejavusans,arial,helvetica", size, bold=bold)
    except Exception:
        return pygame.font.Font(None, size)


class WorldRenderer:
    """Renders the Geula/Bnei Brak neighborhood, characters, vehicles, laundry, and FX."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.font_tiny = get_font(11, bold=True)
        self.font_small = get_font(13, bold=True)
        self.font_sign = get_font(12, bold=True)
        self.font_sub = get_font(10, bold=False)
        self.font_bubble = get_font(12, bold=True)
        self.font_float = get_font(16, bold=True)
        self.font_taxi = get_font(9, bold=True)

        # Pre-render static ground + buildings to an offscreen surface for silky 60 FPS
        self.static_surface = pygame.Surface((world.width, world.height))
        self._prerender_static_world()

        # Subtle warm afternoon vignette overlay
        self.vignette = self._build_vignette()

    def _build_vignette(self) -> pygame.Surface:
        gw, gh = 160, 90
        small = pygame.Surface((gw, gh), pygame.SRCALPHA)
        cx, cy = gw / 2.0, gh / 2.0
        for y in range(gh):
            for x in range(gw):
                nx = (x - cx) / cx
                ny = (y - cy) / cy
                d = math.sqrt(nx * nx * 0.85 + ny * ny * 0.95)
                if d > 0.62:
                    t = min(1.0, (d - 0.62) / 0.68)
                    alpha = int((t * t) * 76)
                    small.set_at((x, y), (30, 22, 12, alpha))
        return pygame.transform.smoothscale(small, (SCREEN_WIDTH, SCREEN_HEIGHT))

    def _prerender_static_world(self) -> None:
        surf = self.static_surface
        surf.fill(COLORS["bg_ground"])
        rng = random.Random(101)

        # 1. Sidewalk blocks with subtle stone paving grid
        for blk in self.world.sidewalk_blocks:
            pygame.draw.rect(surf, COLORS["sidewalk"], blk, border_radius=8)
            for gx in range(blk.left + 20, blk.right, 24):
                pygame.draw.line(surf, COLORS["sidewalk_line"], (gx, blk.top + 4), (gx, blk.bottom - 4), 1)
            for gy in range(blk.top + 20, blk.bottom, 24):
                pygame.draw.line(surf, COLORS["sidewalk_line"], (blk.left + 4, gy), (blk.right - 4, gy), 1)
            pygame.draw.rect(surf, COLORS["curb_neutral"], blk, width=3, border_radius=8)

        # 2. Park / plaza tiles
        for pr in self.world.park_rects:
            pygame.draw.rect(surf, COLORS["park_grass"], pr, border_radius=12)
            inner = pr.inflate(-28, -28)
            if inner.width > 60 and inner.height > 60:
                tile = 26
                for ty in range(inner.top, inner.bottom, tile):
                    for tx in range(inner.left, inner.right, tile):
                        alt = ((tx // tile) + (ty // tile)) % 2 == 0
                        c = COLORS["park_tile"] if alt else COLORS["park_tile_alt"]
                        r = pygame.Rect(tx, ty, min(tile, inner.right - tx), min(tile, inner.bottom - ty))
                        pygame.draw.rect(surf, c, r)
                pygame.draw.rect(surf, (192, 178, 152), inner, width=3, border_radius=6)

        # 3. Asphalt roads
        for seg in self.world.roads:
            pygame.draw.rect(surf, COLORS["asphalt"], seg.rect)
            # Subtle curb edge wear strips
            if seg.orientation == "H":
                pygame.draw.line(surf, COLORS["asphalt_edge"], (seg.rect.left, seg.rect.top + 3), (seg.rect.right, seg.rect.top + 3), 4)
                pygame.draw.line(surf, COLORS["asphalt_edge"], (seg.rect.left, seg.rect.bottom - 4), (seg.rect.right, seg.rect.bottom - 4), 4)
                # Subtle darker tire-track bands
                pygame.draw.rect(surf, COLORS["asphalt_dark"], (0, seg.center - seg.width // 4 - 8, self.world.width, 16))
                pygame.draw.rect(surf, COLORS["asphalt_dark"], (0, seg.center + seg.width // 4 - 8, self.world.width, 16))
            else:
                pygame.draw.line(surf, COLORS["asphalt_edge"], (seg.rect.left + 3, seg.rect.top), (seg.rect.left + 3, seg.rect.bottom), 4)
                pygame.draw.line(surf, COLORS["asphalt_edge"], (seg.rect.right - 4, seg.rect.top), (seg.rect.right - 4, seg.rect.bottom), 4)
                pygame.draw.rect(surf, COLORS["asphalt_dark"], (seg.center - seg.width // 4 - 8, 0, 16, self.world.height))
                pygame.draw.rect(surf, COLORS["asphalt_dark"], (seg.center + seg.width // 4 - 8, 0, 16, self.world.height))

        # 4. Lane dashes (skip inside intersections for clean authentic look)
        for seg in self.world.roads:
            if seg.orientation == "H":
                for x in range(18, self.world.width - 18, 46):
                    if any(abs(x + 12 - vx) < vw // 2 + 6 for _, vx, vw in V_ROADS):
                        continue
                    pygame.draw.rect(surf, COLORS["lane_yellow"], (x, seg.center - 2, 24, 4), border_radius=1)
            else:
                for y in range(18, self.world.height - 18, 46):
                    if any(abs(y + 12 - hy) < hw // 2 + 6 for _, hy, hw in H_ROADS):
                        continue
                    pygame.draw.rect(surf, COLORS["lane_yellow"], (seg.center - 2, y, 4, 24), border_radius=1)

        # Subtle asphalt pebble speckles
        for _ in range(950):
            px = rng.randrange(self.world.width)
            py = rng.randrange(self.world.height)
            if self.world.is_on_road(px, py):
                v = rng.randint(68, 96)
                surf.set_at((px, py), (v, v + 2, v + 6))

        # 5. Crosswalks (zebra stripes)
        for rect, orient in self.world.crosswalks:
            if orient == "H":
                for x in range(rect.left + 4, rect.right - 6, 16):
                    pygame.draw.rect(surf, COLORS["lane_white"], (x, rect.top, 9, rect.height), border_radius=1)
            else:
                for y in range(rect.top + 4, rect.bottom - 6, 16):
                    pygame.draw.rect(surf, COLORS["lane_white"], (rect.left, y, rect.width, 9), border_radius=1)

        # 6. Painted Curb Zones (blue-white legal parking, red-white no parking, yellow-red bus stops!)
        for cz in self.world.curb_zones:
            self._draw_curb_zone(surf, cz)

        # 7. Speed bumps ('bamperim' black-yellow chevrons)
        for sb in self.world.speed_bumps:
            r = sb.rect
            pygame.draw.rect(surf, (46, 48, 52), r, border_radius=3)
            if sb.orientation == "H":
                for y in range(r.top + 4, r.bottom - 8, 22):
                    pygame.draw.rect(surf, (238, 198, 62), (r.left + 3, y, r.width - 6, 11), border_radius=1)
            else:
                for x in range(r.left + 4, r.right - 8, 22):
                    pygame.draw.rect(surf, (238, 198, 62), (x, r.top + 3, 11, r.height - 6), border_radius=1)

        # 8. Static ground props (benches, challah crates, rugs, chair stacks, bus shelters)
        for prop in self.world.props:
            if prop.kind not in ("fountain", "lamp"):
                self._draw_prop(surf, prop)

        # 9. Building drop shadows + Jerusalem stone buildings + roofs + awnings + signs!
        for b in self.world.buildings:
            self._draw_building(surf, b)

    def _draw_curb_zone(self, surf: pygame.Surface, cz: CurbZone) -> None:
        r = cz.rect
        if cz.kind == "blue_white":
            c1, c2 = COLORS["curb_blue"], COLORS["curb_white"]
            tint = (56, 120, 196, 45)
        elif cz.kind == "red_white":
            c1, c2 = COLORS["curb_red"], COLORS["curb_white"]
            tint = (206, 68, 62, 42)
        else:
            c1, c2 = COLORS["curb_yellow"], COLORS["curb_red"]
            tint = (232, 186, 52, 55)

        ov = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
        ov.fill(tint)
        surf.blit(ov, r.topleft)

        # Curb stripe pattern along outer border
        horiz = r.width >= r.height
        stripe = 14
        if horiz:
            for i, x in enumerate(range(r.left, r.right, stripe)):
                w = min(stripe, r.right - x)
                pygame.draw.rect(surf, c1 if i % 2 == 0 else c2, (x, r.top, w, 5))
                pygame.draw.rect(surf, c1 if i % 2 == 0 else c2, (x, r.bottom - 5, w, 5))
            if cz.kind == "blue_white":
                txt = self.font_tiny.render("P", True, (226, 240, 255))
                surf.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))
            elif cz.kind == "bus_stop":
                txt = self.font_tiny.render("BUS STOP", True, (255, 240, 178))
                surf.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))
            else:
                txt = self.font_tiny.render("NO PARK", True, (255, 214, 210))
                if r.width >= 60:
                    surf.blit(txt, (r.centerx - txt.get_width() // 2, r.centery - txt.get_height() // 2))
        else:
            for i, y in enumerate(range(r.top, r.bottom, stripe)):
                h = min(stripe, r.bottom - y)
                pygame.draw.rect(surf, c1 if i % 2 == 0 else c2, (r.left, y, 5, h))
                pygame.draw.rect(surf, c1 if i % 2 == 0 else c2, (r.right - 5, y, 5, h))

    def _draw_building(self, surf: pygame.Surface, b: Building) -> None:
        r = b.rect
        # Ground drop shadow (bottom-right golden afternoon sun from NW!)
        sh = pygame.Surface((r.width + 14, r.height + 14), pygame.SRCALPHA)
        pygame.draw.rect(sh, (32, 24, 16, 82), (10, 10, r.width, r.height), border_radius=5)
        surf.blit(sh, (r.left, r.top))

        # Outer stone parapet wall
        pygame.draw.rect(surf, b.color, r, border_radius=4)
        # Subtle ashlar stone seams
        seam_col = (max(0, b.color[0] - 20), max(0, b.color[1] - 20), max(0, b.color[2] - 18))
        for sy in range(r.top + 16, r.bottom - 10, 22):
            pygame.draw.line(surf, seam_col, (r.left + 4, sy), (r.right - 4, sy), 1)
        pygame.draw.rect(surf, COLORS["stone_trim"], r, width=4, border_radius=4)

        # Recessed flat roof
        inner = r.inflate(-14, -14)
        if inner.width > 12 and inner.height > 12:
            roof_col = (max(0, b.color[0] - 11), max(0, b.color[1] - 11), max(0, b.color[2] - 10))
            pygame.draw.rect(surf, roof_col, inner, border_radius=3)
            pygame.draw.rect(surf, COLORS["stone_parapet"], inner, width=2, border_radius=3)

        # Special roof artwork for Synagogue & Shtiebel
        if b.kind in ("synagogue", "shtiebel"):
            cx, cy = r.centerx, r.centery - 6
            rad = min(r.width, r.height) * 0.28
            # Stepped dome ring
            pygame.draw.circle(surf, (226, 214, 188), (cx, cy), int(rad + 10))
            pygame.draw.circle(surf, COLORS["royal_blue"] if b.kind == "synagogue" else (48, 128, 138), (cx, cy), int(rad + 4), 4)
            pygame.draw.circle(surf, (250, 246, 236), (cx, cy), int(rad))
            # Subtle golden Star-of-David ornament on dome center
            self._draw_star_of_david(surf, cx, cy, rad * 0.50, COLORS["gold"])
            # Skylight arcs
            pygame.draw.circle(surf, (206, 184, 122), (cx, cy), int(rad), 2)
        else:
            # Rooftop solar water heaters (dudei shemesh) & AC units
            for kind, dx, dy, w, h in b.roof_details:
                px, py = r.left + int(dx), r.top + int(dy)
                if kind == "solar":
                    # Dark tilted collector panel
                    pygame.draw.rect(surf, (38, 48, 66), (px, py + 7, int(w), int(h - 4)), border_radius=2)
                    pygame.draw.line(surf, (104, 132, 168), (px + 3, py + 11), (px + int(w) - 3, py + 11), 1)
                    pygame.draw.line(surf, (104, 132, 168), (px + 3, py + 16), (px + int(w) - 3, py + 16), 1)
                    # White cylindrical boiler tank
                    pygame.draw.rect(surf, (246, 246, 244), (px + 3, py, int(w - 6), 8), border_radius=3)
                    pygame.draw.rect(surf, (186, 188, 192), (px + 3, py, int(w - 6), 8), 1, border_radius=3)
                elif kind == "ac":
                    pygame.draw.rect(surf, (226, 228, 228), (px, py, int(w), int(h)), border_radius=2)
                    pygame.draw.circle(surf, (124, 130, 136), (px + int(w) // 2, py + int(h) // 2), 5)

        # Striped awning along storefront edge
        if b.awning_color:
            awn_col = b.awning_color
            awn_depth = 14
            if b.awning_side == "S":
                ar = pygame.Rect(r.left + 12, r.bottom - 2, r.width - 24, awn_depth)
                horiz = True
            elif b.awning_side == "N":
                ar = pygame.Rect(r.left + 12, r.top - awn_depth + 2, r.width - 24, awn_depth)
                horiz = True
            elif b.awning_side == "E":
                ar = pygame.Rect(r.right - 2, r.top + 12, awn_depth, r.height - 24)
                horiz = False
            else:
                ar = pygame.Rect(r.left - awn_depth + 2, r.top + 12, awn_depth, r.height - 24)
                horiz = False
            pygame.draw.rect(surf, awn_col, ar, border_radius=2)
            stripe_w = 12
            if horiz:
                for i, sx in enumerate(range(ar.left, ar.right, stripe_w)):
                    if i % 2 == 0:
                        pygame.draw.rect(surf, COLORS["cream"], (sx, ar.top, min(stripe_w, ar.right - sx), ar.height))
            else:
                for i, sy in enumerate(range(ar.top, ar.bottom, stripe_w)):
                    if i % 2 == 0:
                        pygame.draw.rect(surf, COLORS["cream"], (ar.left, sy, ar.width, min(stripe_w, ar.bottom - sy)))
            pygame.draw.rect(surf, (46, 38, 32), ar, 1, border_radius=2)

        # Crisp rooftop signage plaque
        if b.label:
            title_surf = self.font_sign.render(b.label, True, COLORS["text_dark"])
            sub_surf = self.font_sub.render(b.sublabel, True, (76, 62, 46)) if b.sublabel else None
            pw = max(title_surf.get_width(), sub_surf.get_width() if sub_surf else 0) + 14
            ph = title_surf.get_height() + (sub_surf.get_height() + 1 if sub_surf else 0) + 8
            # Position neatly near bottom/center so synagogue dome stays clear
            py = r.bottom - ph - 10 if b.kind in ("synagogue", "shtiebel") else r.centery - ph // 2
            px = r.centerx - pw // 2
            plaque = pygame.Rect(px, py, pw, ph)
            pygame.draw.rect(surf, (252, 247, 234), plaque, border_radius=4)
            pygame.draw.rect(surf, b.awning_color or COLORS["stone_trim"], plaque, 2, border_radius=4)
            surf.blit(title_surf, (plaque.centerx - title_surf.get_width() // 2, plaque.top + 3))
            if sub_surf:
                surf.blit(sub_surf, (plaque.centerx - sub_surf.get_width() // 2, plaque.top + 3 + title_surf.get_height()))

    def _draw_star_of_david(self, surf: pygame.Surface, cx: float, cy: float, r: float, color: Tuple[int, int, int]) -> None:
        p1 = [(cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r) for a in (-90, 30, 150)]
        p2 = [(cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r) for a in (90, 210, 330)]
        pygame.draw.polygon(surf, color, p1, 3)
        pygame.draw.polygon(surf, color, p2, 3)

    def _draw_prop(self, surf: pygame.Surface, p: Prop) -> None:
        x, y = int(p.x), int(p.y)
        if p.kind == "bench":
            w, h = (32, 10) if abs(p.angle) < 45 else (10, 32)
            pygame.draw.rect(surf, (108, 74, 44), (x - w // 2, y - h // 2, w, h), border_radius=2)
            pygame.draw.rect(surf, (66, 46, 28), (x - w // 2, y - h // 2, w, h), 1, border_radius=2)
        elif p.kind == "umbrella":
            pygame.draw.circle(surf, (40, 34, 28, 70), (x + 3, y + 3), 18)
            pygame.draw.circle(surf, p.color, (x, y), 17)
            for a in range(0, 360, 60):
                rx = x + math.cos(math.radians(a)) * 16
                ry = y + math.sin(math.radians(a)) * 16
                pygame.draw.line(surf, COLORS["cream"], (x, y), (rx, ry), 2)
            pygame.draw.circle(surf, COLORS["gold"], (x, y), 3)
        elif p.kind == "challah_crate":
            pygame.draw.rect(surf, (164, 118, 66), (x - 11, y - 8, 22, 16), border_radius=2)
            # Braided golden challah loaves inside crate!
            for lx in (-5, 5):
                pygame.draw.ellipse(surf, (218, 158, 62), (x + lx - 4, y - 5, 8, 10))
                pygame.draw.ellipse(surf, (242, 198, 102), (x + lx - 2, y - 3, 4, 6))
        elif p.kind == "rug_display":
            # Playful rolled woven rug standing outside the bakery/rug shop!
            pygame.draw.rect(surf, p.color, (x - 12, y - 5, 24, 10), border_radius=4)
            pygame.draw.line(surf, COLORS["gold"], (x - 8, y), (x + 8, y), 2)
            pygame.draw.circle(surf, (238, 226, 198), (x - 10, y), 4)
            pygame.draw.circle(surf, (238, 226, 198), (x + 10, y), 4)
        elif p.kind == "chairs_stack":
            for off in (0, 3, 6):
                pygame.draw.rect(surf, (238, 240, 242), (x - 10 + off // 2, y - 10 - off, 20, 18), border_radius=2)
                pygame.draw.rect(surf, (166, 174, 182), (x - 10 + off // 2, y - 10 - off, 20, 18), 1, border_radius=2)
        elif p.kind == "bus_shelter":
            pygame.draw.rect(surf, (58, 118, 182), (x - 34, y - 9, 68, 18), border_radius=3)
            pygame.draw.rect(surf, (194, 222, 248), (x - 29, y - 6, 58, 12), border_radius=2)
            pygame.draw.rect(surf, (38, 72, 114), (x - 34, y - 9, 68, 18), 2, border_radius=3)

    def render_frame(
        self,
        screen: pygame.Surface,
        cam_x: float,
        cam_y: float,
        time_now: float,
        player: Player,
        vehicles: List[Vehicle],
        pedestrians: List[Pedestrian],
        wardens: List[Warden],
        dropped_items: List[DroppedItem],
        particles: List[Particle],
        floating_texts: List[FloatingText],
        mission_targets: List[Tuple[str, float, float, str, Tuple[int, int, int]]],
        nearest_target: Optional[Tuple[str, float, float, str, Tuple[int, int, int]]],
        free_roam_beacons: List[Tuple[str, float, float, str, Tuple[int, int, int]]],
        urgent_tint: float = 0.0,
    ) -> None:
        ox = int(cam_x - SCREEN_WIDTH / 2)
        oy = int(cam_y - SCREEN_HEIGHT / 2)

        # Clamp view rect inside static world surface
        src_rect = pygame.Rect(ox, oy, SCREEN_WIDTH, SCREEN_HEIGHT)
        screen.fill(COLORS["bg_ground"])
        screen.blit(self.static_surface, (0, 0), area=src_rect)

        # Animated Kikar Shabbat fountain & lamp halos
        self._draw_animated_ground_props(screen, ox, oy, time_now)

        # Free roam mission start beacons on the ground
        for bid, bx, by, lbl, col in free_roam_beacons:
            self._draw_beacon(screen, bx - ox, by - oy, 46, col, time_now, lbl)

        # Active mission pulsing target beacons
        for tid, tx, ty, lbl, col in mission_targets:
            self._draw_beacon(screen, tx - ox, ty - oy, 54, col, time_now, lbl, strong=True)

        # Dropped Gemach chairs & tables
        for item in dropped_items:
            self._draw_dropped_item(screen, item, ox, oy)

        # Pedestrians (sort slightly by Y for gentle overlap)
        view_rect = pygame.Rect(ox - 80, oy - 80, SCREEN_WIDTH + 160, SCREEN_HEIGHT + 160)
        visible_peds = [p for p in pedestrians if p.active and view_rect.collidepoint(p.x, p.y)]
        visible_peds.sort(key=lambda p: p.y)
        for p in visible_peds:
            self._draw_pedestrian(screen, p, ox, oy, time_now)

        # Player on foot
        if player.in_vehicle is None:
            self._draw_player_on_foot(screen, player, ox, oy, time_now)

        # Vehicles
        for v in vehicles:
            if view_rect.collidepoint(v.x, v.y):
                self._draw_vehicle(screen, v, ox, oy, time_now, is_player=(v is player.in_vehicle))

        # On-foot Wardens (always clearly visible with megaphone sound waves!)
        for w in wardens:
            if w.active and w.vehicle is None and view_rect.collidepoint(w.x, w.y):
                self._draw_warden(screen, w, ox, oy, time_now)

        # Swaying colorful hanging laundry lines crossing OVER narrow streets!
        self._draw_laundry_lines(screen, ox, oy, time_now)

        # Trees (drawn above streets/cars slightly for cozy canopy feel)
        self._draw_trees(screen, ox, oy, time_now)

        # Particles
        for pt in particles:
            sx, sy = pt.x - ox, pt.y - oy
            if -20 <= sx <= SCREEN_WIDTH + 20 and -20 <= sy <= SCREEN_HEIGHT + 20:
                alpha = int(pt.alpha * max(0.0, pt.life / pt.max_life))
                rad = max(1, int(pt.radius))
                ps = pygame.Surface((rad * 2 + 2, rad * 2 + 2), pygame.SRCALPHA)
                if pt.kind == "ring":
                    pygame.draw.circle(ps, (*pt.color, alpha), (rad + 1, rad + 1), rad, 2)
                else:
                    pygame.draw.circle(ps, (*pt.color, alpha), (rad + 1, rad + 1), rad)
                screen.blit(ps, (sx - rad - 1, sy - rad - 1))

        # Directional orbiting mission chevron arrow around player
        if nearest_target is not None:
            _, tx, ty, tname, tcol = nearest_target
            px = player.in_vehicle.x if player.in_vehicle else player.x
            py = player.in_vehicle.y if player.in_vehicle else player.y
            dx, dy = tx - px, ty - py
            dist = math.hypot(dx, dy)
            if dist > 95:
                ang = math.atan2(dy, dx)
                ax = (px - ox) + math.cos(ang) * 74
                ay = (py - oy) + math.sin(ang) * 74
                self._draw_dir_arrow(screen, ax, ay, ang, tcol, dist / 6.0)

        # Subtle speech bubbles (player, nearby peds, friends, wardens)
        for p in visible_peds:
            if p.is_friend and p.active:
                self._draw_friend_tag(screen, p.x - ox, p.y - oy - 24, p.friend_name, time_now)
            if p.speech_timer > 0 and p.speech_text:
                self._draw_bubble(screen, p.x - ox, p.y - oy - 28, p.speech_text)
        for w in wardens:
            if w.active:
                wx = w.vehicle.x if w.vehicle else w.x
                wy = w.vehicle.y if w.vehicle else w.y
                if view_rect.collidepoint(wx, wy):
                    if w.megaphone_timer > 0:
                        self._draw_megaphone_waves(screen, wx - ox, wy - oy, w.angle, time_now)
                    if w.speech_timer > 0 and w.speech_text:
                        self._draw_bubble(screen, wx - ox, wy - oy - 36, w.speech_text, bg=(255, 248, 210), border=COLORS["amber"])
        if player.speech_timer > 0 and player.speech_text:
            px = player.in_vehicle.x if player.in_vehicle else player.x
            py = player.in_vehicle.y if player.in_vehicle else player.y
            self._draw_bubble(screen, px - ox, py - oy - 36, player.speech_text, bg=(236, 246, 255), border=COLORS["royal_blue"])

        # Floating score/feedback popups
        for ft in floating_texts:
            sx, sy = ft.x - ox, ft.y - oy
            alpha = min(255, int(255 * (ft.life / ft.max_life) * 1.4))
            txt = self.font_float.render(ft.text, True, ft.color)
            sh = self.font_float.render(ft.text, True, (24, 20, 18))
            txt.set_alpha(alpha)
            sh.set_alpha(alpha)
            screen.blit(sh, (sx - txt.get_width() // 2 + 1, sy - txt.get_height() // 2 + 1))
            screen.blit(txt, (sx - txt.get_width() // 2, sy - txt.get_height() // 2))

        # Warm vignette (+ subtle golden Shabbat siren edge pulse when time runs low)
        screen.blit(self.vignette, (0, 0))
        if urgent_tint > 0.01:
            pulse = (math.sin(time_now * 7.0) * 0.5 + 0.5) * urgent_tint
            ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(ov, (238, 168, 48, int(pulse * 52)), (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT), width=18)
            screen.blit(ov, (0, 0))

    def _draw_animated_ground_props(self, screen: pygame.Surface, ox: int, oy: int, t: float) -> None:
        for p in self.world.props:
            sx, sy = p.x - ox, p.y - oy
            if sx < -60 or sx > SCREEN_WIDTH + 60 or sy < -60 or sy > SCREEN_HEIGHT + 60:
                continue
            if p.kind == "fountain":
                pygame.draw.circle(screen, (206, 194, 170), (int(sx), int(sy)), 36)
                pygame.draw.circle(screen, (94, 164, 198), (int(sx), int(sy)), 29)
                r1 = 10 + ((t * 16) % 17)
                r2 = 10 + (((t * 16) + 8.5) % 17)
                pygame.draw.circle(screen, (194, 232, 248), (int(sx), int(sy)), int(r1), 2)
                pygame.draw.circle(screen, (194, 232, 248), (int(sx), int(sy)), int(r2), 1)
                pygame.draw.circle(screen, (238, 226, 200), (int(sx), int(sy)), 8)
                pygame.draw.circle(screen, (234, 248, 255), (int(sx), int(sy)), 4)
            elif p.kind == "lamp":
                pygame.draw.circle(screen, (62, 66, 70), (int(sx), int(sy)), 5)
                pygame.draw.circle(screen, (252, 232, 164), (int(sx), int(sy)), 3)

    def _draw_beacon(
        self,
        screen: pygame.Surface,
        sx: float,
        sy: float,
        radius: float,
        color: Tuple[int, int, int],
        t: float,
        label: str,
        strong: bool = False,
    ) -> None:
        if sx < -120 or sx > SCREEN_WIDTH + 120 or sy < -120 or sy > SCREEN_HEIGHT + 120:
            return
        pulse = math.sin(t * (4.8 if strong else 2.6)) * 0.5 + 0.5
        r_cur = radius + pulse * (11 if strong else 6)
        size = int(r_cur * 2 + 10)
        bs = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        pygame.draw.circle(bs, (*color, int(52 if strong else 30)), (c, c), int(radius))
        pygame.draw.circle(bs, (*color, int(205 if strong else 140)), (c, c), int(r_cur), 4 if strong else 2)
        if strong:
            inner_r = (radius * 0.35) + ((t * 45) % (radius * 0.65))
            pygame.draw.circle(bs, (*color, int(190 * (1 - inner_r / radius))), (c, c), int(inner_r), 3)
        screen.blit(bs, (sx - c, sy - c))

        if label:
            txt = self.font_tiny.render(label, True, COLORS["text_light"])
            pill = pygame.Rect(sx - txt.get_width() // 2 - 6, sy - radius - 22, txt.get_width() + 12, txt.get_height() + 4)
            ps = pygame.Surface((pill.width, pill.height), pygame.SRCALPHA)
            pygame.draw.rect(ps, (*COLORS["navy"], 215), (0, 0, pill.width, pill.height), border_radius=6)
            pygame.draw.rect(ps, color, (0, 0, pill.width, pill.height), 2, border_radius=6)
            screen.blit(ps, pill.topleft)
            screen.blit(txt, (pill.left + 6, pill.top + 2))

    def _draw_laundry_lines(self, screen: pygame.Surface, ox: int, oy: int, t: float) -> None:
        for line in self.world.laundry_lines:
            x1, y1 = line.start[0] - ox, line.start[1] - oy
            x2, y2 = line.end[0] - ox, line.end[1] - oy
            if max(x1, x2) < -40 or min(x1, x2) > SCREEN_WIDTH + 40 or max(y1, y2) < -40 or min(y1, y2) > SCREEN_HEIGHT + 40:
                continue
            pygame.draw.line(screen, (96, 86, 74), (x1, y1), (x2, y2), 2)
            dx, dy = x2 - x1, y2 - y1
            n = len(line.colors)
            for i, col in enumerate(line.colors):
                f = (i + 1) / (n + 1)
                sway = math.sin(t * 2.2 + line.seed + i * 0.9) * 3.0
                px = x1 + dx * f + sway * 0.5
                py = y1 + dy * f + sway * 0.4
                # Garment silhouette (shirts, skirts, towels fluttering overhead)
                gw = 10 + (i % 3) * 2
                gh = 8 + ((i + 1) % 2) * 3
                rect = pygame.Rect(int(px - gw // 2), int(py - gh // 2), gw, gh)
                pygame.draw.rect(screen, col, rect, border_radius=2)
                pygame.draw.rect(screen, (50, 44, 38), rect, 1, border_radius=2)

    def _draw_trees(self, screen: pygame.Surface, ox: int, oy: int, t: float) -> None:
        for tree in self.world.trees:
            sx, sy = tree.x - ox, tree.y - oy
            if sx < -50 or sx > SCREEN_WIDTH + 50 or sy < -50 or sy > SCREEN_HEIGHT + 50:
                continue
            sway = math.sin(t * 1.4 + tree.seed) * 1.5
            # Soft shadow
            sh = pygame.Surface((int(tree.radius * 3), int(tree.radius * 3)), pygame.SRCALPHA)
            c = int(tree.radius * 1.5)
            pygame.draw.circle(sh, (30, 26, 20, 62), (c + 6, c + 6), int(tree.radius))
            screen.blit(sh, (sx - c, sy - c))

            if tree.kind == "palm":
                for a in range(0, 360, 51):
                    rad = math.radians(a + sway * 2.2)
                    fx = sx + math.cos(rad) * tree.radius
                    fy = sy + math.sin(rad) * tree.radius
                    mx = sx + math.cos(rad + 0.18) * (tree.radius * 0.55)
                    my = sy + math.sin(rad + 0.18) * (tree.radius * 0.55)
                    nx = sx + math.cos(rad - 0.18) * (tree.radius * 0.55)
                    ny = sy + math.sin(rad - 0.18) * (tree.radius * 0.55)
                    pygame.draw.polygon(screen, (76, 128, 66), [(sx, sy), (mx, my), (fx, fy), (nx, ny)])
                pygame.draw.circle(screen, (112, 86, 56), (int(sx), int(sy)), 5)
            elif tree.kind == "olive":
                pygame.draw.circle(screen, (104, 132, 88), (int(sx + sway), int(sy)), int(tree.radius))
                pygame.draw.circle(screen, (132, 158, 114), (int(sx - 5 + sway), int(sy - 5)), int(tree.radius * 0.65))
                pygame.draw.circle(screen, (82, 108, 68), (int(sx + 6 + sway), int(sy + 4)), int(tree.radius * 0.45))
            else:  # cypress
                pygame.draw.circle(screen, (52, 92, 62), (int(sx + sway * 0.6), int(sy)), int(tree.radius))
                pygame.draw.circle(screen, (74, 118, 82), (int(sx - 3 + sway * 0.6), int(sy - 4)), int(tree.radius * 0.6))

    def _draw_dropped_item(self, screen: pygame.Surface, item: DroppedItem, ox: int, oy: int) -> None:
        sx, sy = item.x - ox, item.y - oy - item.z
        # Shadow
        pygame.draw.ellipse(screen, (40, 32, 24), (int(item.x - ox - 9), int(item.y - oy - 4), 18, 9))
        if item.kind == "table":
            s = pygame.Surface((30, 18), pygame.SRCALPHA)
            pygame.draw.rect(s, (240, 236, 224), (1, 1, 28, 16), border_radius=3)
            pygame.draw.rect(s, (150, 146, 138), (1, 1, 28, 16), 2, border_radius=3)
        else:
            s = pygame.Surface((18, 18), pygame.SRCALPHA)
            pygame.draw.rect(s, (242, 244, 246), (2, 2, 14, 14), border_radius=2)
            pygame.draw.rect(s, (132, 142, 152), (2, 2, 14, 14), 2, border_radius=2)
            pygame.draw.line(s, (112, 120, 132), (3, 5), (15, 5), 3)
        rot = pygame.transform.rotate(s, -item.angle)
        screen.blit(rot, (sx - rot.get_width() // 2, sy - rot.get_height() // 2))

    def _draw_vehicle(self, screen: pygame.Surface, v: Vehicle, ox: int, oy: int, t: float, is_player: bool) -> None:
        L = int(v.length)
        W = int(v.width)
        pad = 22
        surf = pygame.Surface((L + pad * 2, W + pad * 2), pygame.SRCALPHA)
        cx, cy = (L + pad * 2) // 2, (W + pad * 2) // 2

        if v.kind == "ebike":
            # Slim agile E-Bike with seated Haredi rider!
            # Wheels
            pygame.draw.rect(surf, (24, 26, 30), (cx - 15, cy - 3, 10, 6), border_radius=3)
            pygame.draw.rect(surf, (24, 26, 30), (cx + 5, cy - 3, 10, 6), border_radius=3)
            # Frame
            pygame.draw.rect(surf, v.color, (cx - 11, cy - 4, 22, 8), border_radius=3)
            # Handlebars
            pygame.draw.line(surf, (42, 46, 52), (cx + 6, cy - 9), (cx + 6, cy + 9), 3)
            # Headlight glow
            pygame.draw.circle(surf, (255, 248, 198), (cx + 13, cy), 3)
            # Seated rider (black suit + white collar + black fedora hat)
            pygame.draw.ellipse(surf, COLORS["suit_black"], (cx - 9, cy - 7, 15, 14))
            pygame.draw.circle(surf, COLORS["shirt_white"], (cx + 2, cy), 3)
            pygame.draw.circle(surf, COLORS["hat_black"], (cx - 1, cy), 6)
            pygame.draw.circle(surf, (48, 50, 58), (cx - 1, cy), 3)
        else:
            body_rect = pygame.Rect(cx - L // 2, cy - W // 2, L, W)
            # Shadow offset in local space is applied after rotation
            # Main body
            rad = 9 if v.kind in ("minivan", "taxi", "inspector") else 6
            pygame.draw.rect(surf, v.color, body_rect, border_radius=rad)
            dark_edge = (max(0, v.color[0] - 46), max(0, v.color[1] - 46), max(0, v.color[2] - 46))
            pygame.draw.rect(surf, dark_edge, body_rect, 2, border_radius=rad)

            if v.kind == "bus":
                # Egged/Dan inspired Line 402 City Bus!
                stripe_col = (242, 238, 222)
                pygame.draw.rect(surf, stripe_col, (cx - L // 2 + 4, cy - W // 2 + 4, L - 8, W - 8), border_radius=4)
                # Large front windshield & rear glass
                pygame.draw.rect(surf, (46, 74, 96), (cx + L // 2 - 14, cy - W // 2 + 4, 10, W - 8), border_radius=2)
                pygame.draw.rect(surf, (46, 74, 96), (cx - L // 2 + 4, cy - W // 2 + 6, 8, W - 12), border_radius=2)
                # AC roof pods
                for ax in (-32, 0, 32):
                    pygame.draw.rect(surf, (218, 224, 226), (cx + ax - 10, cy - 10, 20, 20), border_radius=3)
                    pygame.draw.rect(surf, (138, 148, 152), (cx + ax - 10, cy - 10, 20, 20), 1, border_radius=3)
                # Green/blue stripe along top
                pygame.draw.rect(surf, v.color, (cx - L // 2 + 12, cy - W // 2 + 1, L - 24, 4))
                pygame.draw.rect(surf, v.color, (cx - L // 2 + 12, cy + W // 2 - 5, L - 24, 4))
            elif v.kind == "van":
                # Boxy bakery delivery van
                pygame.draw.rect(surf, (248, 246, 240), (cx - L // 2 + 3, cy - W // 2 + 3, L - 20, W - 6), border_radius=3)
                pygame.draw.rect(surf, COLORS["amber"], (cx - L // 2 + 6, cy - 4, L - 26, 8), border_radius=2)
                # Windshield
                pygame.draw.rect(surf, (48, 72, 92), (cx + L // 2 - 18, cy - W // 2 + 4, 12, W - 8), border_radius=2)
                # Hood seam
                pygame.draw.line(surf, dark_edge, (cx + L // 2 - 18, cy - W // 2), (cx + L // 2 - 18, cy + W // 2), 2)
            elif v.kind == "minivan":
                # Classic Mazda 5 / Kia Carnival style family minivan
                # Front windshield & rear window
                pygame.draw.rect(surf, (48, 74, 96), (cx + 9, cy - W // 2 + 4, 12, W - 8), border_radius=3)
                pygame.draw.rect(surf, (48, 74, 96), (cx - L // 2 + 5, cy - W // 2 + 5, 9, W - 10), border_radius=2)
                # Roof panel & sliding door seams
                pygame.draw.rect(surf, (min(255, v.color[0] + 16), min(255, v.color[1] + 16), min(255, v.color[2] + 16)),
                                 (cx - 18, cy - W // 2 + 4, 27, W - 8), border_radius=3)
                pygame.draw.line(surf, (92, 98, 106), (cx - 16, cy - W // 2 + 6), (cx + 8, cy - W // 2 + 6), 2)
                pygame.draw.line(surf, (92, 98, 106), (cx - 16, cy + W // 2 - 6), (cx + 8, cy + W // 2 - 6), 2)
            elif v.kind == "taxi":
                # Classic old white taxi with yellow rooftop sign & checkered band
                pygame.draw.rect(surf, (48, 74, 96), (cx + 7, cy - W // 2 + 4, 11, W - 8), border_radius=2)
                pygame.draw.rect(surf, (48, 74, 96), (cx - 20, cy - W // 2 + 5, 10, W - 10), border_radius=2)
                # Checkered side stripe
                for i, bx in enumerate(range(cx - 22, cx + 18, 6)):
                    if i % 2 == 0:
                        pygame.draw.rect(surf, (38, 38, 38), (bx, cy - W // 2 + 1, 5, 3))
                        pygame.draw.rect(surf, (38, 38, 38), (bx, cy + W // 2 - 4, 5, 3))
                # Iconic glowing yellow rooftop TAXI sign
                pygame.draw.rect(surf, (250, 208, 42), (cx - 7, cy - 8, 14, 16), border_radius=2)
                pygame.draw.rect(surf, (62, 52, 24), (cx - 7, cy - 8, 14, 16), 1, border_radius=2)
            elif v.kind == "inspector":
                # Municipal traffic inspector car with orange-blue lightbar!
                pygame.draw.rect(surf, (48, 74, 96), (cx + 8, cy - W // 2 + 4, 11, W - 8), border_radius=2)
                pygame.draw.rect(surf, (48, 74, 96), (cx - 20, cy - W // 2 + 5, 9, W - 10), border_radius=2)
                pygame.draw.rect(surf, (238, 142, 34), (cx - L // 2 + 3, cy - 3, L - 6, 6))
                # Flashing lightbar
                flash = int(t * 9.0) % 2 == 0
                c_left = (255, 168, 34) if flash else (120, 82, 28)
                c_right = (52, 134, 248) if not flash else (36, 62, 128)
                pygame.draw.rect(surf, (42, 46, 52), (cx - 5, cy - 11, 10, 22), border_radius=2)
                pygame.draw.rect(surf, c_left, (cx - 4, cy - 10, 8, 9), border_radius=1)
                pygame.draw.rect(surf, c_right, (cx - 4, cy + 1, 8, 9), border_radius=1)

            # Headlights & brake lights
            pygame.draw.rect(surf, (255, 248, 206), (cx + L // 2 - 4, cy - W // 2 + 4, 4, 6), border_radius=1)
            pygame.draw.rect(surf, (255, 248, 206), (cx + L // 2 - 4, cy + W // 2 - 10, 4, 6), border_radius=1)
            bl_col = (255, 62, 54) if v.brake_lights else (152, 42, 42)
            pygame.draw.rect(surf, bl_col, (cx - L // 2, cy - W // 2 + 4, 4, 6), border_radius=1)
            pygame.draw.rect(surf, bl_col, (cx - L // 2, cy + W // 2 - 10, 4, 6), border_radius=1)

            # Visible roof-rack cargo for Gemach Delivery (chairs & tables shaking with balance!)
            if v.cargo_items:
                jx = math.sin(t * 28.0) * v.cargo_shake * 3.5
                jy = math.cos(t * 34.0) * v.cargo_shake * 3.5
                tables = [i for i in v.cargo_items if i == "table"]
                chairs = [i for i in v.cargo_items if i == "chair"]
                # Folding tables underneath
                for idx in range(len(tables)):
                    pygame.draw.rect(surf, (244, 240, 228), (cx - 18 + jx, cy - 11 + idx * 3 + jy, 34, 20), border_radius=2)
                    pygame.draw.rect(surf, (138, 134, 126), (cx - 18 + jx, cy - 11 + idx * 3 + jy, 34, 20), 1, border_radius=2)
                # Chairs stacked neatly on top
                for idx in range(len(chairs)):
                    ox_c = -12 + (idx % 3) * 10 + jx
                    oy_c = -7 + (idx // 3) * 10 + jy
                    pygame.draw.rect(surf, (250, 250, 252), (cx + ox_c, cy + oy_c, 9, 9), border_radius=1)
                    pygame.draw.rect(surf, (78, 134, 102), (cx + ox_c, cy + oy_c, 9, 9), 1, border_radius=1)
                # Bungee cords
                pygame.draw.line(surf, (198, 62, 54), (cx - 16, cy - W // 2 + 3), (cx - 16, cy + W // 2 - 3), 2)
                pygame.draw.line(surf, (198, 62, 54), (cx + 12, cy - W // 2 + 3), (cx + 12, cy + W // 2 - 3), 2)

            # Warm challah crate peeking marker on roof/windshield during Erev Shabbat Rush
            if v.has_challah:
                pygame.draw.rect(surf, (224, 152, 52), (cx - 8, cy - 6, 14, 12), border_radius=2)
                pygame.draw.rect(surf, (252, 224, 142), (cx - 6, cy - 4, 10, 8), border_radius=1)

        # Rotate body and shadow cleanly
        rot = pygame.transform.rotate(surf, -v.angle)
        sh = pygame.Surface(rot.get_size(), pygame.SRCALPHA)
        mask = pygame.mask.from_surface(rot)
        sh.blit(mask.to_surface(setcolor=(28, 22, 16, 78), unsetcolor=(0, 0, 0, 0)), (0, 0))

        sx, sy = v.x - ox, v.y - oy
        if is_player:
            # Subtle golden aura under player's current car so it's unmistakable
            ring = pygame.Surface((max(L, W) + 28, max(L, W) + 28), pygame.SRCALPHA)
            rc = ring.get_width() // 2
            pygame.draw.circle(ring, (252, 214, 88, 95), (rc, rc), int(max(L, W) * 0.44), 3)
            screen.blit(ring, (sx - rc, sy - rc))

        screen.blit(sh, (sx - sh.get_width() // 2 + 5, sy - sh.get_height() // 2 + 6))
        screen.blit(rot, (sx - rot.get_width() // 2, sy - rot.get_height() // 2))

        # Expanding horn ring visual!
        if v.horn_timer > 0:
            hr = int(20 + (0.45 - v.horn_timer) * 140)
            alpha = int(200 * (v.horn_timer / 0.45))
            if hr > 6 and alpha > 5:
                hs = pygame.Surface((hr * 2 + 6, hr * 2 + 6), pygame.SRCALPHA)
                pygame.draw.circle(hs, (252, 222, 118, alpha), (hr + 3, hr + 3), hr, 3)
                screen.blit(hs, (sx - hr - 3, sy - hr - 3))

    def _draw_pedestrian(self, screen: pygame.Surface, p: Pedestrian, ox: int, oy: int, t: float) -> None:
        sx, sy = p.x - ox, p.y - oy
        hop = math.sin(p.hop_timer * math.pi / 0.45) * 9.0 if p.hop_timer > 0 else 0.0
        sy_draw = sy - hop
        rad = math.radians(p.angle)
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = -fy, fx

        # Ground shadow
        pygame.draw.ellipse(screen, (62, 54, 44), (int(sx - 8), int(sy - 3), 16, 10))

        # Stroller pushed gently in front of modest mom!
        if p.accessory == "stroller":
            st_x, st_y = sx + fx * 15, sy + fy * 15
            pygame.draw.circle(screen, (48, 52, 60), (int(st_x), int(st_y)), 7)
            pygame.draw.circle(screen, (112, 146, 184), (int(st_x), int(st_y)), 5)
            pygame.draw.line(screen, (64, 68, 72), (sx + fx * 5, sy + fy * 5), (st_x, st_y), 2)

        swing = math.sin(p.walk_phase) * 2.5

        if p.style in ("woman_tichel", "woman_sheitel", "woman_beret", "girl"):
            # Strictly modest full-length skirt + long-sleeved top + head covering
            scale = 0.78 if p.style == "girl" else 1.0
            # Flared ankle-length skirt base
            pygame.draw.ellipse(screen, p.clothing_color, (int(sx - 10 * scale), int(sy_draw - 8 * scale), int(20 * scale), int(18 * scale)))
            dark_s = (max(0, p.clothing_color[0] - 28), max(0, p.clothing_color[1] - 28), max(0, p.clothing_color[2] - 28))
            pygame.draw.ellipse(screen, dark_s, (int(sx - 10 * scale), int(sy_draw - 8 * scale), int(20 * scale), int(18 * scale)), 1)
            # Modest long sleeves swinging softly
            lx = sx + rx * (8 * scale) + fx * swing
            ly = sy_draw + ry * (8 * scale) + fy * swing
            ax = sx - rx * (8 * scale) - fx * swing
            ay = sy_draw - ry * (8 * scale) - fy * swing
            pygame.draw.circle(screen, p.clothing_color, (int(lx), int(ly)), int(3.5 * scale))
            pygame.draw.circle(screen, p.clothing_color, (int(ax), int(ay)), int(3.5 * scale))
            # Head covering (tichel scarf / beret / neat sheitel wig)
            pygame.draw.circle(screen, p.head_color, (int(sx), int(sy_draw - 1)), int(6.5 * scale))
            if p.style == "woman_tichel":
                # Small tied headscarf tail at back
                pygame.draw.circle(screen, p.head_color, (int(sx - fx * 6), int(sy_draw - 1 - fy * 6)), 3)
            elif p.style == "woman_beret":
                pygame.draw.circle(screen, (min(255, p.head_color[0] + 28), min(255, p.head_color[1] + 28), min(255, p.head_color[2] + 28)),
                                   (int(sx), int(sy_draw - 2)), int(4 * scale))
            elif p.style == "woman_sheitel":
                # Soft hair gloss band
                pygame.draw.arc(screen, (min(255, p.head_color[0] + 40), min(255, p.head_color[1] + 32), min(255, p.head_color[2] + 26)),
                                (int(sx - 5), int(sy_draw - 6), 10, 10), 0.4, 2.7, 2)
        else:
            # Haredi man or boy: black suit/white shirt + fedora / shtreimel / kippah
            scale = 0.78 if p.style == "boy" else 1.0
            # Shoulders / suit jacket
            pygame.draw.ellipse(screen, p.clothing_color, (int(sx - 9 * scale), int(sy_draw - 7 * scale), int(18 * scale), int(15 * scale)))
            # White shirt collar triangle in front
            pygame.draw.circle(screen, COLORS["shirt_white"], (int(sx + fx * 3 * scale), int(sy_draw + fy * 3 * scale)), int(3.2 * scale))
            # Arm swing
            lx = sx + rx * (8 * scale) + fx * swing
            ly = sy_draw + ry * (8 * scale) + fy * swing
            ax = sx - rx * (8 * scale) - fx * swing
            ay = sy_draw - ry * (8 * scale) - fy * swing
            pygame.draw.circle(screen, p.clothing_color, (int(lx), int(ly)), int(3.2 * scale))
            pygame.draw.circle(screen, p.clothing_color, (int(ax), int(ay)), int(3.2 * scale))

            if p.style == "man_hat":
                # Black Borsalino hat brim + crown + ribbon band
                pygame.draw.circle(screen, COLORS["hat_black"], (int(sx), int(sy_draw - 1)), int(7.2 * scale))
                pygame.draw.circle(screen, COLORS["hat_band"], (int(sx), int(sy_draw - 1)), int(5.0 * scale), 1)
                pygame.draw.circle(screen, (36, 38, 46), (int(sx), int(sy_draw - 1)), int(3.8 * scale))
            elif p.style == "man_shtreimel":
                # Festive round fur shtreimel!
                pygame.draw.circle(screen, COLORS["shtreimel_fur"], (int(sx), int(sy_draw - 1)), int(8.2 * scale))
                pygame.draw.circle(screen, COLORS["shtreimel_rim"], (int(sx), int(sy_draw - 1)), int(6.5 * scale), 2)
                pygame.draw.circle(screen, (68, 42, 24), (int(sx), int(sy_draw - 1)), int(3.5 * scale))
            else:
                # Head + knitted kippah
                pygame.draw.circle(screen, (52, 38, 28), (int(sx), int(sy_draw - 1)), int(5.8 * scale))
                pygame.draw.circle(screen, p.head_color, (int(sx - fx * 0.8), int(sy_draw - 1 - fy * 0.8)), int(4.0 * scale))

        # Challah / tallit / shopping bag accessories
        if p.accessory == "challah_bag":
            pygame.draw.rect(screen, (242, 204, 114), (int(sx - rx * 10 - 3), int(sy_draw - ry * 10 - 3), 7, 7), border_radius=2)
        elif p.accessory == "tallit_bag":
            pygame.draw.rect(screen, (42, 62, 118), (int(sx + rx * 10 - 3), int(sy_draw + ry * 10 - 4), 7, 9), border_radius=1)
        elif p.accessory == "shopping_bag":
            pygame.draw.rect(screen, (226, 224, 218), (int(sx + rx * 10 - 3), int(sy_draw + ry * 10 - 3), 6, 7), border_radius=1)

        if p.is_friend:
            # Friendly golden ring so Minyan pickup friends pop!
            pulse = 13 + math.sin(t * 6.0) * 3.0
            pygame.draw.circle(screen, COLORS["royal_blue"], (int(sx), int(sy)), int(pulse), 2)

    def _draw_player_on_foot(self, screen: pygame.Surface, p: Player, ox: int, oy: int, t: float) -> None:
        sx, sy = p.x - ox, p.y - oy
        # Player marker halo
        pulse = 15 + math.sin(t * 5.0) * 2.5
        hs = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(hs, (252, 214, 88, 120), (24, 24), int(pulse), 2)
        screen.blit(hs, (sx - 24, sy - 24))

        rad = math.radians(p.angle)
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = -fy, fx
        swing = math.sin(p.walk_phase) * 3.2

        pygame.draw.ellipse(screen, (44, 36, 28), (int(sx - 9), int(sy - 3), 18, 11))
        # Black suit shoulders
        pygame.draw.ellipse(screen, COLORS["suit_black"], (int(sx - 10), int(sy - 8), 20, 16))
        # White shirt collar visible in front
        pygame.draw.circle(screen, COLORS["shirt_white"], (int(sx + fx * 4), int(sy + fy * 4)), 4)
        # Arms
        pygame.draw.circle(screen, COLORS["suit_black"], (int(sx + rx * 9 + fx * swing), int(sy + ry * 9 + fy * swing)), 3)
        pygame.draw.circle(screen, COLORS["suit_black"], (int(sx - rx * 9 - fx * swing), int(sy - ry * 9 - fy * swing)), 3)
        # Iconic black fedora hat with subtle gold shimmer edge
        pygame.draw.circle(screen, COLORS["hat_black"], (int(sx), int(sy - 1)), 8)
        pygame.draw.circle(screen, COLORS["gold"], (int(sx), int(sy - 1)), 6, 1)
        pygame.draw.circle(screen, (38, 40, 48), (int(sx), int(sy - 1)), 4)

        if p.carrying == "challah":
            pygame.draw.rect(screen, (238, 192, 82), (int(sx + fx * 9 - 5), int(sy + fy * 9 - 4), 10, 8), border_radius=2)

    def _draw_warden(self, screen: pygame.Surface, w: Warden, ox: int, oy: int, t: float) -> None:
        sx, sy = w.x - ox, w.y - oy
        rad = math.radians(w.angle)
        fx, fy = math.cos(rad), math.sin(rad)
        # Shadow & subtle alert halo
        pygame.draw.circle(screen, (238, 152, 34), (int(sx), int(sy)), int(14 + math.sin(t * 9) * 2), 2)
        pygame.draw.ellipse(screen, (44, 36, 28), (int(sx - 9), int(sy - 3), 18, 11))
        # High-vis yellow vest over dark shirt!
        pygame.draw.ellipse(screen, COLORS["vest_hivis"], (int(sx - 10), int(sy - 8), 20, 16))
        pygame.draw.line(screen, (248, 250, 240), (int(sx - 6), int(sy)), (int(sx + 6), int(sy)), 2)
        # Cap / hat
        pygame.draw.circle(screen, (32, 46, 78), (int(sx), int(sy - 1)), 7)
        pygame.draw.circle(screen, (238, 242, 248), (int(sx + fx * 3), int(sy - 1 + fy * 3)), 2)
        # Yellow megaphone held ahead!
        mx, my = sx + fx * 12, sy + fy * 12
        pygame.draw.polygon(
            screen,
            (252, 206, 48),
            [
                (mx - fx * 3, my - fy * 3),
                (mx + fx * 7 - fy * 5, my + fy * 7 + fx * 5),
                (mx + fx * 7 + fy * 5, my + fy * 7 - fx * 5),
            ],
        )

    def _draw_megaphone_waves(self, screen: pygame.Surface, sx: float, sy: float, angle: float, t: float) -> None:
        rad = math.radians(angle)
        for i in range(3):
            r = 16 + ((t * 68 + i * 16) % 44)
            alpha = int(220 * (1.0 - r / 60.0))
            if alpha <= 0:
                continue
            ws = pygame.Surface((int(r * 2 + 8), int(r * 2 + 8)), pygame.SRCALPHA)
            c = ws.get_width() // 2
            rect = pygame.Rect(c - int(r), c - int(r), int(r * 2), int(r * 2))
            pygame.draw.arc(ws, (252, 198, 42, alpha), rect, -rad - 0.65, -rad + 0.65, 3)
            screen.blit(ws, (sx - c, sy - c))

    def _draw_dir_arrow(self, screen: pygame.Surface, ax: float, ay: float, ang: float, color: Tuple[int, int, int], dist_m: float) -> None:
        fx, fy = math.cos(ang), math.sin(ang)
        rx, ry = -fy, fx
        tip = (ax + fx * 14, ay + fy * 14)
        left = (ax - fx * 8 + rx * 9, ay - fy * 8 + ry * 9)
        mid = (ax - fx * 4, ay - fy * 4)
        right = (ax - fx * 8 - rx * 9, ay - fy * 8 - ry * 9)
        pygame.draw.polygon(screen, (28, 22, 18), [(p[0] + 1, p[1] + 2) for p in (tip, left, mid, right)])
        pygame.draw.polygon(screen, color, [tip, left, mid, right])
        pygame.draw.polygon(screen, COLORS["cream"], [tip, left, mid, right], 2)
        dt = self.font_tiny.render(f"{int(dist_m)}m", True, COLORS["text_light"])
        bg = pygame.Rect(ax - dt.get_width() // 2 - 4, ay + 12, dt.get_width() + 8, dt.get_height() + 2)
        pygame.draw.rect(screen, (22, 31, 52), bg, border_radius=4)
        screen.blit(dt, (bg.left + 4, bg.top + 1))

    def _draw_friend_tag(self, screen: pygame.Surface, sx: float, sy: float, name: str, t: float) -> None:
        bob = math.sin(t * 5.0) * 3.0
        txt = self.font_tiny.render(f"{name}!", True, COLORS["cream"])
        box = pygame.Rect(sx - txt.get_width() // 2 - 6, sy - 10 + bob, txt.get_width() + 12, txt.get_height() + 4)
        pygame.draw.rect(screen, COLORS["royal_blue"], box, border_radius=5)
        pygame.draw.rect(screen, COLORS["gold"], box, 1, border_radius=5)
        screen.blit(txt, (box.left + 6, box.top + 2))

    def _draw_bubble(
        self,
        screen: pygame.Surface,
        sx: float,
        sy: float,
        text: str,
        bg: Tuple[int, int, int] = (255, 252, 242),
        border: Tuple[int, int, int] = (72, 62, 50),
    ) -> None:
        surf = self.font_bubble.render(text, True, COLORS["text_dark"])
        pad_x, pad_y = 8, 4
        w, h = surf.get_width() + pad_x * 2, surf.get_height() + pad_y * 2
        bx = max(10, min(SCREEN_WIDTH - w - 10, int(sx - w // 2)))
        by = max(10, min(SCREEN_HEIGHT - h - 10, int(sy - h)))
        rect = pygame.Rect(bx, by, w, h)
        pygame.draw.rect(screen, bg, rect, border_radius=7)
        pygame.draw.rect(screen, border, rect, 2, border_radius=7)
        # Small speech pointer triangle
        tx = max(bx + 8, min(bx + w - 8, int(sx)))
        pygame.draw.polygon(screen, bg, [(tx - 4, by + h - 1), (tx + 4, by + h - 1), (tx, by + h + 5)])
        pygame.draw.line(screen, border, (tx - 4, by + h), (tx, by + h + 5), 2)
        pygame.draw.line(screen, border, (tx + 4, by + h), (tx, by + h + 5), 2)
        screen.blit(surf, (bx + pad_x, by + pad_y))
