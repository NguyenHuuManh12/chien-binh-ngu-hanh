import os
import sys
import pygame
import art
import asset_loader
from config import *
from story import CHAPTERS, DemonKing, H_, MASTERS
from player import Player
from enemies import Enemy, Shooter, Boss
from combat import Combat
from elements import ElementController, KeyboardInput
from gesture import GestureInput
from ui import UI
from menu import Menu, Buttons, save_progress
import scene
import sound
import wilds
import world
from menu import is_fullscreen


class Game(scene.AltarScene, world.WorldMixin, wilds.StageMixin):
    def __init__(self, ctrl):
        self.c, self.player = ctrl, Player()
        self.combat = Combat(self.player)
        self.ft, self.hold, self.pick, self.block, self.stones = 99, 0, None, None, 0
        self.world_init()
        self.load(0)

    def load(self, i):
        """0-4: vương quốc Hỏa, Tinh Linh, Nhân Ngư, Golem, Cổ Khí; 5-8: chặng khai phá;
        9: Lãnh Địa, 10: Lâu Đài (2 Tinh Anh), 11: Phòng Ma Vương."""
        self.i, self.stones, self.dark_in = i, len(self.mastered), False
        self.player.refill()
        self.player.shield = 0
        self.c.reset_seq()
        if i >= 5:
            self.enter_stage(i)
        elif i == 0 and not self.seen_intro:                # lần đầu: vòng xoáy triệu hồi
            self.c.unlocked, self.c.selected, self.c.previous = set(), False, None
            self.combat.reset()
            self.combat.backdrop = self.combat.foreground = None
            self.enter("summon")
        else:
            self.enter_zone(i, scene.GATE - V(90, 0) if (i == 0 and self.seen_intro) else None)
        self.sync_gear()

    def sync_gear(self):
        self.player.equip("stone", {"name": f"Thạch x{self.stones}", "color": (120, 240, 255)} if self.stones else None)

    def talk(self, lines, then):
        self.state, self.lines, self.then = "talk", list(lines), then
        self.shown = self.hold = 0
        self.armed = False

    def advance(self):
        stop_blip = getattr(sound, "stop_blip", None) or getattr(sound, "stop_talk", None)
        if callable(stop_blip):
            stop_blip()
        self.lines.pop(0)
        self.shown = 0
        if not self.lines:
            self.then()

    def finish(self):
        self.state, self.formation = "win", False

    def update(self, dt, gesture):
        self.c.tick()
        skill = self.c.consume_skill()
        self.t += dt
        self.ft += dt
        if self.state == "summon":
            self.scene_update(dt, gesture)
        elif self.state == "talk":
            before = int(self.shown) // 3
            self.shown += dt * 45
            if int(self.shown) // 3 != before:
                sound.sfx("blip")                   # tiếng thoại gõ chữ
            if gesture.confirmed != EARTH:
                self.armed, self.hold = True, 0
            elif self.armed:                       # xòe tay 1 giây để qua thoại
                self.hold += dt
                if self.hold >= 1:
                    self.armed = False
                    self.advance()
        elif self.state == "map":
            self.map_update(dt, gesture)
        elif self.state == "fade":                 # qua cổng: tối dần rồi sang khu vực kế
            self.fade_t += dt
            if self.fade_t >= 0.5:
                target, spawn = self.fade_to
                self.fade_to = None
                (self.enter_zone if target <= 4 else self.enter_stage)(target, spawn)
                self.dark_in = True
        elif self.state == "fx":
            self.fx_t += dt
            if self.fx_t >= 2.4:
                self.state = "hub"
                if len(self.mastered) == 5 and not self.formation:
                    self.combat.msg, self.combat.msg_t = "Đủ Ngũ Hành! Quay về Vương Quốc Hỏa gặp Hiền giả", 5
        elif self.state == "hub":
            self.player.update(dt, self.combat.solids, gesture.move_vec)
            if skill and self.c.selected:
                self.combat.skill(self.c.current, skill)
            if self.c.attacking:
                self.combat.attack(self.c.current)
            self.combat.update(dt)
            if self.player.hp <= 0:
                self.state = "lose"
            else:
                self.world_tick(dt)

    def stage_cheat(self):
        """Test: hoàn thành chặng hiện tại, bấm lần nữa để đi tiếp qua cổng đông."""
        st, S = self.stage, wilds.STAGES[self.i]
        if not st["done"]:
            self.combat.enemies = [e for e in self.combat.enemies if e.passive]
            self.combat.bullets.clear()
            st["spawned"], st["wave"], st["delay"] = True, len(S["waves"]), 0
        elif S["east"] is not None:
            self.go(S["east"], wilds.SPAWN)

    def dev_ready(self):
        """Test: đủ 5 nguyên tố, Trận Pháp đã mở, đứng cạnh Tế Đàn ở Vương Quốc Hỏa."""
        self.master_all()
        self.formation = True
        self.enter_zone(0, V(scene.ALTAR.x + 120, 380))

    def key(self, k):
        if self.scene_key(k):
            return
        if self.state == "talk" and k in (pygame.K_RETURN, pygame.K_SPACE):
            self.advance()
        elif k == pygame.K_r:
            self.load(0 if self.state == "win" else self.i)
        elif k == pygame.K_h:
            self.player.refill()
        elif k == pygame.K_i:
            self.player.god = not self.player.god
        elif k == pygame.K_b:
            self.load(9)                           # test: tới thẳng Lãnh Địa Ma Vương
        elif k == pygame.K_j:
            self.dev_ready()                       # test: đủ 5 nguyên tố + Trận Pháp đã mở
        elif k == pygame.K_l:
            self.master_all()                      # test: mở khóa đủ 5 nguyên tố
        elif k == pygame.K_t and self.state == "hub":
            self.open_map()                        # test: dịch chuyển nhanh tới bất kỳ chặng nào
        elif k == pygame.K_e and self.state == "hub":
            self.interact()
        elif k == pygame.K_n:                      # test: hoàn thành nhiệm vụ / chặng, bấm tiếp để đi tiếp
            if self.state == "talk":
                self.advance()
            elif self.state == "hub":
                self.stage_cheat() if self.i >= 5 else self.quest_cheat()


def music_context(game, in_menu):
    """Nhạc + sắc thái SFX theo ngữ cảnh: menu / vương quốc / chặng khai phá / Lãnh địa Ma Vương (âm u)."""
    if in_menu:
        return "menu", "fire"
    zone = game.fade_to[0] if game.state == "fade" and game.fade_to else game.i     # nhạc đổi ngay khi bắt đầu qua cổng
    track = "menu" if game.state == "win" else sound.track_for(zone)
    if zone == 0 and game.formation:                                                # Trận Pháp đã mở: âm u ngay
        track = "demon0"
    return track, sound.flavor_for(zone)


def dialogue(ui, speaker, msg):
    box = pygame.Rect(60, 450, W - 120, 200)
    pygame.draw.rect(ui.s, (16, 14, 28), box)
    pygame.draw.rect(ui.s, (230, 200, 120), box, 5)
    masters = {m["name"]: COLORS[world.ZONE_EL[i]] for i, m in MASTERS.items()}
    sprite, color = ("hero", (70, 110, 200)) if speaker == H_ else \
        ("demon", (190, 40, 60)) if speaker == "Ma Vương" else \
        ("master", masters[speaker]) if speaker in masters else ("sage", (110, 90, 170))
    art.draw(ui.s, sprite, (150, 550), color, 14)
    ui.text(speaker, (230, 468), (255, 220, 120), True)
    line, y = "", 520
    for word in msg.split() + [None]:
        if word is None or ui.font.size(line + word)[0] > 660:
            ui.text(line, (230, y))
            line, y = "", y + 28
        if word:
            line += word + " "
    ui.text("Enter / Space / xòe tay 1 giây ▶", (630, 618), (150, 150, 170))


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    flags = pygame.SCALED | (0 if "--windowed" in sys.argv else pygame.FULLSCREEN)   # SCALED: tự co giãn giữ tỉ lệ, viền đen nếu lệch
    try:
        screen = pygame.display.set_mode((W + PANEL_W, H), flags)
    except pygame.error:
        screen = pygame.display.set_mode((W + PANEL_W, H))
    sound.init()
    asset_loader.init("--no-assets" not in sys.argv)   # nạp PNG pixel-art; thiếu file -> tự vẽ thủ công
    pygame.display.set_caption("Chiến Binh Ngũ Hành: Kẻ Được Triệu Hồi")
    clock, ui, ctrl = pygame.time.Clock(), UI(screen), ElementController()

    def toggle_screen():
        nonlocal screen
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass
        screen = ui.s = pygame.display.get_surface() or screen
    game = Game(ctrl)
    gesture = GestureInput(ctrl, "--no-cam" not in sys.argv)
    keyboard = KeyboardInput(ctrl)
    menu, overlay, mapbtn = Menu(ui), Buttons(), Buttons()
    mapbtn.width, mapbtn.step, mapbtn.h = 500, 32, 28
    in_menu, paused, running, page = True, False, True, "main"

    def overlay_items():
        if game.state == "lose":
            return [("Thử lại chương", "retry"), ("Về Menu", "menu")]
        if game.state == "win":
            return [("Chơi lại từ đầu", "new"), ("Về Menu", "menu")]
        if not paused:
            return []
        if page == "settings":
            return [("Điều khiển: " + ("Cử chỉ + phím" if gesture.worker else "Chỉ phím"), "cam"),
                    ("Lật gương camera: " + ("Bật" if gesture.mirror else "Tắt"), "mirror"),
                    ("Màn hình: " + ("Toàn màn hình" if is_fullscreen() else "Cửa sổ"), "display"),
                    ("Âm thanh: " + ("Bật" if sound.enabled else "Tắt"), "sound"),
                    ("Quay lại", "back")]
        return [("Tiếp tục", "resume"), ("Cài đặt", "settings"), ("Chơi lại chương", "retry"),
                ("Chọn chương", "chapters"), ("Về Menu chính", "menu"), ("Thoát", "quit")]

    def overlay_top():
        return (250 if page == "settings" else 230) if paused else 300

    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        if in_menu:
            ctrl.unlocked = set(range(5))          # cho tập thử cả 5 thủ ấn
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                toggle_screen()                    # F11: toàn màn hình <-> cửa sổ
                continue
            gesture.handle(event)                  # G, M
            if in_menu:
                action = menu.handle(event, gesture)
                if not action:
                    continue
                kind, value = action
                if kind == "quit":
                    running = False
                elif kind == "gesture":
                    gesture.stop() if gesture.worker else gesture.start()
                elif kind == "display":
                    toggle_screen()
                elif kind == "sound":
                    sound.toggle()
                else:
                    if kind == "new":
                        game.new_game()
                    game.load(value)
                    in_menu, paused = False, False
                continue
            if not paused and game.state != "map":
                keyboard.handle(event)
            if game.state == "map" and not paused:       # bản đồ du hành
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_t):
                    game.close_map()
                elif event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_5:
                    game.travel(world.EL_ZONE[KEY_ORDER[event.key - pygame.K_1]])
                else:
                    target = mapbtn.handle(event, game.map_items(), 190)
                    if target is not None:
                        game.travel(target)
                continue
            ended = game.state in ("lose", "win")
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_p, pygame.K_ESCAPE) and not ended:
                    if paused and page == "settings" and event.key == pygame.K_ESCAPE:
                        page = "main"                  # ESC trong Cài đặt: quay lại bảng Tạm dừng
                    else:
                        paused, page = not paused, "main"
                    overlay.index = 0
                    continue
                if not paused:
                    game.key(event.key)
            items = overlay_items()
            action = overlay.handle(event, items, overlay_top()) if items else None
            if action == "menu":
                in_menu, paused = True, False
                menu.open()
            elif action == "chapters":
                in_menu, paused = True, False
                menu.open("chapters")
            elif action == "quit":
                running = False
            elif action == "settings":
                page, overlay.index = "settings", 0
            elif action == "back":
                page, overlay.index = "main", 0
            elif action == "cam":
                gesture.toggle_camera()
            elif action == "mirror":
                gesture.toggle_mirror()
            elif action == "display":
                toggle_screen()
            elif action == "sound":
                sound.toggle()
            elif action in ("retry", "new"):
                game.load(game.i if action == "retry" else 0)
                paused = False
            elif action == "resume":
                paused = False
        keyboard.poll()
        gesture.poll()
        track, flavor = music_context(game, in_menu)
        sound.music(track)
        sound.set_flavor(flavor)

        if in_menu:
            ctrl.consume_skill()
            menu.draw(gesture)
        else:
            if paused:
                ctrl.consume_skill()
            else:
                game.update(dt, gesture)
            title = f"Ch.{game.i} {CHAPTERS[game.i][0]} | Đã học {len(game.mastered)}/5"
            banner = None
            if game.state == "awaken":
                banner = f"Thức tỉnh {NAMES[game.learn]}: làm thủ ấn 1 giây (hoặc phím {KEY_ORDER.index(game.learn) + 1})"
            if game.state == "summon":
                scene.draw(ui, game)
            else:
                ui.draw(game.player, game.combat, ctrl, title, banner)
                if game.dark_in:                           # vừa qua cổng: sáng dần từ màn đen
                    veil = pygame.Surface((W, H))
                    veil.set_alpha(int(255 * max(0, 1 - game.ft / 0.5)))
                    screen.blit(veil, (0, 0))
                else:
                    scene.flash(screen, 1 - game.ft / 0.7)
            if game.state == "stone":
                c = ARENA.center
                pygame.draw.polygon(screen, (120, 240, 255), [(c[0], c[1] - 20), (c[0] + 13, c[1]), (c[0], c[1] + 20), (c[0] - 13, c[1])])
                ui.text("Đến nhặt Linh thạch", (c[0], c[1] + 40), center=True)
            if game.state == "talk":
                speaker, msg = game.lines[0]
                dialogue(ui, speaker, msg[:int(game.shown)])
            if game.state == "fx":
                world.draw_fx(ui, game)
            if game.state == "map":
                world.draw_map(ui, game, mapbtn)
            if game.state == "fade":
                veil = pygame.Surface((W, H))
                veil.set_alpha(int(255 * min(1, game.fade_t / 0.5)))
                screen.blit(veil, (0, 0))
            items = overlay_items()
            if items:
                pygame.draw.rect(screen, (10, 8, 20), (250, 150, 500, 410) if paused else (250, 200, 500, 260))
                head = {"lose": "Bạn đã gục ngã", "win": "HOÀN THÀNH!"}.get(game.state)
                head = head or ("Cài đặt" if page == "settings" else "Tạm dừng")
                ui.text(head, (W // 2, 190 if paused else 250), (255, 220, 120), True, True)
                if paused and page == "settings":
                    status = gesture.worker.status if gesture.worker else "Camera đang tắt"
                    ui.text(status if status.startswith("Camera") else "Camera: " + status, (W // 2, 222), center=True)
                overlay.draw(ui, items, overlay_top())
        ui.draw_camera(gesture, game.player)
        pygame.display.flip()
    gesture.stop()
    pygame.quit()


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)      # thoát thẳng: tránh lỗi abort của thư viện camera/MediaPipe khi đóng
