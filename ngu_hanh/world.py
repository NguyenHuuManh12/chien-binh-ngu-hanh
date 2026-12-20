"""Thế giới mở: 5 khu vực theo tộc, Bậc Thầy, nhiệm vụ chỉ dẫn, bản đồ du hành, hiệu ứng thức tỉnh."""
import math
import random
import pygame
import art
import scene
from config import *
from enemies import Enemy, Shooter, Boss, Dummy, Totem
from story import CHAPTERS, MASTERS, KINGDOMS, NPC_LINES, SAGE_FORMATION
from menu import load_mastered, save_mastered, load_cleared, save_state
from wilds import STAGES, PORTAL, EAST, SPAWN, SPAWN_E, BORDER, FRONT_AFTER, FRONT_BEFORE
import fx
import sound

ZONE_EL = {0: FIRE, 1: WOOD, 2: WATER, 3: EARTH, 4: METAL}
EL_ZONE = {v: k for k, v in ZONE_EL.items()}
MASTER_POS = {0: V(600, 318), 1: V(780, 330), 2: V(780, 300), 3: V(790, 330), 4: V(780, 360)}
TINT = {1: (40, 170, 110), 2: (60, 150, 230), 3: (230, 170, 70), 4: (255, 140, 50)}
LAYOUT = {
    1: [("tree", 300, 270), ("tree", 470, 480), ("tree", 620, 250), ("tree", 870, 480), ("tree", 250, 490),
        ("orb", 420, 330), ("orb", 700, 420), ("orb", 560, 400)],
    2: [("pool", 300, 196, 260, 90), ("pool", 640, 440, 220, 90), ("coral", 560, 330), ("coral", 200, 490),
        ("lamp", 450, 340), ("lamp", 850, 250)],
    3: [("pillar", 300, 270), ("pillar", 520, 480), ("pillar", 650, 250), ("crystal", 250, 480),
        ("crystal", 860, 490), ("crystal", 600, 380), ("rock", 430, 340)],
    4: [("anvil", 330, 310), ("anvil", 560, 470), ("furnace", 430, 250), ("furnace", 810, 262),
        ("crystal", 250, 480), ("crystal", 880, 480), ("crystal", 640, 310)]}
TOTEMS = [(430, 440), (620, 300), (880, 330)]
SOLID = {"tree": (-14, -8, 28, 22), "orb": (-10, -10, 20, 20), "rock": (-22, -14, 44, 28),
         "pillar": (-12, -18, 24, 36), "lamp": (-12, -18, 24, 36), "crystal": (-12, -12, 24, 24),
         "coral": (-14, -10, 28, 22), "anvil": (-18, -10, 36, 24), "furnace": (-28, -24, 56, 48)}
_BUILT = {}


def master_rect(i):
    p = MASTER_POS[i]
    return pygame.Rect(p.x - 12, p.y + 8, 24, 14)


def zone_solids(i):
    if i == 0:
        return scene.solids() + [master_rect(0)]
    out = list(BORDER) + [master_rect(i)]
    out += [pygame.Rect(px - 15, PORTAL.y + dy - 15, 30, 30) for dy in (-58, 58) for px in ((PORTAL.x, EAST.x) if i <= 3 else (PORTAL.x,))]   # trụ cổng
    out += [pygame.Rect(n["pos"][0] - 36, n["pos"][1] + 8, 72, 14) for n in KINGDOMS[i]["npcs"]]   # NPC (kể cả vùng đi lại nhẹ)
    for o in LAYOUT[i]:
        out.append(pygame.Rect(*o[1:5]) if o[0] == "pool" else pygame.Rect(o[1] + SOLID[o[0]][0], o[2] + SOLID[o[0]][1], *SOLID[o[0]][2:]))
    return out


# ---------- vẽ khu vực: lớp tĩnh ở độ phân giải 1/4 ----------
def build_zone(i):
    if i in _BUILT:
        return _BUILT[i]
    rng, low = random.Random(i * 31), pygame.Surface((240, 120))
    P = lambda c, x, y, w, h: pygame.draw.rect(low, c, (x, y, w, h))
    C = lambda c, x, y, r: pygame.draw.circle(low, c, (x, y), r)
    if i == 1:                                              # cỏ rêu, hoa dại
        for by in range(0, 120, 3):
            for bx in range(0, 240, 3):
                v = rng.randint(-8, 8)
                P((38 + v, 70 + v, 48 + v), bx, by, 3, 3)
        for _ in range(160):
            P(rng.choice(((230, 230, 130), (130, 220, 200), (250, 170, 205))), rng.randrange(10, 230), rng.randrange(16, 108), 1, 1)
    elif i == 3:                                            # nền đá nâu xám nứt
        for by in range(0, 120, 4):
            for bx in range(0, 240, 4):
                v = rng.randint(-10, 10)
                P((100 + v, 86 + v, 72 + v), bx, by, 4, 4)
        for _ in range(45):
            x0, y0 = rng.randrange(10, 225), rng.randrange(16, 106)
            for k in range(rng.randint(3, 7)):
                P((60, 50, 42), x0 + k, y0 + k // 2 + rng.randint(0, 1), 1, 1)
    else:                                                   # lát đá (đền Nhân Ngư) / tấm kim loại (xưởng)
        pal = ((86, 108, 130), (60, 78, 100)) if i == 2 else ((52, 58, 70), (34, 38, 46))
        for iy in range(10):
            for ix in range(20):
                v = rng.randint(-5, 5)
                P((pal[0][0] + v, pal[0][1] + v, pal[0][2] + v), ix * 12, iy * 12, 12, 12)
                P(pal[1], ix * 12 + 11, iy * 12, 1, 12)
                P(pal[1], ix * 12, iy * 12 + 11, 12, 1)
                if i == 4:
                    for a, b in ((2, 2), (9, 2), (2, 9), (9, 9)):
                        P((92, 98, 114), ix * 12 + a, iy * 12 + b, 1, 1)
    borders = [(0, 0, 240, 16), (0, 0, 9, 120), (231, 0, 9, 120), (0, 109, 240, 11)]
    base = {1: (20, 42, 30), 2: (30, 96, 170), 3: (44, 36, 30), 4: (34, 38, 46)}[i]
    for r in borders:
        P(base, *r)
    if i == 2:                                              # bờ đền: tường lan can đá sáng
        for r in borders[1:]:
            P((120, 144, 170), *r)
            for yy in range(r[1], r[1] + r[3], 4):
                P((84, 104, 130), r[0], yy + 3, r[2], 1)
    for k, (x0, y0, w, h) in enumerate(borders):
        for _ in range(w * h // 45):
            x, y = rng.randrange(x0, x0 + w), rng.randrange(y0, y0 + h)
            if i == 1:
                C((24, 60, 40), x, y, 6)
                C((34, 92, 56), x, y - 1, 5)
                C((64, 140, 92), x - 2, y - 3, 2)
            elif i == 3:
                C((82, 72, 64), x, y, 6)
                C((112, 100, 88), x - 1, y - 1, 5)
            elif i == 4:
                P((70, 76, 90), x, y, 6, 1)
                if rng.random() < 0.08:
                    P((255, 130, 40), x, y, 5, 2)
            elif i == 2 and k == 0:
                P((110, 170, 230), x, y, 4, 1)
    P((12, 14, 20), 0, 16, 240, 1)
    solids, lights, pools, furnaces = zone_solids(i), [], [], []
    for o in LAYOUT[i]:
        k, x, y = o[:3]
        cx, cy = (x - 20) // 4, (y - 100) // 4
        if k == "tree":
            P((74, 52, 34), cx - 2, cy - 3, 4, 6)
            C((24, 60, 40), cx, cy - 8, 10)
            C((34, 92, 56), cx, cy - 9, 8)
            C((64, 140, 92), cx - 3, cy - 12, 3)
        elif k == "orb":
            P((96, 92, 112), cx - 4, cy, 8, 3)
            C((90, 220, 170), cx, cy - 2, 3)
            C((200, 255, 230), cx - 1, cy - 3, 1)
            lights.append((x, y - 10))
        elif k == "rock":
            C((82, 72, 64), cx, cy, 6)
            C((112, 100, 88), cx - 1, cy - 1, 5)
            C((140, 126, 110), cx - 2, cy - 3, 2)
        elif k in ("pillar", "lamp"):
            dark, light = ((150, 180, 205), (205, 228, 242)) if i == 2 else ((118, 98, 78), (160, 136, 100))
            P(dark, cx - 3, cy - 10, 6, 14)
            P(light, cx - 3, cy - 10, 2, 14)
            P(light, cx - 4, cy - 12, 8, 3)
            P(dark, cx - 4, cy + 3, 8, 2)
            if k == "lamp":
                C((255, 240, 170), cx, cy - 14, 2)
                lights.append((x, y - 28))
            else:
                P((70, 56, 40), cx, cy - 6, 1, 1)
                P((70, 56, 40), cx, cy - 2, 1, 1)
        elif k == "crystal":
            col = (214, 160, 60) if i == 3 else (190, 235, 255)
            pygame.draw.polygon(low, col, [(cx, cy - 10), (cx + 4, cy - 1), (cx, cy + 3), (cx - 4, cy - 1)])
            pygame.draw.polygon(low, (255, 250, 220), [(cx + 1, cy - 8), (cx + 3, cy - 2), (cx + 1, cy)])
            lights.append((x, y - 8))
        elif k == "coral":
            C((236, 110, 140), cx - 2, cy, 4)
            C((250, 170, 110), cx + 3, cy - 2, 3)
            C((255, 210, 180), cx - 3, cy - 2, 1)
        elif k == "anvil":
            P((50, 54, 64), cx - 6, cy - 2, 12, 4)
            P((74, 80, 94), cx - 6, cy - 2, 12, 1)
            P((40, 44, 54), cx - 4, cy + 2, 8, 3)
            P((50, 54, 64), cx - 9, cy - 1, 3, 2)
        elif k == "furnace":
            P((60, 64, 76), cx - 7, cy - 7, 14, 12)
            pygame.draw.rect(low, (36, 38, 48), (cx - 7, cy - 7, 14, 12), 1)
            P((255, 120, 40), cx - 4, cy + 1, 8, 3)
            P((120, 40, 20), cx - 4, cy + 1, 8, 1)
            P((60, 64, 76), cx + 3, cy - 12, 4, 5)
            furnaces.append((x, y))
            lights.append((x, y + 8))
        elif k == "pool":
            w, h = o[3] // 4, o[4] // 4
            P((28, 92, 168), cx, cy, w, h)
            P((46, 126, 204), cx + 1, cy + 1, w - 2, h - 2)
            pygame.draw.rect(low, (160, 184, 204), (cx, cy, w, h), 1)
            pools.append(pygame.Rect(*o[1:5]))
    _BUILT[i] = (pygame.transform.scale(low, (960, 480)).convert(), solids, lights, pools, furnaces)
    return _BUILT[i]


def npc_xy(npc, t, k):
    return V(npc["pos"][0] + npc["sway"] * math.sin(t * 0.8 + k * 1.7), npc["pos"][1] + 2 * math.sin(t * 2 + k))


def npc_list(i):
    if i == 0:
        return [(n[0], n[1]) for n in scene.NPCS]
    return [(n["key"], V(n["pos"])) for n in KINGDOMS[i]["npcs"]]


def emblem(s, kind, x, y, trim):
    d = pygame.draw
    if kind == "leaf":
        d.ellipse(s, trim, (x - 5, y - 9, 10, 18))
        d.line(s, (34, 110, 70), (x, y - 8), (x, y + 8), 2)
    elif kind == "pearl":
        d.circle(s, trim, (x, y), 6)
        d.circle(s, (150, 200, 230), (x - 2, y - 2), 2)
    elif kind == "rune":
        d.rect(s, trim, (x - 6, y - 6, 12, 12), 3)
        d.circle(s, trim, (x, y), 2)
    else:
        d.circle(s, trim, (x, y), 6, 3)
        for a in range(0, 360, 60):
            d.line(s, trim, (x, y), (x, y) + V(0, -9).rotate(a), 2)


def zone_backdrop(ui, i):
    s, d, t = ui.s, pygame.draw, pygame.time.get_ticks() / 1000
    surf, _, _, pools, furnaces = build_zone(i)
    s.blit(surf, ARENA.topleft)
    for k in range(10):
        bx, by = 120 + (k * 83) % 780, 200 + (k * 47) % 280
        if i == 1 and math.sin(t * 3 + k) > -0.2:           # đom đóm
            d.circle(s, (220, 255, 140), (bx + 14 * math.sin(t * 0.6 + k), by + 10 * math.sin(t * 0.9 + k * 2)), 2)
        elif i == 3:                                        # bụi đá lơ lửng
            d.circle(s, (190, 170, 140), (bx + 20 * math.sin(t * 0.3 + k), by + 8 * math.sin(t * 0.5 + k)), 1)
        elif i == 4:                                        # tàn lửa bay lên
            d.circle(s, (255, 150, 50), (bx + 8 * math.sin(t + k), 540 - (t * 40 + k * 70) % 380), 2)
    for p in pools:                                         # sóng nước
        for k in range(4):
            x0 = p.x + (t * 25 + k * 70) % (p.w - 30)
            d.line(s, (150, 200, 245), (x0, p.y + 14 + k * p.h // 4), (x0 + 24, p.y + 14 + k * p.h // 4), 2)
    for x, y in furnaces:
        scene.flame(s, x, y + 16, t, 8)
    K = KINGDOMS[i]
    for x in (300, 500, 700):                               # cờ phướn mang biểu tượng vương quốc
        sway = 3 * math.sin(t * 2 + x)
        d.polygon(s, K["cloth"], [(x - 17, 132), (x + 17, 132), (x + 17 + sway, 194), (x + sway, 184), (x - 17 + sway, 194)])
        d.rect(s, K["trim"], (x - 19, 128, 38, 6))
        emblem(s, K["emblem"], x + sway * 0.4, 158, K["trim"])
    for px in ((PORTAL.x, EAST.x) if i <= 3 else (PORTAL.x,)):          # cổng tây/đông: trụ mang màu bản sắc
        for dy in (-58, 58):
            post = pygame.Rect(px - 15, PORTAL.y + dy - 15, 30, 30)
            d.rect(s, K["frame"], post)
            d.rect(s, [c // 2 for c in K["frame"]], post, 3)
            emblem(s, K["emblem"], post.centerx, post.centery, K["trim"])
    for k, n in enumerate(K["npcs"]):                       # NPC phụ
        p = npc_xy(n, t, k)
        d.ellipse(s, (20, 20, 30), (p.x - 15, p.y + 16, 30, 9))
        art.draw(s, n["sprite"], p, n["color"], 5)
        label = ui.small.render(n["role"], True, (205, 205, 220))
        s.blit(label, label.get_rect(center=(p.x, p.y + 34)))


# ---------- Bậc Thầy, cổng, nhiệm vụ: vẽ phía trên nhân vật ----------
def zone_foreground(ui, game):
    s, d, t, i = ui.s, pygame.draw, pygame.time.get_ticks() / 1000, game.i
    s.set_clip(ARENA)
    fx.overlay(ui, sound.FLAVORS[i], t)
    if i:
        for k, (x, y) in enumerate(build_zone(i)[2]):
            s.blit(scene.glows(TINT[i])[int(1 + math.sin(t * 7 + k * 1.9))], (x - 55, y - 55), special_flags=pygame.BLEND_RGB_ADD)
        for k in range(5):                                  # cổng quay về bản đồ
            r = 40 - k * 6 + 2 * math.sin(t * 4 + k)
            d.ellipse(s, COLORS[KEY_ORDER[k]], (PORTAL.x - r * 0.6, PORTAL.y - r, r * 1.2, r * 2), 3)
        ui.text("← " + CHAPTERS[FRONT_BEFORE[i]][0], (PORTAL.x + 70, PORTAL.y + 78), (255, 220, 120), center=True)
    if i <= 3:                                              # cổng phía đông: chỉ mở khi đã thành thạo nguyên tố của vương quốc
        g, opened = EAST, ZONE_EL[i] in game.mastered
        if opened and i:
            for k in range(5):
                r = 40 - k * 6 + 2 * math.sin(t * 4 + k)
                d.ellipse(s, COLORS[KEY_ORDER[k]], (g.x - r * 0.6, g.y - r, r * 1.2, r * 2), 3)
        elif not opened:
            d.ellipse(s, (34, 30, 52), (g.x - 30, g.y - 50, 60, 100))
            d.ellipse(s, (120, 110, 150), (g.x - 30, g.y - 50, 60, 100), 3)
            ui.text("Đóng", (g.x, g.y), (200, 190, 220), center=True)
        ui.text(CHAPTERS[FRONT_AFTER[i]][0] + " →", (g.x - 50, g.y - 96 - (10 if i == 0 else 0)), (255, 220, 120), center=True)
    if i == 0 and game.formation:                           # Trận Pháp Dịch Chuyển trên Tế Đàn
        for k in range(5):
            r = 52 - k * 8 + 3 * math.sin(t * 4 + k)
            d.circle(s, COLORS[KEY_ORDER[k]], scene.ALTAR, r, 3)
        ui.text("Trận Pháp Dịch Chuyển", (scene.ALTAR.x, scene.ALTAR.y + 70), (255, 220, 120), center=True)
    elif i == 0 and len(game.mastered) == 5:                # Hiền giả đang chờ
        ui.text("!", (scene.NPCS[0][1].x, scene.NPCS[0][1].y - 42 + 4 * math.sin(t * 4)), (255, 230, 100), True, True)
    K, el, pos, M = KINGDOMS[i], ZONE_EL[i], MASTER_POS[i], MASTERS[i]
    if game.ft < 3.0 and game.state in ("hub", "talk"):     # tấm biển tên vương quốc khi vừa đến
        ui.text(K["name"].upper(), (ARENA.centerx, 232), COLORS[el], True, True)
        ui.text(K["motto"], (ARENA.centerx, 262), (235, 235, 235), center=True)
    if i and game.state == "hub":                           # bong bóng thoại của NPC phụ gần nhất
        near = sorted((game.player.pos.distance_to(npc_xy(n, t, k)), k) for k, n in enumerate(K["npcs"]))
        if near and near[0][0] < 120:
            n = K["npcs"][near[0][1]]
            lines = NPC_LINES[n["key"]]
            scene.bubble(ui, npc_xy(n, t, near[0][1]), lines[(int(t / 3.5) + scene.NPC_OFFSET.get(n["key"], 0)) % len(lines)],
                         n["role"], COLORS[el])
    col, q = COLORS[el], game.quests[i]
    d.ellipse(s, [c // 3 for c in col], (pos.x - 26, pos.y + 12, 52, 16))
    d.ellipse(s, col, (pos.x - 26, pos.y + 12, 52, 16), 2)
    art.draw(s, "master", (pos.x, pos.y + 2 * math.sin(t * 2)), col, 5)
    label = ui.small.render("* " + M["name"] + " *", True, (255, 225, 120))       # Bậc Thầy: nhãn vàng có dấu sao
    s.blit(label, label.get_rect(center=(pos.x, pos.y + 34)))
    mark = {"new": "!", "ready": "?"}.get(q["state"])
    if mark:
        ui.text(mark, (pos.x, pos.y - 42 + 4 * math.sin(t * 4)), (255, 230, 100), True, True)
    if game.state == "hub" and game.player.pos.distance_to(pos) < 110:
        ui.text("E: nói chuyện", (pos.x, pos.y + 52), center=True)
    panel = pygame.Rect(ARENA.right - 262, ARENA.top + 8, 254, 56)            # bảng nhiệm vụ
    d.rect(s, (14, 12, 26), panel)
    d.rect(s, col, panel, 2)
    st = q["state"]
    head = {"new": "Nhiệm vụ mới", "active": M["title"], "ready": "Hoàn thành!", "done": "Đã thành thạo"}[st]
    if st == "done" and len(game.mastered) == 5:
        head = "Mục tiêu"
    ui.text(head, (panel.x + 8, panel.y + 5), (255, 220, 120))
    body = {"new": "Nói chuyện với " + M["name"], "ready": "Báo cáo Bậc Thầy (E)", "done": f"Hệ {NAMES[el]}",
            "active": game.quest_text(i)}[st]
    if st == "done" and len(game.mastered) == 5:
        body = ("Bước vào Trận Pháp" if game.formation else "Gặp Hiền giả ở Tế Đàn") if i == 0 else "Về Vương Quốc Hỏa"
    ui.text(body, (panel.x + 8, panel.y + 29))
    s.set_clip(None)


def draw_fx(ui, game):
    s, d, t = ui.s, pygame.draw, game.fx_t
    col, p = COLORS[game.fx_el], game.player.pos
    for k in range(4):
        d.circle(s, col, p, (t * 220 + k * 55) % 260, 3)
    for k in range(24):
        d.circle(s, col, p + V(1, 0).rotate(k * 15 + t * 120) * (170 * max(0, 1 - t / 1.8)), 5)
    d.circle(s, (255, 255, 255), p, 14 + 10 * math.sin(t * 8))
    ui.text(f"NGUYÊN TỐ {NAMES[game.fx_el].upper()} THỨC TỈNH!", (W // 2, 200), col, True, True)
    scene.flash(s, 0.8 - t)


def draw_map(ui, game, buttons):
    d = pygame.draw
    d.rect(ui.s, (10, 8, 20), (230, 110, 540, 470))
    d.rect(ui.s, (230, 200, 120), (230, 110, 540, 470), 4)
    ui.text("Bản Đồ Thế Giới", (W // 2, 138), (255, 220, 120), True, True)
    ui.text("Dịch chuyển nhanh (test) - chuột / ↑↓ + Enter / phím 1-5", (W // 2, 168), (170, 170, 190), center=True)
    buttons.draw(ui, game.map_items(), 190)
    if game.map_note:
        ui.text(game.map_note, (W // 2, 560), (255, 130, 130), center=True)


class WorldMixin:
    def world_init(self):
        self.mastered, self.cleared = load_mastered(), load_cleared()
        self.formation, self.sage_near, self.fade_t, self.fade_to, self.dark_in = False, False, 0, None, False
        self.gate_cd = 0
        self.seen_intro = bool(self.mastered)
        self.visited, self.near_prev, self.talk_cd = set(), False, 0
        self.fx_t, self.fx_el, self.map_note, self.map_from = 0, FIRE, "", 0
        self.reset_quests()

    def gate_points(self):
        """Các điểm cổng / Bậc Thầy của khu vực hiện tại: nơi xuất hiện phải cách xa để không kích hoạt nhầm."""
        i = self.i
        if i <= 4:
            return ([PORTAL] if i >= 1 else []) + ([EAST] if i <= 3 else []) + [MASTER_POS[i]]
        S = STAGES[i]
        return [p for side, p in (("west", PORTAL), ("east", EAST)) if S[side] is not None]

    def avoid_radius(self, p):
        return 90 if (self.i <= 4 and p is MASTER_POS[self.i]) else 70      # Bậc Thầy tự mở thoại ở 80px: chừa rộng hơn

    def safe_pos(self, want):
        """Vị trí đứng được gần `want` nhất: không đè vật cản/hồ nước/NPC (có đệm 14px), cách cổng > 70px và Bậc Thầy > 90px (ngoài vùng tự nói chuyện)."""
        solids, avoid = self.combat.solids, self.gate_points()

        def ok(p):
            box = pygame.Rect(p.x - 26, p.y - 26, 52, 52)
            return (ARENA.left + 28 <= p.x <= ARENA.right - 28 and ARENA.top + 28 <= p.y <= ARENA.bottom - 28
                    and not any(box.colliderect(r) for r in solids) and all(p.distance_to(a) > self.avoid_radius(a) for a in avoid))
        want = V(want)
        if ok(want):
            return want
        for radius in range(8, 420, 8):                      # tìm theo vòng tròn mở rộng dần: gần nhất thắng
            for deg in range(0, 360, 10):
                cand = want + V(radius, 0).rotate(deg)
                if ok(cand):
                    return cand
        return want

    def reset_flags(self):
        """Dọn cờ chuyển cảnh/hội thoại và đặt thời gian chờ ngắn cho cổng sau khi vào khu vực mới."""
        self.hold, self.armed, self.pick, self.block = 0, False, None, None
        self.fade_t, self.fade_to = 0, None
        self.gate_cd, self.talk_cd = 0.8, 0.3

    def push_back(self, toward, msg):
        """Cổng đóng: đưa nhân vật về chỗ đứng an toàn (không đẩy mù vào tường), chờ 1 giây mới xét cổng lại."""
        self.gate_cd = 1.0
        self.player.pos.update(self.safe_pos(toward))
        self.combat.say(msg)

    def reset_quests(self):
        self.quests = {i: {"state": "done" if ZONE_EL[i] in self.mastered else "new", "n": 0, "t": 0, "base": 0}
                       for i in range(5)}

    def new_game(self):
        self.mastered, self.cleared, self.visited, self.seen_intro = set(), set(), set(), False
        self.formation = False
        self.reset_quests()
        save_state(set(), set())

    def save_cleared(self):
        save_state(self.mastered, self.cleared)

    def master_all(self):
        self.mastered = set(range(5))
        self.reset_quests()
        save_mastered(self.mastered)
        self.c.unlocked = set(range(5))
        self.stones = 5
        self.sync_gear()
        self.combat.say("Đã mở khóa cả 5 nguyên tố (test)")

    # ----- vào khu vực -----
    def enter_zone(self, i, spawn=None, first=False):
        self.i = i
        self.c.unlocked = {FIRE} | self.mastered
        self.c.select(self.c.current if self.c.current in self.c.unlocked else FIRE)
        self.player.refill()
        self.player.shield = 0
        self.combat.reset()
        self.combat.floor = CHAPTERS[i][2]
        self.combat.solids = zone_solids(i)

        def backdrop(ui):
            (scene.kingdom(ui) if i == 0 else zone_backdrop(ui, i))
            fx.ambient(ui, sound.FLAVORS[i], pygame.time.get_ticks() / 1000)       # hạt/ánh sáng đặc trưng vương quốc
        self.combat.backdrop = backdrop

        def foreground(ui):
            if i == 0:
                scene.foreground(ui, self.player)
            zone_foreground(ui, self)
        self.combat.foreground = foreground
        self.player.pos.update(self.safe_pos(V(spawn) if spawn else (SPAWN if i else scene.ALTAR)))
        self.reset_flags()
        if i == 0:
            dummy = Dummy()
            dummy.pos.update(scene.DUMMY_POS)
            dummy.sprite = "slime"
            self.combat.enemies = [dummy]
        q = self.quests[i]
        if q["state"] == "active":
            self.start_quest(i)
        self.near_prev, self.ft, self.stones = True, 0, len(self.mastered)
        self.sync_gear()
        self.state = "hub"
        if first:
            self.combat.msg, self.combat.msg_t = "Nguyên tố HỎA đã thức tỉnh!", 3
            self.speak(CHAPTERS[0][5])
        elif i and i not in self.visited:
            self.visited.add(i)
            self.speak(CHAPTERS[i][5])

    def speak(self, lines, then=None):
        def done():
            self.state, self.talk_cd = "hub", 0.2
            if then:
                then()
        self.talk(lines, done)

    # ----- Bậc Thầy và nhiệm vụ -----
    def talk_master(self):
        q, M = self.quests[self.i], MASTERS[self.i]
        st = q["state"]
        if st == "new":
            self.speak(M["ask"], lambda: self.start_quest(self.i))
        elif st == "active":
            self.speak(M["wait"])
        elif st == "ready":
            self.speak(M["report"], self.master_teach)
        else:
            self.speak(M["idle"])

    def talk_sage(self):
        def open_formation():
            self.formation = True
            self.combat.msg, self.combat.msg_t = "Trận Pháp Dịch Chuyển đã mở!", 4
        self.speak(SAGE_FORMATION, open_formation)

    def go(self, target, spawn):
        """Rời khu vực qua cổng: tối dần rồi sang khu vực kế (không dịch chuyển thẳng giữa vương quốc)."""
        if target == 0 and self.i >= 9:
            self.formation = False                 # rút lui khỏi Lãnh Địa: Trận Pháp đóng lại, nhạc trở về nhạc Hỏa
        self.state, self.fade_t, self.fade_to = "fade", 0, (target, V(spawn))
        sound.sfx("gate")

    def interact(self):
        sage = scene.NPCS[0][1]
        if self.i >= 5:
            self.combat.say("Chặng khai phá: hạ hết kẻ địch để mở cổng")
        elif self.i == 0 and len(self.mastered) == 5 and not self.formation and self.player.pos.distance_to(sage) < 110:
            self.talk_sage()
        elif self.player.pos.distance_to(MASTER_POS[self.i]) < 110:
            self.talk_master()
        else:
            for key, pos in npc_list(self.i):                  # E gần NPC phụ: đổi sang câu thoại kế
                if self.player.pos.distance_to(pos) < 90:
                    scene.NPC_OFFSET[key] = scene.NPC_OFFSET.get(key, 0) + 1
                    return
            self.combat.say("Lại gần Bậc Thầy hoặc NPC rồi bấm E")

    def free_pos(self):
        for _ in range(80):
            p = V(random.randint(260, 900), random.randint(200, 500))
            box = pygame.Rect(p.x - 24, p.y - 24, 48, 48)
            if p.distance_to(self.player.pos) > 200 and not any(box.colliderect(r) for r in self.combat.solids):
                return p
        return V(700, 400)

    def spawn(self, cls, sprite, pos=None, color=None):
        e = cls()
        e.pos.update(pos or self.free_pos())
        e.sprite = sprite
        e.color = color or (e.color if cls is Totem else COLORS[ZONE_EL[self.i]])
        self.combat.enemies.append(e)
        return e

    def start_quest(self, i):
        q, kind = self.quests[i], MASTERS[i]["kind"]
        q.update(state="active", n=0, t=0, base=self.combat.cast_count)
        if kind == "kill":
            for k in range(6):
                self.spawn(Enemy if k < 4 else Shooter, "slime" if k < 4 else "mage")
        elif kind == "light":
            for x, y in TOTEMS:
                self.spawn(Totem, "lantern", V(x, y))
        elif kind == "boss":
            b = self.spawn(Boss, "demon")
            b.max_hp = b.hp = 450
            b.name = "Thiết Giáp Vệ"
        self.combat.say("Nhiệm vụ: " + MASTERS[i]["title"])

    def quest_text(self, i):
        q, M = self.quests[i], MASTERS[i]
        if M["kind"] == "boss":
            return "Hạ Thiết Giáp Vệ"
        return f"{q['n']}/{M['goal']}" + (" giây" if M["kind"] == "survive" else "")

    def quest_update(self, dt):
        i, q = self.i, self.quests[self.i]
        if q["state"] != "active":
            return
        kind, goal, E = MASTERS[i]["kind"], MASTERS[i]["goal"], self.combat.enemies
        if kind == "cast":
            q["n"] = min(goal, self.combat.cast_count - q["base"])
        elif kind == "kill":
            q["n"] = goal - sum(1 for e in E if not e.passive)
        elif kind == "light":
            q["n"] = sum(1 for e in E if isinstance(e, Totem) and e.lit)
        elif kind == "boss":
            q["n"] = 0 if any(isinstance(e, Boss) for e in E) else 1
        elif kind == "survive":
            q["t"] += dt
            q["n"] = min(goal, int(q["t"]))
            if int(q["t"] / 5) > int((q["t"] - dt) / 5) or q["t"] == dt:      # mỗi 5 giây một đợt quái đá
                for k in range(3):
                    self.spawn(Enemy if k < 2 else Shooter, "slime" if k < 2 else "mage")
        if q["n"] >= goal:
            sound.sfx("quest")
            q["state"], self.near_prev = "ready", False      # đang đứng gần Bậc Thầy thì báo cáo ngay
            self.combat.enemies = [e for e in E if e.passive and not isinstance(e, Totem)]
            self.combat.bullets.clear()
            self.combat.msg, self.combat.msg_t = "Nhiệm vụ hoàn thành! Về gặp Bậc Thầy", 3

    def quest_cheat(self):
        q = self.quests[self.i]
        if q["state"] in ("new", "active"):
            q["state"] = "ready"
            self.combat.enemies = [e for e in self.combat.enemies if type(e) is Dummy]
            self.combat.say("Nhiệm vụ hoàn thành (test)")
        elif q["state"] == "ready":
            self.master_teach()
        else:
            self.open_map()

    def master_teach(self):
        i = self.i
        el = ZONE_EL[i]
        self.quests[i]["state"] = "done"
        self.mastered.add(el)
        save_mastered(self.mastered)
        self.c.unlocked = {FIRE} | self.mastered
        self.c.select(el)
        self.stones = len(self.mastered)
        self.player.refill()
        self.sync_gear()
        self.state, self.fx_t, self.fx_el = "fx", 0, el
        sound.sfx("awaken")
        self.combat.msg_t = 0                      # xóa thông báo cũ để không chồng lên hiệu ứng

    def world_tick(self, dt):
        self.gate_cd -= dt
        if self.i >= 5:
            return self.stage_tick(dt)
        self.quest_update(dt)
        self.talk_cd -= dt
        p, i = self.player.pos, self.i
        near = p.distance_to(MASTER_POS[i]) < 80
        if not near:
            self.near_prev = False
        elif (not self.near_prev and self.talk_cd <= 0 and self.state == "hub"
              and self.quests[i]["state"] in ("new", "ready")):
            self.near_prev = True                  # chỉ tự nói chuyện lúc vừa bước vào vùng gần
            self.talk_master()
        if i == 0:                                 # Hiền giả: đủ Ngũ Hành thì mở Trận Pháp
            near_sage = p.distance_to(scene.NPCS[0][1]) < 90
            if not near_sage:
                self.sage_near = False
            elif (not self.sage_near and len(self.mastered) == 5 and not self.formation and self.state == "hub"):
                self.sage_near = True
                self.talk_sage()
            if self.formation and self.gate_cd <= 0 and p.distance_to(scene.ALTAR) < 34:
                self.go(9, SPAWN)                  # Trận Pháp dịch chuyển tới Lãnh Địa Ma Vương
                return
        if self.gate_cd > 0:
            return
        if i <= 3 and p.distance_to(EAST) < 40:    # cổng đông: sang chặng khai phá kế tiếp
            if ZONE_EL[i] in self.mastered:
                self.go(FRONT_AFTER[i], SPAWN)
            else:
                self.push_back(V(EAST.x - 100, 380), "Cổng đóng: hoàn thành nhiệm vụ của Bậc Thầy trước")
        elif i >= 1 and p.distance_to(PORTAL) < 38:
            self.go(FRONT_BEFORE[i], SPAWN_E)      # cổng tây: quay lại chặng khai phá trước

    # ----- bản đồ du hành -----
    def open_map(self):
        self.state, self.map_from, self.map_note = "map", self.i, ""
        self.pick, self.hold, self.block = None, 0, "entry"

    def close_map(self):
        self.state = "hub"
        self.player.pos.update(scene.GATE.x - 90, 380) if self.i == 0 else self.player.pos.update(SPAWN)

    def map_items(self):
        names = {"new": "chưa nhận", "active": "đang làm", "ready": "chờ báo cáo", "done": "đã học"}
        rows = []
        for i in range(12):
            if i <= 4:
                tail = f" ({NAMES[ZONE_EL[i]]}) - {names[self.quests[i]['state']]}"
            else:
                tail = " - đã vượt" if i in self.cleared else ""
            rows.append((f"{CHAPTERS[i][0]}{tail}" + (" [đây]" if i == self.map_from else ""), i))
        return rows

    def travel(self, target):
        """Dịch chuyển nhanh (chỉ để test): bấm T."""
        if target == self.map_from:
            self.close_map()
        elif target <= 4:
            self.enter_zone(target, V(scene.GATE.x - 90, 380) if target == 0 else None)
        else:
            self.enter_stage(target)

    def map_update(self, dt, gesture):
        seen = gesture.confirmed
        if self.block == "entry":
            self.block = seen
        if seen != self.block:
            self.block = None
        target = EL_ZONE.get(seen) if self.block is None and seen is not None else None
        self.hold = self.hold + dt if target is not None and target == self.pick else 0
        self.pick = target
        if self.hold >= 0.9:
            self.hold = 0
            self.travel(target)
