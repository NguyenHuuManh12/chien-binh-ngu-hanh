"""Cảnh mở đầu: vòng xoáy triệu hồi -> Sảnh Vương Quốc (đi lại được) -> Cổng Hành Trình."""
import math
import random
import pygame
import art
from config import *
from story import NPC_LINES

ALTAR, GATE = V(300, 380), V(905, 380)
SUMMON_TIME = 3.5
VIOLET = (170, 130, 255)
GOLD, RED = (226, 186, 74), (156, 30, 44)
PILLARS = [ALTAR + V(0, -112).rotate(72 * i) for i in range(5)]      # trụ i ứng với KEY_ORDER[i]
NPCS = [("sage", V(140, 420), "Hiền giả", "sage", (110, 90, 170)),
        ("guard1", V(866, 314), "Lính gác Hỏa", "guard", (150, 160, 190)),
        ("guard2", V(866, 446), "Lính gác Hỏa", "guard", (150, 160, 190)),
        ("mage", V(520, 250), "Pháp sư Hỏa", "pmage", (200, 90, 150))]
TORCH_X, BANNER_X = (120, 300, 480, 660, 840), (210, 390, 570, 750)
YARD, DUMMY_POS = pygame.Rect(540, 445, 240, 103), V(660, 495)
_STATIC, _GLOWS, NPC_OFFSET = None, {}, {}


def CHAPTERS_0():
    from story import CHAPTERS
    return CHAPTERS[0]


def solids():
    """Vật cản: tường thành, trụ đá, trụ cổng, chân NPC, giá vũ khí."""
    walls = [pygame.Rect(20, 100, 960, 96), pygame.Rect(20, 100, 24, 480),
             pygame.Rect(956, 100, 24, 480), pygame.Rect(20, 552, 960, 28)]
    pillars = [pygame.Rect(p.x - 14, p.y - 6, 28, 14) for p in PILLARS]
    posts = [pygame.Rect(GATE.x - 16, GATE.y + d - 18, 32, 36) for d in (-58, 58)]
    npcs = [pygame.Rect(n[1].x - 12, n[1].y + 8, 24, 14) for n in NPCS]
    return walls + pillars + posts + npcs + [pygame.Rect(790, 470, 56, 60)]


class AltarScene:
    """Mixin cho Game: trạng thái summon (vòng xoáy) và hub (Sảnh Vương Quốc)."""
    def enter(self, state):
        self.state, self.t = state, 0

    def arrive(self):
        """Nhân vật xuất hiện trên Tế Đàn (Hỏa mở khóa sẵn); phần còn lại do world.enter_zone lo."""
        self.seen_intro, self.dark_in = True, False
        self.enter_zone(0, scene_spawn(), first=True)

    def scene_update(self, dt, gesture):
        if self.state == "summon" and self.t >= SUMMON_TIME:
            self.arrive()

    def scene_key(self, k):
        if self.i == 0 and self.state == "summon" and k == pygame.K_n:
            self.t = SUMMON_TIME
            return True
        return False


def scene_spawn():
    return V(ALTAR)


# ---------- lớp tĩnh: vẽ ở độ phân giải 1/4 rồi phóng to để có cảm giác pixel ----------
def static_layer():
    global _STATIC
    if _STATIC:
        return _STATIC
    rng, low = random.Random(7), pygame.Surface((240, 120))

    def rect(c, x, y, w, h):
        pygame.draw.rect(low, c, (x, y, w, h))

    for iy in range(10):                                   # nền gạch đá cổ
        for ix in range(20):
            v = rng.randint(-5, 5)
            rect((70 + v, 66 + v, 84 + v), ix * 12, iy * 12, 12, 12)
            rect((92 + v, 88 + v, 108 + v), ix * 12, iy * 12, 11, 1)
            rect((48, 44, 60), ix * 12 + 11, iy * 12, 1, 12)
            rect((48, 44, 60), ix * 12, iy * 12 + 11, 12, 1)
            if rng.random() < 0.25:
                x0, y0 = ix * 12 + rng.randint(2, 8), iy * 12 + rng.randint(2, 8)
                for k in range(3):
                    rect((52, 48, 66), x0 + k, y0 + k // 2, 1, 1)
    rect(GOLD, 82, 62, 130, 15)                            # thảm đỏ viền vàng: Tế Đàn -> Cổng
    rect(RED, 83, 63, 128, 13)
    rect((122, 20, 36), 84, 64, 126, 1)
    rect((122, 20, 36), 84, 74, 126, 1)
    for x in range(88, 205, 12):
        rect(GOLD, x, 68, 3, 1)
        rect(GOLD, x + 1, 67, 1, 3)
    yx, yy, yw, yh = (YARD.x - 20) // 4, (YARD.y - 100) // 4, YARD.w // 4, YARD.h // 4
    rect((158, 134, 92), yx, yy, yw, yh)                   # sân tập
    for _ in range(40):
        rect((132, 110, 74), rng.randint(yx, yx + yw - 1), rng.randint(yy, yy + yh - 1), 1, 1)
    pygame.draw.rect(low, (110, 78, 44), (yx, yy, yw, yh), 1)
    for cx in (yx, yx + yw - 2):
        for cy in (yy, yy + yh - 2):
            rect((84, 56, 30), cx, cy, 2, 2)
    for r, c in ((15, (70, 64, 96)), (12, (92, 86, 122)), (9, (112, 106, 142))):   # bệ Tế Đàn nhiều bậc
        pygame.draw.circle(low, c, (70, 70), r)
        pygame.draw.circle(low, (40, 36, 58), (70, 70), r, 1)
    wall, mortar = (98, 90, 122), (64, 58, 86)

    def bricks(x, y, w, h):
        rect(wall, x, y, w, h)
        for r in range(y, y + h, 4):
            rect(mortar, x, r + 3, w, 1)
            for c in range(x + ((r - y) // 4 % 2) * 4, x + w, 8):
                rect(mortar, c, r, 1, 3)

    bricks(0, 4, 240, 20)                                  # tường thành bao quanh
    for x in range(0, 240, 12):
        rect((124, 114, 156), x, 0, 8, 4)                  # lỗ châu mai
    rect((36, 32, 50), 0, 24, 240, 2)
    bricks(0, 24, 6, 90)
    bricks(234, 24, 6, 90)
    bricks(0, 113, 240, 7)
    for x in (0, 224):                                     # tháp canh góc
        bricks(x, 0, 16, 28)
        rect((124, 114, 156), x, 0, 16, 3)
        rect((24, 20, 36), x + 7, 10, 3, 8)
    _STATIC = pygame.transform.scale(low, (960, 480)).convert()
    return _STATIC


def glows(tint=(255, 128, 31)):
    if tint not in _GLOWS:
        out = []
        for k in (0.7, 1.0, 1.3):
            g = pygame.Surface((110, 110))
            for r in range(55, 0, -2):
                a = min(255, int(60 * k * (1 - r / 55) ** 1.4))
                pygame.draw.circle(g, tuple(int(a * c / 255) for c in tint), (55, 55), r)
            out.append(g)
        _GLOWS[tint] = out
    return _GLOWS[tint]


def flame(s, x, y, t, size, tone=(255, 120, 30)):
    h = size * 1.7 + 3 * math.sin(t * 11 + x) + 2 * math.sin(t * 17 + x * 1.7)
    pygame.draw.polygon(s, tone, [(x - size * 0.6, y), (x + math.sin(t * 9 + x) * 2, y - h), (x + size * 0.6, y)])
    pygame.draw.polygon(s, (255, 225, 110), [(x - size * 0.3, y), (x, y - h * 0.6), (x + size * 0.3, y)])


def pillar(s, ui, p, el, lit, t):
    d, x, y, col = pygame.draw, p.x, p.y, COLORS[el]
    d.rect(s, (70, 64, 94), (x - 16, y - 4, 32, 14))
    d.rect(s, (40, 36, 56), (x - 16, y - 4, 32, 14), 2)
    d.rect(s, (108, 102, 136), (x - 10, y - 44, 20, 40))
    d.rect(s, (84, 78, 108), (x + 4, y - 44, 6, 40))
    d.rect(s, (128, 120, 158), (x - 14, y - 52, 28, 8))
    if lit:                                                # trụ đã thức tỉnh: sáng rực + lửa nhỏ
        d.circle(s, col, (x, y - 60), 7)
        d.circle(s, (255, 230, 160), (x, y - 60), 3)
        flame(s, x, y - 66, t, 8, col)
    else:                                                  # trụ còn phong ấn: tối, xích chéo, ổ khóa
        d.circle(s, (44, 46, 60), (x, y - 60), 7)
        dim = [c // 3 for c in col]
        d.line(s, dim, (x - 10, y - 42), (x + 10, y - 8), 3)
        d.line(s, dim, (x + 10, y - 42), (x - 10, y - 8), 3)
        d.rect(s, (150, 140, 100), (x - 6, y - 30, 12, 10))
        d.arc(s, (150, 140, 100), (x - 5, y - 38, 10, 12), 0, math.pi, 2)
    label = ui.small.render(NAMES[el], True, col if lit else (110, 110, 128))
    s.blit(label, label.get_rect(center=(x, y + 18)))


def kingdom(ui):
    """Nền Vương Quốc, vẽ phía sau nhân vật và quái."""
    s, d, t = ui.s, pygame.draw, pygame.time.get_ticks() / 1000
    s.blit(static_layer(), ARENA.topleft)
    for x in TORCH_X:                                      # đuốc trên tường, lửa nhấp nháy
        d.rect(s, (60, 44, 30), (x - 3, 150, 6, 16))
        d.rect(s, (90, 70, 44), (x - 7, 146, 14, 6))
        flame(s, x, 146, t, 6)
    for x in BANNER_X:                                     # cờ phướn vương quốc
        sway = 3 * math.sin(t * 2 + x)
        d.polygon(s, RED, [(x - 17, 112), (x + 17, 112), (x + 17 + sway, 176), (x + sway, 166), (x - 17 + sway, 176)])
        d.rect(s, GOLD, (x - 19, 108, 38, 6))
        d.circle(s, GOLD, (x + sway * 0.4, 138), 7)
        d.circle(s, RED, (x + sway * 0.4, 138), 3)
    ui.text("Sân tập", (YARD.x + 8, YARD.y + 4), (84, 56, 30))
    d.rect(s, (92, 64, 36), (790, 470, 56, 8))             # giá vũ khí
    d.rect(s, (92, 64, 36), (790, 470, 6, 60))
    d.rect(s, (92, 64, 36), (840, 470, 6, 60))
    for i, x in enumerate((802, 816, 830)):
        d.line(s, (190, 190, 205), (x, 480), (x, 520), 3)
        d.rect(s, (130, 90, 40), (x - 4, 514, 8, 6))
    c = ALTAR                                              # Tế Đàn: vòng ma pháp xoay
    d.circle(s, (150, 120, 220), c, 46, 2)
    pts = [c + V(0, -40).rotate(t * 12 + i * 72) for i in range(5)]
    for i in range(5):
        d.line(s, (150, 120, 220), pts[i], pts[(i + 2) % 5], 2)
        d.circle(s, COLORS[FIRE] if i == 0 else (90, 84, 120), pts[i], 5)
    d.circle(s, (200, 170, 255), c, 6 + 2 * math.sin(t * 3))
    g = GATE                                               # Cổng Hành Trình
    d.ellipse(s, (96, 90, 122), (g.x - 36, g.y - 56, 72, 112), 8)
    for i in range(5):
        r = 50 - i * 8 + 2 * math.sin(t * 4 + i)
        d.ellipse(s, COLORS[KEY_ORDER[i]], (g.x - r * 0.6, g.y - r, r * 1.2, r * 2), 3)
    for dy in (-58, 58):
        base = pygame.Rect(g.x - 16, g.y + dy - 18, 32, 36)
        d.rect(s, (104, 98, 132), base)
        d.rect(s, (66, 60, 88), base, 3)
        d.rect(s, (124, 116, 152), (base.x - 3, base.y - 6, 38, 8))
        flame(s, g.x, base.y - 6, t, 7)
    for i, p in enumerate(PILLARS):                        # 5 trụ Ngũ Hành: chỉ trụ Hỏa sáng
        pillar(s, ui, p, KEY_ORDER[i], KEY_ORDER[i] in (FIRE,), t)
    for _, pos, name, sprite, color in NPCS:               # NPC
        y = pos.y + 2 * math.sin(t * 2 + pos.x)
        d.ellipse(s, (30, 26, 42), (pos.x - 15, pos.y + 16, 30, 9))
        art.draw(s, sprite, (pos.x, y), color, 5)
        label = ui.small.render(name, True, (200, 200, 215))
        s.blit(label, label.get_rect(center=(pos.x, pos.y + 34)))


def wrap(font, text, width):
    rows, line = [], ""
    for word in text.split():
        if line and font.size(line + word)[0] > width:
            rows.append(line.rstrip())
            line = ""
        line += word + " "
    return rows + [line.rstrip()]


def bubble(ui, pos, text, header, color):
    """Bong bóng thoại phía trên đầu NPC: dòng nhãn nhỏ (vai trò) + lời thoại."""
    s, d = ui.s, pygame.draw
    rows = wrap(ui.font, text, 210)
    w = max(max(ui.font.size(r)[0] for r in rows), ui.small.size(header)[0]) + 16
    h = len(rows) * 22 + 28
    x = max(ARENA.left + 4, min(ARENA.right - w - 4, pos.x - w / 2))
    y = max(ARENA.top + 4, pos.y - 30 - h)
    d.rect(s, (240, 236, 255), (x, y, w, h), border_radius=6)
    d.rect(s, color, (x, y, w, h), 2, border_radius=6)
    d.polygon(s, (240, 236, 255), [(pos.x - 6, y + h - 1), (pos.x + 6, y + h - 1), (pos.x, y + h + 8)])
    s.blit(ui.small.render(header, True, [c // 2 for c in color]), (x + 8, y + 5))
    for k, row in enumerate(rows):
        s.blit(ui.font.render(row, True, (30, 24, 50)), (x + 8, y + 22 + k * 22))


def foreground(ui, player):
    """Phía trên nhân vật: ánh sáng đuốc và bong bóng thoại của NPC."""
    s, d, t = ui.s, pygame.draw, pygame.time.get_ticks() / 1000
    s.set_clip(ARENA)
    spots = [(x, 150) for x in TORCH_X] + [(GATE.x, GATE.y + dy - 26) for dy in (-58, 58)] + [(PILLARS[0].x, PILLARS[0].y - 62)]
    lights = glows()
    for i, (x, y) in enumerate(spots):
        s.blit(lights[int(1 + math.sin(t * 9 + i * 1.7))], (x - 55, y - 55), special_flags=pygame.BLEND_RGB_ADD)
    near = [n for n in NPCS if player.pos.distance_to(n[1]) < 120]
    for key, pos, name, *_ in sorted(near, key=lambda n: player.pos.distance_to(n[1]))[:1]:   # chỉ NPC gần nhất
        lines = NPC_LINES[key]
        bubble(ui, pos, lines[(int(t / 3.5) + NPC_OFFSET.get(key, 0)) % len(lines)], name, GOLD)
    s.set_clip(None)


def flash(s, strength):
    if strength > 0:
        veil = pygame.Surface((W, H))
        veil.fill((240, 235, 255))
        veil.set_alpha(int(255 * min(1, strength)))
        s.blit(veil, (0, 0))


def vortex(s, t):
    d, p = pygame.draw, t / SUMMON_TIME
    s.fill((8, 5, 20), (0, 0, W, H))
    mid = V(W // 2, H // 2)
    for i in range(140):                       # hạt sáng xoáy vào tâm
        r = 520 * (1 - (i * 0.0137 + t * (0.35 + p)) % 1)
        a = i * 137.5 + t * 90 + (520 - r) * 0.6
        d.line(s, COLORS[i % 5] if i % 3 else VIOLET, mid + V(r + 24, 0).rotate(a - 7), mid + V(r, 0).rotate(a), 2)
    for k, radius in enumerate((90, 135, 180)):
        radius *= min(1, p * 2)
        d.circle(s, VIOLET, mid, radius, 3)
        for i in range(12):
            d.circle(s, COLORS[(i + k) % 5], mid + V(radius, 0).rotate(i * 30 + t * (60 + k * 40) * (-1) ** k), 5)
    d.circle(s, (255, 255, 255), mid, 12 + 50 * p ** 3)
    flash(s, (p - 0.8) * 5)


def draw(ui, game):
    vortex(ui.s, game.t)
