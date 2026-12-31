"""UI components: Main Menu, HUD, Minimap, Pause Menu, Controls, and Mission Results."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from src.config import COLORS, MISSION_META, SCREEN_HEIGHT, SCREEN_WIDTH, SHAILAH_MAX
from src.entities import Player, Vehicle, Warden
from src.missions import ActiveMission, MissionResult
from src.renderer import get_font
from src.world import World


@dataclass
class Button:
    id: str
    rect: pygame.Rect
    label: str
    accent: Tuple[int, int, int] = (236, 186, 64)
    sublabel: str = ""
    hovered: bool = False


class GameUI:
    """Renders warm Jerusalem-navy themed menus, HUD, minimap, and overlays."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.font_title = get_font(54, bold=True)
        self.font_subtitle = get_font(19, bold=True)
        self.font_h2 = get_font(28, bold=True)
        self.font_btn = get_font(17, bold=True)
        self.font_hud_big = get_font(24, bold=True)
        self.font_hud = get_font(15, bold=True)
        self.font_hud_sm = get_font(12, bold=True)
        self.font_body = get_font(14, bold=False)

        # Minimap cache surface
        self.map_w = 216
        self.map_h = 154
        self.map_rect = pygame.Rect(SCREEN_WIDTH - self.map_w - 16, SCREEN_HEIGHT - self.map_h - 16, self.map_w, self.map_h)
        self.minimap_base = self._build_minimap_base()

        # Clickable buttons stored per screen state
        self.buttons: List[Button] = []

    def _build_minimap_base(self) -> pygame.Surface:
        s = pygame.Surface((self.map_w, self.map_h))
        s.fill((48, 56, 70))
        sx = self.map_w / self.world.width
        sy = self.map_h / self.world.height
        # Blocks
        for blk in self.world.sidewalk_blocks:
            r = pygame.Rect(int(blk.left * sx), int(blk.top * sy), max(2, int(blk.width * sx)), max(2, int(blk.height * sy)))
            pygame.draw.rect(s, (108, 102, 88), r)
        # Parks
        for pr in self.world.park_rects:
            r = pygame.Rect(int(pr.left * sx), int(pr.top * sy), max(2, int(pr.width * sx)), max(2, int(pr.height * sy)))
            pygame.draw.rect(s, (86, 128, 82), r)
        # Roads
        for seg in self.world.roads:
            r = pygame.Rect(int(seg.rect.left * sx), int(seg.rect.top * sy), max(2, int(seg.rect.width * sx)), max(2, int(seg.rect.height * sy)))
            pygame.draw.rect(s, (186, 188, 192), r)
        # Key landmarks dots
        for lm in self.world.landmarks.values():
            if lm.kind in ("bakery", "synagogue", "gemach"):
                lx, ly = int(lm.x * sx), int(lm.y * sy)
                pygame.draw.circle(s, lm.color, (lx, ly), 4)
                pygame.draw.circle(s, (255, 255, 255), (lx, ly), 4, 1)
        return s

    def update_hover(self, mouse_pos: Tuple[int, int]) -> None:
        for b in self.buttons:
            b.hovered = b.rect.collidepoint(mouse_pos)

    def handle_click(self, mouse_pos: Tuple[int, int]) -> Optional[str]:
        for b in self.buttons:
            if b.rect.collidepoint(mouse_pos):
                return b.id
        return None

    def _draw_panel(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        border_color: Tuple[int, int, int] = COLORS["gold"],
        alpha: int = 222,
        radius: int = 12,
    ) -> None:
        ps = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(ps, (20, 28, 46, alpha), (0, 0, rect.width, rect.height), border_radius=radius)
        pygame.draw.rect(ps, (*border_color, 235), (0, 0, rect.width, rect.height), 2, border_radius=radius)
        screen.blit(ps, rect.topleft)

    def _draw_button(self, screen: pygame.Surface, b: Button) -> None:
        bg = (42, 56, 84) if b.hovered else (28, 38, 60)
        border = COLORS["gold_bright"] if b.hovered else b.accent
        ps = pygame.Surface((b.rect.width, b.rect.height), pygame.SRCALPHA)
        pygame.draw.rect(ps, (*bg, 240), (0, 0, b.rect.width, b.rect.height), border_radius=9)
        pygame.draw.rect(ps, border, (0, 0, b.rect.width, b.rect.height), 3 if b.hovered else 2, border_radius=9)
        # Left color bar
        pygame.draw.rect(ps, b.accent, (6, 8, 6, b.rect.height - 16), border_radius=3)
        screen.blit(ps, b.rect.topleft)

        lbl = self.font_btn.render(b.label, True, COLORS["text_light"])
        if b.sublabel:
            sub = self.font_hud_sm.render(b.sublabel, True, COLORS["text_muted"])
            screen.blit(lbl, (b.rect.left + 22, b.rect.top + 8))
            screen.blit(sub, (b.rect.left + 22, b.rect.top + 28))
        else:
            screen.blit(lbl, (b.rect.centerx - lbl.get_width() // 2 + 4, b.rect.centery - lbl.get_height() // 2))

    # ------------------------------------------------------------------
    # MAIN MENU (drawn over live panning neighborhood!)
    # ------------------------------------------------------------------
    def draw_main_menu(
        self,
        screen: pygame.Surface,
        sound_on: bool,
        completed_ids: set[str],
        best_score: int,
        show_controls: bool,
        t: float,
    ) -> None:
        self.buttons = []
        # Soft dark gradient backdrop so title & live streets both shine!
        shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        shade.fill((16, 22, 36, 128))
        screen.blit(shade, (0, 0))

        # Left side card for title & buttons
        card = pygame.Rect(58, 48, 468, 624)
        self._draw_panel(screen, card, COLORS["gold"], alpha=228, radius=18)

        # Decorative gold banner header
        banner_lbl = self.font_hud_sm.render("BNEI BRAK  •  GEULA, JERUSALEM", True, COLORS["gold_bright"])
        screen.blit(banner_lbl, (card.centerx - banner_lbl.get_width() // 2, card.top + 26))

        # Title with subtle warm glow shadow
        title_txt = "GEULA RUSH"
        ts = self.font_title.render(title_txt, True, COLORS["cream"])
        tsh = self.font_title.render(title_txt, True, (18, 12, 6))
        screen.blit(tsh, (card.centerx - ts.get_width() // 2 + 3, card.top + 52))
        screen.blit(ts, (card.centerx - ts.get_width() // 2, card.top + 49))

        sub = self.font_subtitle.render("Erev Shabbat Edition", True, COLORS["gold"])
        screen.blit(sub, (card.centerx - sub.get_width() // 2, card.top + 112))

        pygame.draw.line(screen, (96, 108, 134), (card.left + 40, card.top + 148), (card.right - 40, card.top + 148), 2)

        # Buttons
        bx = card.left + 36
        bw = card.width - 72
        y = card.top + 170

        play_btn = Button("start_free", pygame.Rect(bx, y, bw, 52), "PLAY  (Free Roam)", COLORS["gold"], "Explore streets, drive any car, start missions anytime")
        self.buttons.append(play_btn)
        y += 66

        for key, mid, sub_t in [
            ("1", "challah", "Deliver hot Challah & kugel to 3 families"),
            ("2", "minyan", "Pick up 3 friends before Minyan starts"),
            ("3", "gemach", "Haul 6 chairs & 2 tables without dropping"),
        ]:
            meta = MISSION_META[mid]
            done_mark = "  [DONE]" if mid in completed_ids else ""
            b = Button(
                f"mission_{mid}",
                pygame.Rect(bx, y, bw, 50),
                f"{key}. {meta['title']}{done_mark}",
                meta["color"],
                sub_t,
            )
            self.buttons.append(b)
            y += 60

        y += 10
        row_w = (bw - 12) // 2
        self.buttons.append(Button("controls", pygame.Rect(bx, y, row_w, 44), "CONTROLS", (118, 148, 198)))
        self.buttons.append(Button("toggle_sound", pygame.Rect(bx + row_w + 12, y, row_w, 44), f"SOUND: {'ON' if sound_on else 'OFF'}", COLORS["emerald"] if sound_on else COLORS["crimson"]))
        y += 56
        self.buttons.append(Button("quit", pygame.Rect(bx, y, bw, 42), "QUIT GAME", (164, 72, 72)))

        for b in self.buttons:
            self._draw_button(screen, b)

        # Footer credit & high score
        score_line = self.font_hud_sm.render(f"Best Shkoyach Score: {best_score} pts   •   Family-Friendly & Non-Violent", True, COLORS["text_muted"])
        screen.blit(score_line, (card.centerx - score_line.get_width() // 2, card.bottom - 30))

        # Right side floating highlights card (or Controls overlay)
        if show_controls:
            self._draw_controls_card(screen, pygame.Rect(580, 96, 620, 520))
        else:
            info = pygame.Rect(738, 430, 480, 210)
            self._draw_panel(screen, info, (186, 172, 134), alpha=205, radius=14)
            lines = [
                ("Neighborhood Highlights", COLORS["gold_bright"], self.font_h2),
                ("• Family minivans, E-bikes, buses, vans & old taxis", COLORS["cream"], self.font_body),
                ("• Zalman's Bakery, Beit Midrash, Avi's Falafel & Gemach", COLORS["cream"], self.font_body),
                ("• Hanging laundry, solar water heaters & stone alleys", COLORS["cream"], self.font_body),
                ("• Megaphone wardens chase illegal parking & speeding!", COLORS["amber"], self.font_body),
                ("• Press E to enter/exit vehicles, H for friendly horn!", COLORS["text_muted"], self.font_body),
            ]
            ly = info.top + 22
            for text, col, fnt in lines:
                surf = fnt.render(text, True, col)
                screen.blit(surf, (info.left + 24, ly))
                ly += 34 if fnt == self.font_h2 else 28

            # Live pill badge
            pulse = int(170 + math.sin(t * 3.0) * 65)
            badge = pygame.Rect(SCREEN_WIDTH - 270, 32, 232, 34)
            self._draw_panel(screen, badge, (COLORS["gold"][0], COLORS["gold"][1], min(255, pulse)), alpha=210, radius=16)
            bt = self.font_hud_sm.render("LIVE NEIGHBORHOOD PREVIEW", True, COLORS["gold_bright"])
            screen.blit(bt, (badge.centerx - bt.get_width() // 2, badge.centery - bt.get_height() // 2))

    # ------------------------------------------------------------------
    # IN-GAME HUD
    # ------------------------------------------------------------------
    def draw_hud(
        self,
        screen: pygame.Surface,
        score: int,
        shailah: float,
        warden_msg: str,
        player: Player,
        active_mission: Optional[ActiveMission],
        vehicles: List[Vehicle],
        wardens: List[Warden],
        sound_on: bool,
        street_name: str,
        nearby_vehicle: Optional[Vehicle],
        parking_status: str,
        t: float,
    ) -> None:
        self.buttons = []

        # 1. TOP-LEFT: Shkoyach Score + Shailah Attention Meter
        tl = pygame.Rect(16, 14, 316, 108)
        self._draw_panel(screen, tl, COLORS["gold"], alpha=218)

        lbl_sc = self.font_hud_sm.render("SHKOYACH SCORE", True, COLORS["gold"])
        val_sc = self.font_hud_big.render(f"{score:,}", True, COLORS["cream"])
        screen.blit(lbl_sc, (tl.left + 14, tl.top + 8))
        screen.blit(val_sc, (tl.left + 14, tl.top + 23))

        # Shailah meter (5 megaphone stars!)
        lbl_sh = self.font_hud_sm.render("SHAILAH METER", True, COLORS["amber"] if shailah >= 1 else COLORS["text_muted"])
        screen.blit(lbl_sh, (tl.left + 14, tl.top + 57))
        level = int(math.ceil(shailah)) if shailah > 0.2 else 0
        for i in range(int(SHAILAH_MAX)):
            cx = tl.left + 26 + i * 28
            cy = tl.top + 84
            active = i < level
            fill_col = COLORS["crimson"] if active and level >= 4 else (COLORS["amber"] if active else (58, 68, 86))
            pygame.draw.circle(screen, fill_col, (cx, cy), 10)
            pygame.draw.circle(screen, COLORS["gold_bright"] if active else (96, 106, 126), (cx, cy), 10, 2)
            # Tiny megaphone triangle glyph inside
            if active:
                pygame.draw.polygon(screen, COLORS["cream"], [(cx - 5, cy - 2), (cx + 4, cy - 5), (cx + 4, cy + 5), (cx - 5, cy + 2)])
        if warden_msg:
            wm = self.font_hud_sm.render(warden_msg[:26], True, (255, 224, 132))
            screen.blit(wm, (tl.left + 170, tl.top + 76))
        elif shailah >= 0.4:
            wm = self.font_hud_sm.render("Warden watching!", True, (255, 206, 120))
            screen.blit(wm, (tl.left + 170, tl.top + 76))
        else:
            wm = self.font_hud_sm.render("Peaceful!", True, (132, 226, 162))
            screen.blit(wm, (tl.left + 170, tl.top + 76))

        # 2. TOP-CENTER: Current Mission Banner OR Free Roam Selector
        if active_mission is not None:
            mc = pygame.Rect(SCREEN_WIDTH // 2 - 220, 14, 440, 102 if active_mission.id == "gemach" else 88)
            self._draw_panel(screen, mc, active_mission.color, alpha=224)

            title = self.font_hud.render(active_mission.title.upper(), True, active_mission.color)
            screen.blit(title, (mc.left + 16, mc.top + 10))

            # Timer pill on right side of mission banner
            t_col = COLORS["crimson"] if active_mission.time_left < 15 else (COLORS["amber"] if active_mission.time_left < 30 else COLORS["emerald"])
            secs = max(0, int(math.ceil(active_mission.time_left)))
            t_str = f"{secs // 60}:{secs % 60:02d}"
            t_pill = pygame.Rect(mc.right - 92, mc.top + 8, 78, 28)
            pygame.draw.rect(screen, t_col, t_pill, border_radius=8)
            t_surf = self.font_hud.render(t_str, True, COLORS["cream"])
            screen.blit(t_surf, (t_pill.centerx - t_surf.get_width() // 2, t_pill.centery - t_surf.get_height() // 2))

            obj = self.font_hud_sm.render(active_mission.objective_text, True, COLORS["cream"])
            screen.blit(obj, (mc.left + 16, mc.top + 38))

            prog = self.font_hud_sm.render(f"Progress: {active_mission.progress_text()}", True, COLORS["gold_bright"])
            screen.blit(prog, (mc.left + 16, mc.top + 60))

            # Cargo Stability bar during Gemach delivery!
            if active_mission.id == "gemach" and player.in_vehicle is not None and player.in_vehicle.cargo_items:
                stab = max(0.0, min(1.0, player.in_vehicle.cargo_stability))
                bar_r = pygame.Rect(mc.left + 150, mc.top + 79, mc.width - 170, 12)
                pygame.draw.rect(screen, (42, 48, 62), bar_r, border_radius=6)
                b_col = COLORS["emerald"] if stab < 0.45 else (COLORS["amber"] if stab < 0.75 else COLORS["crimson"])
                fill_w = int(bar_r.width * stab)
                if fill_w > 0:
                    pygame.draw.rect(screen, b_col, (bar_r.left, bar_r.top, fill_w, bar_r.height), border_radius=6)
                pygame.draw.rect(screen, COLORS["cream"], bar_r, 1, border_radius=6)
                sl = self.font_hud_sm.render("Cargo Shake:", True, COLORS["text_muted"])
                screen.blit(sl, (mc.left + 64, mc.top + 77))
        else:
            mc = pygame.Rect(SCREEN_WIDTH // 2 - 224, 14, 448, 66)
            self._draw_panel(screen, mc, (142, 156, 184), alpha=205)
            hdr = self.font_hud_sm.render("FREE ROAM  •  Press 1 / 2 / 3 or drive into a glowing beacon:", True, COLORS["gold_bright"])
            screen.blit(hdr, (mc.centerx - hdr.get_width() // 2, mc.top + 8))
            chip_w = 136
            start_x = mc.left + 12
            for i, (mid, key) in enumerate([("challah", "1"), ("minyan", "2"), ("gemach", "3")]):
                meta = MISSION_META[mid]
                cr = pygame.Rect(start_x + i * (chip_w + 8), mc.top + 30, chip_w, 26)
                b = Button(f"quick_{mid}", cr, f"[{key}] {meta['short']}", meta["color"])
                self.buttons.append(b)
                pygame.draw.rect(screen, (36, 46, 68) if b.hovered else (26, 34, 52), cr, border_radius=6)
                pygame.draw.rect(screen, meta["color"], cr, 2, border_radius=6)
                ct = self.font_hud_sm.render(f"[{key}] {meta['short']}", True, COLORS["cream"])
                screen.blit(ct, (cr.centerx - ct.get_width() // 2, cr.centery - ct.get_height() // 2))

        # 3. TOP-RIGHT: Sound Toggle & Pause Button
        snd_r = pygame.Rect(SCREEN_WIDTH - 226, 14, 102, 34)
        pau_r = pygame.Rect(SCREEN_WIDTH - 116, 14, 100, 34)
        self.buttons.append(Button("hud_sound", snd_r, f"SND {'ON' if sound_on else 'OFF'}", COLORS["emerald"] if sound_on else COLORS["crimson"]))
        self.buttons.append(Button("hud_pause", pau_r, "PAUSE [P]", COLORS["gold"]))
        for b in self.buttons[-2:]:
            pygame.draw.rect(screen, (38, 50, 74) if b.hovered else (22, 30, 48), b.rect, border_radius=8)
            pygame.draw.rect(screen, b.accent, b.rect, 2, border_radius=8)
            bt = self.font_hud_sm.render(b.label, True, COLORS["cream"])
            screen.blit(bt, (b.rect.centerx - bt.get_width() // 2, b.rect.centery - bt.get_height() // 2))

        # Street name pill right under buttons
        st_pill = pygame.Rect(SCREEN_WIDTH - 226, 54, 210, 26)
        self._draw_panel(screen, st_pill, (124, 134, 154), alpha=198, radius=7)
        st_t = self.font_hud_sm.render(street_name, True, COLORS["cream"])
        screen.blit(st_t, (st_pill.centerx - st_t.get_width() // 2, st_pill.centery - st_t.get_height() // 2))

        # 4. BOTTOM-LEFT: Vehicle / On-foot Status & Prompts
        bl = pygame.Rect(16, SCREEN_HEIGHT - 96, 352, 80)
        self._draw_panel(screen, bl, COLORS["royal_blue"] if player.in_vehicle else COLORS["gold"], alpha=216)
        if player.in_vehicle is not None:
            v = player.in_vehicle
            kmh = int(abs(v.speed) * 0.24)
            vname = self.font_hud.render(v.spec["name"], True, COLORS["gold_bright"])
            screen.blit(vname, (bl.left + 14, bl.top + 10))
            sp_col = COLORS["crimson"] if abs(v.speed) > 235 else COLORS["cream"]
            sp_t = self.font_hud_big.render(f"{kmh} km/h", True, sp_col)
            screen.blit(sp_t, (bl.left + 14, bl.top + 34))
            hint = self.font_hud_sm.render("[E] Exit   [H] Horn   [Space] Brake", True, COLORS["text_muted"])
            screen.blit(hint, (bl.left + 126, bl.top + 48))
            if parking_status:
                pk_col = COLORS["crimson"] if "No Park" in parking_status or "Bus" in parking_status else COLORS["emerald"]
                pk = self.font_hud_sm.render(parking_status, True, pk_col)
                screen.blit(pk, (bl.right - pk.get_width() - 14, bl.top + 12))
        else:
            onf = self.font_hud.render("On Foot (Shloime)", True, COLORS["gold_bright"])
            screen.blit(onf, (bl.left + 14, bl.top + 10))
            if nearby_vehicle is not None:
                prompt = f"Press [E] to enter {nearby_vehicle.spec['short_name']}"
                pt = self.font_hud_sm.render(prompt, True, (142, 240, 174))
                screen.blit(pt, (bl.left + 14, bl.top + 36))
            else:
                pt = self.font_hud_sm.render("Walk to a minivan, taxi, bus, or e-bike", True, COLORS["text_muted"])
                screen.blit(pt, (bl.left + 14, bl.top + 36))
            hint = self.font_hud_sm.render("[WASD] Walk   [Space] Jog   [M] Sound", True, COLORS["text_muted"])
            screen.blit(hint, (bl.left + 14, bl.top + 56))

        # 5. BOTTOM-RIGHT: Live Minimap
        self._draw_minimap(screen, player, vehicles, wardens, active_mission, t)

    def _draw_minimap(
        self,
        screen: pygame.Surface,
        player: Player,
        vehicles: List[Vehicle],
        wardens: List[Warden],
        active_mission: Optional[ActiveMission],
        t: float,
    ) -> None:
        r = self.map_rect
        pygame.draw.rect(screen, COLORS["navy"], r.inflate(6, 6), border_radius=10)
        screen.blit(self.minimap_base, r.topleft)
        pygame.draw.rect(screen, COLORS["gold"], r.inflate(4, 4), 2, border_radius=9)

        sx = self.map_w / self.world.width
        sy = self.map_h / self.world.height

        # Parked & traffic dots
        for v in vehicles:
            if v is player.in_vehicle:
                continue
            vx = r.left + int(v.x * sx)
            vy = r.top + int(v.y * sy)
            col = COLORS["amber"] if v.is_inspector else (102, 210, 198) if not v.is_ai else (225, 225, 232)
            pygame.draw.circle(screen, col, (vx, vy), 3 if v.is_inspector else 2)

        # Active wardens pulsing orange
        for w in wardens:
            if w.active:
                wx = r.left + int((w.vehicle.x if w.vehicle else w.x) * sx)
                wy = r.top + int((w.vehicle.y if w.vehicle else w.y) * sy)
                pygame.draw.circle(screen, (255, 162, 42), (wx, wy), 4)

        # Mission targets pulsing!
        if active_mission is not None:
            pulse = 5 + int((math.sin(t * 7.0) * 0.5 + 0.5) * 4)
            for tid in active_mission.targets:
                lm = self.world.landmarks.get(tid)
                if lm:
                    tx = r.left + int(lm.x * sx)
                    ty = r.top + int(lm.y * sy)
                    pygame.draw.circle(screen, active_mission.color, (tx, ty), pulse, 2)
                    pygame.draw.circle(screen, COLORS["cream"], (tx, ty), 3)

        # Player marker arrow
        px = r.left + int((player.in_vehicle.x if player.in_vehicle else player.x) * sx)
        py = r.top + int((player.in_vehicle.y if player.in_vehicle else player.y) * sy)
        pygame.draw.circle(screen, COLORS["gold_bright"], (px, py), 5)
        pygame.draw.circle(screen, COLORS["navy"], (px, py), 5, 1)

        # Small legend pill above minimap
        lbl = self.font_hud_sm.render("GEULA MAP", True, COLORS["gold_bright"])
        pill = pygame.Rect(r.left, r.top - 24, lbl.get_width() + 14, 20)
        self._draw_panel(screen, pill, COLORS["gold"], alpha=224, radius=6)
        screen.blit(lbl, (pill.left + 7, pill.top + 2))

    # ------------------------------------------------------------------
    # PAUSE MENU
    # ------------------------------------------------------------------
    def draw_pause_menu(self, screen: pygame.Surface, sound_on: bool, has_mission: bool, show_controls: bool) -> None:
        self.buttons = []
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((12, 18, 30, 165))
        screen.blit(ov, (0, 0))

        if show_controls:
            self._draw_controls_card(screen, pygame.Rect(SCREEN_WIDTH // 2 - 310, 100, 620, 520))
            b_back = Button("close_controls", pygame.Rect(SCREEN_WIDTH // 2 - 120, 558, 240, 44), "BACK TO PAUSE", COLORS["gold"])
            self.buttons.append(b_back)
            self._draw_button(screen, b_back)
            return

        card = pygame.Rect(SCREEN_WIDTH // 2 - 200, 118, 400, 484)
        self._draw_panel(screen, card, COLORS["gold"], alpha=238, radius=16)

        h = self.font_h2.render("PAUSED", True, COLORS["cream"])
        screen.blit(h, (card.centerx - h.get_width() // 2, card.top + 26))

        items = [
            ("resume", "RESUME GAME", COLORS["emerald"]),
            ("restart_mission", "RESTART MISSION" if has_mission else "START CHALLAH RUSH", COLORS["amber"]),
            ("free_roam", "FREE ROAM", COLORS["royal_blue"]),
            ("controls", "CONTROLS", (118, 148, 198)),
            ("toggle_sound", f"SOUND: {'ON' if sound_on else 'OFF'}", COLORS["emerald"] if sound_on else COLORS["crimson"]),
            ("main_menu", "MAIN MENU", COLORS["gold"]),
            ("quit", "QUIT", (164, 72, 72)),
        ]
        y = card.top + 78
        for bid, lbl, col in items:
            b = Button(bid, pygame.Rect(card.left + 38, y, card.width - 76, 44), lbl, col)
            self.buttons.append(b)
            self._draw_button(screen, b)
            y += 55

    # ------------------------------------------------------------------
    # MISSION RESULT OVERLAY
    # ------------------------------------------------------------------
    def draw_mission_result(self, screen: pygame.Surface, res: MissionResult) -> None:
        self.buttons = []
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((12, 18, 30, 160))
        screen.blit(ov, (0, 0))

        accent = COLORS["emerald"] if res.success else COLORS["amber"]
        card = pygame.Rect(SCREEN_WIDTH // 2 - 250, 150, 500, 400)
        self._draw_panel(screen, card, accent, alpha=242, radius=18)

        tag = self.font_hud_sm.render(res.title.upper(), True, accent)
        screen.blit(tag, (card.centerx - tag.get_width() // 2, card.top + 28))

        hd = self.font_h2.render(res.headline, True, COLORS["gold_bright"] if res.success else COLORS["cream"])
        screen.blit(hd, (card.centerx - hd.get_width() // 2, card.top + 54))

        # Word-wrap summary neatly
        words = res.summary.split()
        lines: List[str] = []
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if self.font_body.size(test)[0] <= card.width - 72:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        ly = card.top + 108
        for line in lines:
            ls = self.font_body.render(line, True, COLORS["cream"])
            screen.blit(ls, (card.centerx - ls.get_width() // 2, ly))
            ly += 24

        if res.success:
            box = pygame.Rect(card.left + 64, ly + 12, card.width - 128, 102)
            pygame.draw.rect(screen, (30, 40, 62), box, border_radius=10)
            pygame.draw.rect(screen, accent, box, 2, border_radius=10)
            rows = [
                ("Mission Reward", f"+{res.base_reward}"),
                ("Time Bonus", f"+{res.time_bonus}"),
            ]
            if res.extra_label:
                rows.append((res.extra_label, f"+{res.extra_bonus}"))
            ry = box.top + 12
            for k, v in rows:
                screen.blit(self.font_hud_sm.render(k, True, COLORS["text_muted"]), (box.left + 18, ry))
                vs = self.font_hud.render(v, True, COLORS["gold_bright"])
                screen.blit(vs, (box.right - vs.get_width() - 18, ry - 2))
                ry += 24
            tot = self.font_hud.render(f"Total: +{res.total_reward} Shkoyach!", True, COLORS["emerald"])
            screen.blit(tot, (box.centerx - tot.get_width() // 2, box.bottom - 24))

        bw = 190
        self.buttons.append(Button("result_retry", pygame.Rect(card.left + 44, card.bottom - 76, bw, 46), "REPLAY MISSION", accent))
        self.buttons.append(Button("result_continue", pygame.Rect(card.right - 44 - bw, card.bottom - 76, bw, 46), "CONTINUE", COLORS["gold"]))
        for b in self.buttons:
            self._draw_button(screen, b)

    def _draw_controls_card(self, screen: pygame.Surface, rect: pygame.Rect) -> None:
        self._draw_panel(screen, rect, COLORS["gold"], alpha=240, radius=16)
        h = self.font_h2.render("CONTROLS & TIPS", True, COLORS["gold_bright"])
        screen.blit(h, (rect.centerx - h.get_width() // 2, rect.top + 22))
        entries = [
            ("W A S D  /  Arrows", "Walk (on foot)  •  Drive & Steer (in vehicle)"),
            ("E  or  F  or  Enter", "Enter / Exit nearest vehicle"),
            ("H", "Friendly Horn (pedestrians step aside, friends wave!)"),
            ("Space", "Handbrake (driving)  •  Polite Jog (on foot)"),
            ("1 / 2 / 3", "Quick-start Challah Rush / Minyan Run / Gemach"),
            ("P  or  Esc", "Pause menu & mission options"),
            ("M", "Toggle procedural sound & gentle melody"),
            ("Tip: Red-White Curbs", "Parking there or speeding raises the Shailah Meter!"),
            ("Tip: Gemach Chairs", "Slow down for speed bumps & turns so chairs stay on!"),
        ]
        y = rect.top + 74
        for key, desc in entries:
            ks = self.font_hud_sm.render(key, True, COLORS["gold"])
            ds = self.font_body.render(desc, True, COLORS["cream"])
            pygame.draw.rect(screen, (36, 48, 72), (rect.left + 28, y - 3, 178, 28), border_radius=6)
            screen.blit(ks, (rect.left + 38, y + 3))
            screen.blit(ds, (rect.left + 222, y + 1))
            y += 42
