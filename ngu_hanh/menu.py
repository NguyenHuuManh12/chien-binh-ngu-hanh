"""Menu chính, chọn chương, hướng dẫn, nút bấm cho màn tạm dừng/kết thúc."""
import json
import math
import random
from pathlib import Path
import pygame
import sound
from config import *
from story import CHAPTERS

SAVE = Path(__file__).with_name("save.json")
GOLD = (255, 220, 120)


def _state():
    try:
        return json.loads(SAVE.read_text())
    except Exception:
        return {}


def load_mastered():
    return {int(x) for x in _state().get("mastered", []) if 0 <= int(x) < 5}


def load_cleared():
    return {int(x) for x in _state().get("cleared", []) if 5 <= int(x) <= 8}


def save_state(mastered, cleared):
    try:
        SAVE.write_text(json.dumps({"mastered": sorted(mastered), "cleared": sorted(cleared)}))
    except OSError as e:
        print("Không lưu được tiến trình:", e)


def save_mastered(mastered):
    save_state(mastered, load_cleared())


def load_progress():
    return len(load_mastered())


def save_progress(n, starter=None):
    if n == 0:
        save_state(set(), set())


def is_fullscreen():
    s = pygame.display.get_surface()
    return bool(s and s.get_flags() & pygame.FULLSCREEN)


class Buttons:
    """items: danh sách (nhãn, hành động). Chuột, mũi tên/W-S và Enter."""
    def __init__(self):
        self.index, self.width, self.step, self.h = 0, 400, 52, 42

    def rect(self, i, top):
        return pygame.Rect(W // 2 - self.width // 2, top + i * self.step, self.width, self.h)

    def handle(self, e, items, top):
        before = self.index
        action = self._handle(e, items, top)
        if action is not None:
            sound.sfx("click")
        elif self.index != before:
            sound.sfx("ui")
        return action

    def _handle(self, e, items, top):
        self.index %= len(items)
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(items)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(items)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return items[self.index][1]
        elif e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for i, (_, action) in enumerate(items):
                if self.rect(i, top).collidepoint(e.pos):
                    self.index = i
                    if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                        return action

    def draw(self, ui, items, top):
        for i, (label, _) in enumerate(items):
            r, on = self.rect(i, top), i == self.index % len(items)
            pygame.draw.rect(ui.s, (70, 52, 110) if on else (28, 24, 44), r)
            pygame.draw.rect(ui.s, GOLD if on else (110, 95, 150), r, 3)
            ui.text(label, r.center, GOLD if on else (225, 225, 235), center=True)


class Menu:
    def __init__(self, ui):
        self.ui, self.page, self.buttons = ui, "root", Buttons()
        self.title = pygame.font.SysFont("segoeui,arial,dejavusans", 52, bold=True)
        self.low = pygame.Surface((W // 4, H // 4))
        rng = random.Random(5)
        self.stars = [(rng.randrange(250), rng.randrange(120)) for _ in range(60)]

    def open(self, page="root"):
        self.page, self.buttons.index = page, 0
        self.buttons.step, self.buttons.h = {"chapters": (32, 28), "root": (44, 36)}.get(page, (52, 42))

    def items(self, gesture):
        back = ("Quay lại", ("page", "root"))
        if self.page == "chapters":
            return [(f"Chương {i}: {c[0]}", ("chapter", i)) for i, c in enumerate(CHAPTERS)] + [back]
        if self.page == "help":
            return [back]
        saved = load_progress()
        items = [(f"Tiếp tục (đã học {saved}/5)", ("chapter", 0))] if saved else []
        return items + [("Bắt đầu hành trình mới", ("new", 0)), ("Chọn chương", ("page", "chapters")),
                        ("Điều khiển: " + ("Cử chỉ + phím" if gesture.worker else "Chỉ phím"), ("gesture", 0)),
                        ("Màn hình: " + ("Toàn màn hình" if is_fullscreen() else "Cửa sổ"), ("display", 0)),
                        ("Âm thanh: " + ("Bật" if sound.enabled else "Tắt"), ("sound", 0)),
                        ("Hướng dẫn nhanh", ("page", "help")), ("Thoát", ("quit", 0))]

    def top(self):
        return {"root": 205, "chapters": 175, "help": 590}[self.page]

    def handle(self, e, gesture):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.open()
            return None
        action = self.buttons.handle(e, self.items(gesture), self.top())
        if action and action[0] == "page":
            self.open(action[1])
            return None
        return action

    def background(self):
        s, d, t = self.low, pygame.draw, pygame.time.get_ticks() / 1000
        s.fill((14, 10, 28))
        for p in self.stars:
            s.set_at(p, (150, 140, 200))
        d.rect(s, (34, 28, 52), (0, 135, 250, 35))
        for x in (14, 40, 202, 228):
            d.rect(s, (62, 54, 88), (x, 62, 10, 76))
            d.rect(s, (96, 84, 128), (x - 3, 58, 16, 6))
        center = pygame.math.Vector2(125, 94)
        for r in (52, 62):
            d.circle(s, (90, 70, 140), center, r, 1)
        for i in range(5):
            p = center + pygame.math.Vector2(0, -57).rotate(i * 72 + t * 15)
            d.circle(s, [c // 3 for c in COLORS[i]], p, 8 + int(2 * math.sin(t * 3 + i)))
            d.circle(s, COLORS[i], p, 4)
        pygame.transform.scale(s, (W, H), self.ui.s.subsurface((0, 0, W, H)))

    def draw(self, gesture):
        ui = self.ui
        self.background()
        head = self.title.render("CHIẾN BINH NGŨ HÀNH", True, GOLD)
        ui.s.blit(head, head.get_rect(center=(W // 2, 80)))
        sub = {"root": "Kẻ Được Triệu Hồi", "chapters": "Chọn chương", "help": "Hướng dẫn nhanh"}[self.page]
        ui.text(sub, (W // 2, 135), big=True, center=True)
        if self.page == "help":
            pygame.draw.rect(ui.s, (18, 14, 32), (190, 170, 620, 405))
            signs = ["1 ngón", "3 ngón", "2 ngón", "4 ngón", "5 ngón"]
            for row, i in enumerate(KEY_ORDER):
                ui.text(f"{NAMES[i]}: {signs[i]}", (220, 190 + row * 26), COLORS[i])
            ui.text("Di chuyển: WASD  |  Đánh: giữ thủ ấn hoặc Space", (220, 330))
            ui.text("Chiêu: Nắm-2-Nắm hoặc Nắm-5-Nắm (F/V)  |  Tạm dừng: P/Esc", (220, 356))
            ui.text("Combo: đánh hệ trước, rồi hệ sau trong 5 giây", (220, 392), GOLD)
            for i, ((a, b), name) in enumerate(COMBOS.items()):
                ui.text(f"{NAMES[a]} → {NAMES[b]}: {name}", (220 + i % 2 * 300, 422 + i // 2 * 26))
        elif self.page == "root":
            status = gesture.worker.status if gesture.worker else "Camera đang tắt"
            ui.text(f"Camera: {status}", (W // 2, 628), center=True)
        self.buttons.draw(ui, self.items(gesture), self.top())
