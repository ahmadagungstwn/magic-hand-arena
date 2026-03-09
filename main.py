from __future__ import annotations

import time
from math import sin

import cv2

import config
from core.audio import AudioManager
from core.camera import CameraModule
from core.game_state import GameMode, GameState
from core.gestures import GestureRecognizer
from core.renderer import (
    VisualFX,
    add_vignette,
    draw_enemy_projectile,
    draw_energy_trail,
    draw_glow_circle,
    draw_hand_debug,
)
from gameplay.collision import circles_collide
from gameplay.player import PlayerController, PlayerUpdateResult
from gameplay.target import Target
from gameplay.wave_manager import WaveManager
from ui.hud import draw_hud
from ui.menus import draw_game_over, draw_pause, draw_splash, draw_start_menu
from ui.overlays import draw_target_hint, draw_tutorial


def target_color(target: Target) -> tuple[int, int, int]:
    color_map = {
        "basic": (250, 220, 80),
        "fast": (110, 240, 255),
        "armored": (255, 130, 60),
        "decoy": (80, 80, 240),
        "boss": (255, 80, 220),
    }
    base = color_map.get(target.type_name, config.COLOR_CYAN)
    flash = target.hit_flash
    return (
        min(255, int(base[0] + 70 * flash)),
        min(255, int(base[1] + 70 * flash)),
        min(255, int(base[2] + 70 * flash)),
    )


def draw_targets(frame: cv2.typing.MatLike, targets: list[Target]) -> None:
    for t in targets:
        color = target_color(t)
        draw_glow_circle(frame, (t.x, t.y), int(t.radius), color, glow_strength=0.8)
        if t.is_decoy:
            cv2.line(
                frame,
                (int(t.x - t.radius * 0.5), int(t.y - t.radius * 0.5)),
                (int(t.x + t.radius * 0.5), int(t.y + t.radius * 0.5)),
                config.COLOR_RED,
                2,
                cv2.LINE_AA,
            )
            cv2.line(
                frame,
                (int(t.x - t.radius * 0.5), int(t.y + t.radius * 0.5)),
                (int(t.x + t.radius * 0.5), int(t.y - t.radius * 0.5)),
                config.COLOR_RED,
                2,
                cv2.LINE_AA,
            )
        if t.health > 1.0:
            bar_w = int(t.radius * 1.6)
            bar_x = int(t.x - bar_w // 2)
            bar_y = int(t.y - t.radius - 12)
            hp_ratio = max(0.0, min(1.0, t.health / (6.0 if t.type_name == "boss" else 3.0)))
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 6), (30, 30, 30), -1)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_w * hp_ratio), bar_y + 6), (80, 210, 120), -1)


def draw_player(frame: cv2.typing.MatLike, player: PlayerController) -> None:
    orb = player.orb
    charge_color = (
        int(70 + 140 * orb.charge),
        int(120 + 120 * orb.charge),
        int(255),
    )
    orb_radius = int(9 + 16 * orb.charge)
    draw_glow_circle(frame, (orb.x, orb.y), orb_radius, charge_color, glow_strength=0.8 + orb.charge)

    for proj in orb.projectiles:
        draw_energy_trail(frame, proj.trail, (255, 235, 130))
        draw_glow_circle(frame, (proj.x, proj.y), int(proj.radius), config.COLOR_GOLD, glow_strength=0.9)

    shield = player.shield
    if shield.active:
        pulse_radius = int(shield.radius + 6.0 * sin(shield.pulse))
        draw_glow_circle(
            frame,
            (shield.x, shield.y),
            pulse_radius,
            (255, 180, 80),
            glow_strength=0.65,
            thickness=2,
        )


def resolve_projectile_hits(
    player: PlayerController,
    wave: WaveManager,
    state: GameState,
    fx: VisualFX,
    audio: AudioManager,
    now: float,
) -> None:
    for proj in list(player.orb.projectiles):
        if not proj.alive:
            continue
        for target in list(wave.targets):
            if not target.alive:
                continue
            if circles_collide((proj.x, proj.y), proj.radius, (target.x, target.y), target.radius):
                proj.alive = False
                destroyed = target.apply_damage(proj.power)
                if destroyed:
                    wave.register_destroyed_target()
                    if target.is_decoy:
                        state.register_decoy_hit()
                        fx.spawn_burst(target.x, target.y, config.COLOR_RED, count=18)
                    else:
                        is_fast = proj.speed >= config.PROJECTILE_BASE_SPEED * 1.3
                        state.register_hit(target.reward, now, fast=is_fast)
                        fx.spawn_burst(target.x, target.y, config.COLOR_CYAN, count=20)
                    fx.spawn_impact(target.x, target.y, config.COLOR_GOLD, radius=22)
                    audio.play("hit")
                else:
                    fx.spawn_burst(target.x, target.y, config.COLOR_BLUE, count=8, speed=120.0)
                break

    player.orb.projectiles = [p for p in player.orb.projectiles if p.alive]
    wave.targets = [t for t in wave.targets if t.alive]


def resolve_enemy_hits(
    player: PlayerController,
    wave: WaveManager,
    state: GameState,
    fx: VisualFX,
) -> None:
    for bolt in wave.enemy_bolts:
        if not bolt.alive:
            continue
        if player.shield.active and circles_collide(
            bolt.pos,
            bolt.radius,
            (player.shield.x, player.shield.y),
            player.shield.radius,
        ):
            bolt.alive = False
            fx.spawn_burst(bolt.x, bolt.y, config.COLOR_CYAN, count=8, speed=90.0)
            continue

        if circles_collide(bolt.pos, bolt.radius, player.aim, 24):
            bolt.alive = False
            state.health = max(0, state.health - 8)
            state.combo = 0
            fx.spawn_impact(player.aim[0], player.aim[1], config.COLOR_RED, radius=30)
    wave.enemy_bolts = [b for b in wave.enemy_bolts if b.alive]


def start_new_run(state: GameState, wave: WaveManager, player: PlayerController, now: float, w: int, h: int) -> None:
    state.start_run(now)
    wave.start_wave(1)
    player.reset(w, h)


def main() -> int:
    camera = CameraModule()
    if not camera.start():
        print("Failed to open webcam. Check camera permissions and device index.")
        return 1

    tracker = None
    try:
        frame = camera.read()
        if frame is None:
            print("Failed to read initial frame from camera.")
            return 1
        h, w = frame.shape[:2]

        try:
            from core.tracker import HandTracker

            tracker = HandTracker()
        except Exception as exc:
            print(f"Failed to initialize MediaPipe Hands: {exc}")
            return 1

        recognizer = GestureRecognizer(frame_size=(w, h))
        state = GameState()
        state.load_high_score()
        wave = WaveManager()
        player = PlayerController(width=w, height=h)
        audio = AudioManager()
        fx = VisualFX()

        cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(config.WINDOW_NAME, w, h)

        start_ts = time.perf_counter()
        splash_until = start_ts + config.SPLASH_DURATION
        last_time = start_ts
        fps = 0.0
        player_result = PlayerUpdateResult(
            gesture_label="NO HAND",
            projectile=None,
            swipe_direction=None,
            shield_activated=False,
            pinch_active=False,
        )

        while True:
            frame = camera.read()
            if frame is None:
                break
            now = time.perf_counter()
            dt = min(0.05, max(1e-4, now - last_time))
            last_time = now
            fps = config.FPS_SMOOTHING * fps + (1.0 - config.FPS_SMOOTHING) * (1.0 / dt)

            hands = tracker.process(frame)
            gesture_info, gesture_events, _ = recognizer.update(hands, dt, now)

            if state.mode == GameMode.SPLASH and now >= splash_until:
                state.mode = GameMode.START_MENU

            if state.mode == GameMode.PLAYING:
                player_result = player.update(
                    hands,
                    gesture_info,
                    gesture_events,
                    dt,
                    w,
                    h,
                    allow_actions=True,
                )
                if player_result.projectile is not None:
                    state.register_shot()
                    audio.play("throw")

                if player_result.swipe_direction:
                    swipe_hits = wave.apply_swipe_attack(player.aim, player_result.swipe_direction)
                    if swipe_hits:
                        for t in swipe_hits:
                            wave.register_destroyed_target()
                            if t.is_decoy:
                                state.register_decoy_hit()
                            else:
                                state.register_hit(max(8, t.reward // 2), now)
                            fx.spawn_impact(t.x, t.y, config.COLOR_PURPLE, radius=26)
                        audio.play("combo")
                    else:
                        state.register_miss()
                        wave.register_miss()

                if player_result.shield_activated:
                    fx.spawn_burst(player.aim[0], player.aim[1], config.COLOR_CYAN, count=24)
                    audio.play("shield")

                wave.update(dt, w, h, player.aim)
                resolve_projectile_hits(player, wave, state, fx, audio, now)
                resolve_enemy_hits(player, wave, state, fx)

                expired = player.orb.consume_expired_count()
                for _ in range(expired):
                    state.register_miss()
                    wave.register_miss()

                if wave.is_wave_complete():
                    state.on_wave_clear(perfect=wave.perfect_wave())
                    wave.start_wave(state.wave)
                    fx.spawn_burst(w * 0.5, h * 0.5, config.COLOR_GOLD, count=30)
                    audio.play("spawn")

                prev_mode = state.mode
                state.update_playing(dt, now)
                if prev_mode != GameMode.GAME_OVER and state.mode == GameMode.GAME_OVER:
                    audio.play("game_over")
            else:
                player_result = player.update(
                    hands,
                    gesture_info,
                    gesture_events,
                    dt=0.0,
                    width=w,
                    height=h,
                    allow_actions=False,
                )

            fx.update(dt if state.mode == GameMode.PLAYING else 0.0)
            shake_x, shake_y = fx.shake_offset()

            draw_targets(frame, wave.targets)
            for bolt in wave.enemy_bolts:
                draw_enemy_projectile(frame, {"pos": bolt.pos, "radius": bolt.radius})
            draw_player(frame, player)
            fx.draw(frame)
            draw_hand_debug(frame, hands)
            add_vignette(frame, strength=0.28)

            if state.mode in {GameMode.PLAYING, GameMode.PAUSED, GameMode.GAME_OVER}:
                draw_hud(
                    frame,
                    state,
                    player_result.gesture_label,
                    player.orb.charge,
                    player.shield.active,
                    player.shield.cooldown_left,
                    fps,
                )

            if state.mode == GameMode.SPLASH:
                draw_splash(frame)
            elif state.mode == GameMode.START_MENU:
                draw_start_menu(frame, state)
            elif state.mode == GameMode.PAUSED:
                draw_pause(frame)
            elif state.mode == GameMode.GAME_OVER:
                draw_game_over(frame, state)

            if state.mode == GameMode.PLAYING and now < state.tutorial_until:
                draw_tutorial(frame, state.tutorial_until - now)
            if state.mode == GameMode.PLAYING and not hands:
                draw_target_hint(frame, "Show your hand to camera")

            if shake_x or shake_y:
                M = cv2.getRotationMatrix2D((w // 2, h // 2), 0, 1.0)
                M[:, 2] += [shake_x, shake_y]
                frame = cv2.warpAffine(frame, M, (w, h))

            cv2.imshow(config.WINDOW_NAME, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == 27:
                break
            if key == ord("p") and state.mode in {GameMode.PLAYING, GameMode.PAUSED}:
                state.toggle_pause()
            if key == ord("s") and state.mode == GameMode.START_MENU:
                start_new_run(state, wave, player, now, w, h)
                audio.play("spawn")
            if key == ord("r") and state.mode == GameMode.GAME_OVER:
                start_new_run(state, wave, player, now, w, h)
                audio.play("spawn")

            pinch_start = any(e.name == "pinch" and e.phase == "start" for e in gesture_events)
            if pinch_start and state.mode == GameMode.START_MENU:
                start_new_run(state, wave, player, now, w, h)
                audio.play("spawn")
            elif pinch_start and state.mode == GameMode.GAME_OVER:
                start_new_run(state, wave, player, now, w, h)
                audio.play("spawn")

    finally:
        if tracker is not None:
            tracker.close()
        camera.release()
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
