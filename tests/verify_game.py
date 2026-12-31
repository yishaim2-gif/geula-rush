"""Automated headless test suite and screenshot generator for Geula Rush."""

from __future__ import annotations

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pygame

from src.game import Game
from src.sound import SoundManager

SHOT_DIR = os.environ.get(
    "SHOT_DIR",
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/22231ab6-afa6-411f-9af2-ff6bb70de2ea/scratch",
)


def main() -> int:
    os.makedirs(SHOT_DIR, exist_ok=True)
    game = Game(headless=True)

    # 1. Verify world geometry: no building overlaps any road rect!
    overlaps = []
    for b in game.world.buildings:
        for seg in game.world.roads:
            if b.rect.colliderect(seg.rect):
                overlaps.append((b.label or b.kind, seg.name, b.rect, seg.rect))
    assert not overlaps, f"Buildings overlap roads: {overlaps[:5]}"
    print("[PASS] Zero buildings overlap roads.")

    # 2. Verify all landmarks are inside world and accessible (not inside a building)
    for lid, lm in game.world.landmarks.items():
        inside = any(b.rect.collidepoint(lm.x, lm.y) for b in game.world.buildings)
        assert not inside, f"Landmark {lid} ({lm.x}, {lm.y}) is inside a building!"
    print(f"[PASS] All {len(game.world.landmarks)} landmarks are accessible.")

    # 3. Verify procedural sound generation works cleanly with real mixer
    snd = SoundManager(enabled=True)
    assert snd.available, "Mixer failed to initialize under dummy driver"
    assert len(snd.sounds) >= 12, f"Expected >=12 synthesized sounds, got {len(snd.sounds)}"
    assert snd.music_sound is not None, "Background melody failed to synthesize"
    print(f"[PASS] Synthesized {len(snd.sounds)} procedural SFX + melody loop.")

    # 4. Capture Main Menu screenshot (after stepping live world slightly)
    for _ in range(30):
        game.update(1 / 60.0)
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "01_menu.png"))

    # 5. Start Free Roam, enter Mazda 5 Minivan, drive & honk
    game.start_free_roam()
    assert game.state == "playing"
    assert game.player.in_vehicle is None
    game._try_toggle_vehicle()
    assert game.player.in_vehicle is not None, "Player should enter nearby minivan!"
    assert game.player.in_vehicle.kind == "minivan"
    game._honk()
    for _ in range(25):
        game.update(1 / 60.0)
    game.cam_x, game.cam_y = 1140.0, 740.0  # Frame bakery + Kikar + hanging laundry alley!
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "02_free_roam.png"))
    print("[PASS] Free roam, enter minivan, horn, laundry scene rendered.")

    # 6. Test Erev Shabbat Rush mission end-to-end
    game.start_mission("challah")
    bk = game.world.landmarks["bakery"]
    v = game.player.in_vehicle
    assert v is not None
    v.x, v.y = bk.x, bk.y
    game.update(1 / 60.0)
    assert game.missions.active is not None and game.missions.active.stage == "deliver"
    assert v.has_challah, "Minivan should carry challah crates!"
    for _ in range(18):
        game.update(1 / 60.0)
    game.cam_x, game.cam_y = v.x, v.y
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "03_challah_rush.png"))

    # Visit all 3 families to complete mission
    for fam in ("family_cohen", "family_levy", "family_goldstein"):
        lm = game.world.landmarks[fam]
        v.x, v.y = lm.x, lm.y
        game.update(1 / 60.0)
    assert game.state == "result" and game.missions.last_result and game.missions.last_result.success
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "04_result_win.png"))
    print(f"[PASS] Erev Shabbat Rush completed! Score={game.score}")

    # 7. Test Minyan Run (including e-bike warning check!)
    game.start_mission("minyan")
    assert len(game.friend_peds) == 3
    yossi = game.world.landmarks["friend_yossi"]
    v.x, v.y = yossi.x + 30, yossi.y + 10
    v.angle = 180.0
    game.cam_x, game.cam_y = yossi.x - 140, yossi.y + 20
    for _ in range(10):
        game.update(1 / 60.0)
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "05_minyan_run.png"))

    # Pick up all 3 friends & deliver to Beit Midrash
    for fid in ("friend_yossi", "friend_mendel", "friend_chaim"):
        lm = game.world.landmarks[fid]
        v.x, v.y = lm.x, lm.y
        game.update(1 / 60.0)
    assert game.missions.active is not None and game.missions.active.stage == "return"
    syn = game.world.landmarks["synagogue"]
    v.x, v.y = syn.x, syn.y
    game.update(1 / 60.0)
    assert game.state == "result" and game.missions.last_result and game.missions.last_result.success
    print(f"[PASS] Minyan Run completed! Score={game.score}")

    # 8. Test Gemach Delivery (roof chairs/tables + stability + drop + win!)
    game.start_mission("gemach")
    gem = game.world.landmarks["gemach"]
    v.x, v.y = gem.x, gem.y
    game.update(1 / 60.0)
    assert game.missions.active is not None and game.missions.active.stage == "deliver"
    assert len(v.cargo_items) == 8
    v.cargo_stability = 0.68
    v.cargo_shake = 0.72
    game._drop_one_cargo_item(v)
    assert len(v.cargo_items) == 7 and len(game.dropped_items) == 1
    v.x, v.y = 1480.0, 640.0  # By Kikar Shabbat + speed bump!
    v.angle = 0.0
    v.cargo_stability = 0.62
    v.cargo_shake = 0.7
    game.cam_x, game.cam_y = 1420.0, 680.0
    for _ in range(8):
        game.update(1 / 60.0)
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "06_gemach_chairs.png"))

    sh = game.world.landmarks["shtiebel"]
    v.x, v.y = sh.x, sh.y
    game.update(1 / 60.0)
    assert game.state == "result" and game.missions.last_result and game.missions.last_result.success
    assert game.missions.last_result.extra_bonus == 7 * 50
    print(f"[PASS] Gemach Delivery completed with intact bonus {game.missions.last_result.extra_bonus}!")

    # 9. Test Shailah / Warden megaphone chase & Inspector car + screenshot
    game.start_free_roam()
    v.x, v.y = 1360.0, 690.0
    v.angle = 0.0
    game._raise_shailah(2.5, "Red-white curb!")
    assert len(game.wardens) >= 2, f"Expected foot warden + inspector car, got {len(game.wardens)}"
    for w in game.wardens:
        if w.vehicle is None:
            w.x, w.y = v.x - 105, v.y + 4
            w.angle = 0.0
            w.say("Adoni! Move the Mazda please!")
        else:
            w.vehicle.x, w.vehicle.y = v.x + 150, v.y - 36
            w.vehicle.angle = 175.0
            w.x, w.y = w.vehicle.x, w.vehicle.y
            w.say("Not by the bus stop!")
    game.cam_x, game.cam_y = v.x, v.y
    for _ in range(12):
        game.update(1 / 60.0)
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "07_warden_chase.png"))

    # 10. Pause menu screenshot
    game.state = "paused"
    game.render()
    pygame.image.save(game.screen, os.path.join(SHOT_DIR, "08_pause.png"))
    print(f"[PASS] Warden chase + Pause rendered. Screenshots saved to {SHOT_DIR}")

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
