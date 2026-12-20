"""Chặng khai phá giữa các vương quốc, Lãnh địa Ma Vương, Lâu đài (2 Tinh Anh) và Phòng Boss."""
import math
import random
import pygame
import art
import fx
import scene
import sound
from config import *
from enemies import Enemy, Shooter, Elite
from story import CHAPTERS, DemonKing

PORTAL, EAST = V(84, 380), V(905, 380)                 # cổng phía tây (quay lại) / phía đông (đi tiếp)
SPAWN, SPAWN_E = V(150, 380), V(815, 380)              # xuất hiện khi đi sang đông / khi đi về tây
BORDER = [pygame.Rect(20, 100, 960, 64), pygame.Rect(20, 100, 36, 480),
          pygame.Rect(944, 100, 36, 480), pygame.Rect(20, 536, 960, 44)]
SOLID2 = {"dead": (-12, -8, 24, 20), "boulder": (-22, -14, 44, 28), "scrap": (-20, -12, 40, 24),
          "spike": (-14, -10, 28, 20), "pillar": (-12, -18, 24, 36), "throne": (-30, -24, 60, 48)}
DPS = {"thorn": 9, "lava": 14, "vent": 12, "crack": 8}   # sát thương mỗi giây của bẫy; mud chỉ làm chậm
THEMES = {
    "dead": dict(floor=(54, 50, 46), var=8, border=(24, 22, 24), blob=((40, 36, 36), (62, 56, 54)), fog=(120, 120, 135)),
    "swamp": dict(floor=(40, 66, 54), var=7, border=(20, 38, 32), blob=((32, 58, 46), (58, 98, 74)), fog=(120, 175, 145)),
    "canyon": dict(floor=(116, 86, 62), var=10, border=(58, 42, 32), blob=((92, 70, 52), (132, 104, 80))),
    "scrap": dict(floor=(104, 84, 66), var=6, tiles=True, grout=(74, 58, 44), border=(44, 38, 34), blob=((74, 60, 48), (112, 92, 72))),
    "demon": dict(floor=(62, 30, 38), var=8, border=(28, 12, 18), blob=((46, 20, 26), (86, 40, 46)), fog=(160, 50, 60)),
    "castle": dict(floor=(54, 40, 74), var=5, tiles=True, grout=(30, 22, 46), border=(30, 22, 46), bricks=True),
    "throne": dict(floor=(48, 24, 42), var=5, tiles=True, grout=(26, 12, 24), border=(24, 10, 22), bricks=True)}
# ---- MỘT cơ chế vùng đệm phiêu lưu dùng chung ("frontier"): chỉ khác chủ đề môi trường, quái, đích đến ----
# Bố cục (vật cản + bẫy) tự sinh theo chủ đề, luôn chừa sẵn "làn đi" ở giữa để không bao giờ kẹt đường.
DECOR = {"dead": (["dead"], "thorn"), "swamp": (["boulder", "reed"], "mud"), "canyon": (["boulder"], "crack"),
         "scrap": (["scrap"], "vent"), "demon": (["spike"], "lava")}
LANE = pygame.Rect(100, 335, 800, 90)
FRONTIERS = [   # id, kind (wilds: nối hai vương quốc | domain: ngoài Lãnh địa), west/east = nơi đi tới
    dict(id=5, kind="wilds", theme="dead", tint=(170, 70, 190), west=0, east=1, waves=[(3, 2), (4, 2)],
         mob=("slime", "mage", (130, 90, 150)), motto="Cây khô thì thầm tên kẻ sắp ngã xuống"),
    dict(id=6, kind="wilds", theme="swamp", tint=(90, 200, 130), west=1, east=2, waves=[(4, 2), (3, 3)],
         mob=("slime", "mage", (80, 150, 110)), motto="Bước sai một nhịp, bùn sẽ nuốt lấy chân"),
    dict(id=7, kind="wilds", theme="canyon", tint=(255, 170, 80), west=2, east=3, waves=[(4, 3), (5, 2)],
         mob=("slime", "mage", (170, 120, 80)), motto="Đá nứt kêu răng rắc, đường hẹp không lối lui"),
    dict(id=8, kind="wilds", theme="scrap", tint=(255, 150, 60), west=3, east=4, waves=[(5, 3), (4, 4)],
         mob=("slime", "mage", (170, 110, 70)), motto="Sắt gỉ rên rỉ, hơi nóng phun từ lòng đất"),
    dict(id=9, kind="domain", theme="demon", tint=(255, 70, 70), west=0, east=10, waves=[(5, 3), (4, 4)],
         mob=("guard", "pmage", (190, 60, 70)), motto="Bầu trời đỏ như máu, quân lính đã chờ sẵn")]


def frontier(sp):
    rng, (kinds, hz_kind) = random.Random(sp["id"] * 101), DECOR[sp["theme"]]
    layout, boxes = [], []
    for _ in range(400):
        if len(layout) >= 7:
            break
        k, x, y = rng.choice(kinds), rng.randrange(260, 840), rng.randrange(200, 510)
        dx, dy, w, h = SOLID2.get(k, (-10, -10, 20, 20))
        box = pygame.Rect(x + dx, y + dy, w, h).inflate(72, 72)
        if not box.colliderect(LANE) and not any(box.colliderect(b) for b in boxes):
            boxes.append(box)
            layout.append((k, x, y))
    hazards = []
    for _ in range(200):
        if len(hazards) >= 2:
            break
        w, h = rng.randrange(110, 150), rng.randrange(50, 90)
        x, y = rng.randrange(250, 780), rng.randrange(200, 450)
        r = pygame.Rect(x, y, w, h)
        if not any(r.colliderect(b) for b in boxes) and not any(r.colliderect(pygame.Rect(*q[1:5])) for q in hazards):
            hazards.append((hz_kind, x, y, w, h))
    return dict(sp, name=CHAPTERS[sp["id"]][0], layout=layout, hazards=hazards)


STAGES = {f["id"]: frontier(f) for f in FRONTIERS}
STAGES[10] = dict(kind="castle", name=CHAPTERS[10][0], motto="Hai tinh anh canh giữ cửa phòng chủ nhân", theme="castle",
                  tint=(180, 90, 255), west=None, east=11, waves=[],
                  layout=[("pillar", 330, 260), ("pillar", 330, 500), ("pillar", 560, 260), ("pillar", 560, 500)], hazards=[])
STAGES[11] = dict(kind="boss", name=CHAPTERS[11][0], motto="Phá giáp bóng tối bằng combo Ngũ Hành", theme="throne",
                  tint=(255, 80, 120), west=None, east=None, waves=[],
                  layout=[("pillar", 260, 250), ("pillar", 260, 500), ("pillar", 760, 250), ("pillar", 760, 500), ("throne", 900, 380)],
                  hazards=[])
FRONT_AFTER = {f["west"]: f["id"] for f in FRONTIERS if f["kind"] == "wilds"}     # vương quốc -> chặng phía đông
FRONT_BEFORE = {f["east"]: f["id"] for f in FRONTIERS if f["kind"] == "wilds"}    # vương quốc -> chặng phía tây
THEME_FX = {"dead": "dead", "swamp": "water", "canyon": "earth", "scrap": "metal", "demon": "dark", "castle": "dark", "throne": "dark"}
_BUILT, _FOG = {}, {}


def stage_solids(i):
    S = STAGES[i]
    out = list(BORDER)
    for side, pos in (("west", PORTAL), ("east", EAST)):
        if S[side] is not None:
            out += [pygame.Rect(pos.x - 15, pos.y + dy - 15, 30, 30) for dy in (-58, 58)]
    for o in S["layout"]:
        if o[0] in SOLID2:
            dx, dy, w, h = SOLID2[o[0]]
            out.append(pygame.Rect(o[1] + dx, o[2] + dy, w, h))
    return out


def build_stage(i):
    if i in _BUILT:
        return _BUILT[i]
    S = STAGES[i]
    T, rng, low = THEMES[S["theme"]], random.Random(i * 17), pygame.Surface((240, 120))
    P = lambda c, x, y, w, h: pygame.draw.rect(low, c, (x, y, w, h))
    C = lambda c, x, y, r: pygame.draw.circle(low, c, (x, y), r)
    fr, fg, fb = T["floor"]
    if T.get("tiles"):
        for iy in range(10):
            for ix in range(20):
                v = rng.randint(-T["var"], T["var"])
                P((fr + v, fg + v, fb + v), ix * 12, iy * 12, 12, 12)
                P(T["grout"], ix * 12 + 11, iy * 12, 1, 12)
                P(T["grout"], ix * 12, iy * 12 + 11, 12, 1)
    else:
        for by in range(0, 120, 3):
            for bx in range(0, 240, 3):
                v = rng.randint(-T["var"], T["var"])
                P((fr + v, fg + v, fb + v), bx, by, 3, 3)
    borders = [(0, 0, 240, 16), (0, 0, 9, 120), (231, 0, 9, 120), (0, 109, 240, 11)]
    for r in borders:
        P(T["border"], *r)
        if T.get("bricks"):
            for yy in range(r[1], r[1] + r[3], 4):
                P(T["grout"], r[0], yy + 3, r[2], 1)
                for xx in range(r[0] + (yy // 4 % 2) * 4, r[0] + r[2], 8):
                    P(T["grout"], xx, yy, 1, 3)
        else:
            for _ in range(r[2] * r[3] // 45):
                x, y = rng.randrange(r[0], r[0] + r[2]), rng.randrange(r[1], r[1] + r[3])
                C(T["blob"][0], x, y, 6)
                C(T["blob"][1], x - 1, y - 2, 4)
    if S["theme"] == "demon":                                  # đường chân trời lâu đài với cửa sổ đỏ
        for k in range(9):
            x, h = k * 27 + rng.randint(0, 8), rng.randint(6, 14)
            P((18, 8, 22), x, 16 - h, 14, h)
            P((255, 80, 60), x + 5, 16 - h + 3, 2, 2)
    P((8, 6, 10), 0, 16, 240, 1)
    if i == 10:                                                # thảm đỏ tới cửa phòng Boss
        P((206, 170, 70), 10, 62, 220, 15)
        P((110, 24, 52), 11, 63, 218, 13)
    if i == 11:                                                # vòng ma pháp trấn thủ
        pygame.draw.circle(low, (170, 30, 70), (120, 70), 28, 1)
        pygame.draw.circle(low, (170, 30, 70), (120, 70), 20, 1)
        pts = [(120 + int(28 * math.sin(a * 1.2566)), 70 - int(28 * math.cos(a * 1.2566))) for a in range(5)]
        for a in range(5):
            pygame.draw.line(low, (170, 30, 70), pts[a], pts[(a + 2) % 5], 1)
    hazards, lights, vents = [], [], []
    for kind, x, y, w, h in S.get("hazards", []):
        lx, ly, lw, lh = (x - 20) // 4, (y - 100) // 4, w // 4, h // 4
        P({"thorn": (52, 18, 62), "mud": (62, 58, 34), "crack": (36, 26, 24), "vent": (48, 50, 58), "lava": (196, 52, 16)}[kind], lx, ly, lw, lh)
        for _ in range(lw * lh // 6):
            px, py = rng.randrange(lx, lx + lw), rng.randrange(ly, ly + lh)
            if kind == "thorn":
                P((170, 80, 190), px, py, 1, 2)
            elif kind == "mud":
                P((98, 90, 50), px, py, 2, 1)
            elif kind == "lava":
                P((252, 150, 40), px, py, 2, 1)
        if kind == "crack":
            px, py = lx, ly + lh // 2
            while px < lx + lw:
                nx, ny = px + rng.randint(3, 6), ly + lh // 2 + rng.randint(-3, 3)
                pygame.draw.line(low, (255, 140, 40), (px, py), (nx, ny), 1)
                px, py = nx, ny
        elif kind == "vent":
            for k in range(0, lh, 3):
                P((26, 28, 34), lx, ly + k, lw, 1)
            vents.append((x + w // 2, y + h // 2))
        if kind in ("lava", "vent"):
            lights.append((x + w // 2, y + h // 2))
        hazards.append((pygame.Rect(x, y, w, h), kind))
    for k, x, y in [(o[0], o[1], o[2]) for o in S["layout"]]:
        cx, cy = (x - 20) // 4, (y - 100) // 4
        if k == "dead":
            P((40, 32, 30), cx - 1, cy - 12, 3, 14)
            for dx, dy in ((-5, -16), (5, -17), (-3, -19), (4, -13)):
                pygame.draw.line(low, (40, 32, 30), (cx, cy - 8), (cx + dx, cy + dy), 1)
        elif k == "boulder":
            C((82, 72, 64), cx, cy, 6)
            C((112, 100, 88), cx - 1, cy - 1, 5)
            C((140, 126, 110), cx - 2, cy - 3, 2)
        elif k == "reed":
            for dx in (-3, 0, 3):
                P((96, 140, 76), cx + dx, cy - 6, 1, 7)
                P((150, 120, 60), cx + dx, cy - 8, 1, 2)
        elif k == "scrap":
            P((130, 70, 40), cx - 6, cy - 3, 12, 6)
            P((176, 104, 58), cx - 6, cy - 3, 12, 1)
            P((90, 50, 30), cx - 2, cy - 8, 4, 5)
        elif k == "spike":
            for dx in (-4, 0, 4):
                pygame.draw.polygon(low, (22, 10, 18), [(cx + dx - 2, cy + 3), (cx + dx, cy - 9), (cx + dx + 2, cy + 3)])
            P((150, 40, 50), cx - 4, cy + 3, 9, 1)
        elif k == "pillar":
            P((84, 60, 110), cx - 3, cy - 10, 6, 14)
            P((126, 96, 160), cx - 3, cy - 10, 2, 14)
            P((126, 96, 160), cx - 4, cy - 12, 8, 3)
            C((200, 120, 255), cx, cy - 14, 2)
            lights.append((x, y - 30))
        elif k == "throne":
            P((50, 16, 30), cx - 12, cy - 10, 24, 20)
            P((160, 30, 50), cx - 8, cy - 4, 16, 10)
            P((86, 24, 44), cx - 14, cy - 15, 6, 12)
            P((86, 24, 44), cx + 8, cy - 15, 6, 12)
            lights.append((x, y))
    _BUILT[i] = (pygame.transform.scale(low, (960, 480)).convert(), hazards, lights, vents)
    return _BUILT[i]


def fog_layer(color):
    if color not in _FOG:
        g, rng = pygame.Surface((960, 200), pygame.SRCALPHA), random.Random(3)
        for _ in range(16):
            pygame.draw.ellipse(g, (*color, 34), (rng.randrange(0, 860), rng.randrange(0, 120), rng.randrange(120, 260), rng.randrange(40, 90)))
        _FOG[color] = g
    return _FOG[color]


def stage_backdrop(ui, i):
    s, d, t = ui.s, pygame.draw, pygame.time.get_ticks() / 1000
    surf, hazards, _, vents = build_stage(i)
    s.blit(surf, ARENA.topleft)
    for k, (x, y) in enumerate(vents):                      # hơi nước phun từ khe
        for j in range(6):
            q = (t * 0.9 + j / 6 + k * 0.3) % 1
            d.circle(s, (210, 210, 220), (x + 8 * math.sin(j * 2 + t), y - q * 70), int(3 + q * 7), 1)
    fx.ambient(ui, THEME_FX[STAGES[i]["theme"]], t)
    fog = THEMES[STAGES[i]["theme"]].get("fog")
    if fog:
        off = int(t * 14) % 960
        for yy in (150, 380):
            s.blit(fog_layer(fog), (ARENA.left - off, yy))
            s.blit(fog_layer(fog), (ARENA.left - off + 960, yy))
    for k in range(8):                                      # tàn đóm lơ lửng theo màu chặng
        d.circle(s, STAGES[i]["tint"], (120 + (k * 97) % 780 + 14 * math.sin(t * 0.6 + k), 200 + (k * 53) % 280 + 8 * math.sin(t * 0.9 + k)), 1)
    S = STAGES[i]
    for side, pos in (("west", PORTAL), ("east", EAST)):    # trụ cổng
        if S[side] is not None:
            for dy in (-58, 58):
                post = pygame.Rect(pos.x - 15, pos.y + dy - 15, 30, 30)
                d.rect(s, (104, 98, 132), post)
                d.rect(s, (60, 54, 84), post, 3)
                d.circle(s, S["tint"], post.center, 5)


def stage_foreground(ui, game):
    s, d, t, i = ui.s, pygame.draw, pygame.time.get_ticks() / 1000, game.i
    S, st = STAGES[i], game.stage
    s.set_clip(ARENA)
    fx.overlay(ui, THEME_FX[S["theme"]], t)
    for k, (x, y) in enumerate(build_stage(i)[2]):
        s.blit(scene.glows(S["tint"])[int(1 + math.sin(t * 7 + k * 1.9))], (x - 55, y - 55), special_flags=pygame.BLEND_RGB_ADD)
    for side, pos in (("west", PORTAL), ("east", EAST)):
        target = S[side]
        if target is None:
            continue
        opened = side == "west" or st["done"]
        if opened:
            for k in range(5):
                r = 40 - k * 6 + 2 * math.sin(t * 4 + k)
                d.ellipse(s, COLORS[KEY_ORDER[k]], (pos.x - r * 0.6, pos.y - r, r * 1.2, r * 2), 3)
        else:
            d.ellipse(s, (34, 30, 52), (pos.x - 30, pos.y - 50, 60, 100))
            d.ellipse(s, (120, 110, 150), (pos.x - 30, pos.y - 50, 60, 100), 3)
            ui.text("Phong tỏa", (pos.x, pos.y), (230, 150, 150), center=True)
        label = ("← " if side == "west" else "") + CHAPTERS[target][0] + (" →" if side == "east" else "")
        ui.text(label, (pos.x + 70 if side == "west" else pos.x - 50, pos.y + 78 if side == "west" else pos.y - 96), (255, 220, 120), center=True)
    if game.ft < 3.0 and game.state in ("hub", "talk"):     # tấm biển tên chặng
        ui.text(S["name"].upper(), (ARENA.centerx, 232), S["tint"], True, True)
        ui.text(S["motto"], (ARENA.centerx, 262), (235, 235, 235), center=True)
    live = sum(1 for e in game.combat.enemies if not e.passive)
    panel = pygame.Rect(ARENA.right - 282, ARENA.top + 8, 274, 56)
    d.rect(s, (14, 12, 26), panel)
    d.rect(s, S["tint"], panel, 2)
    kind = S["kind"]
    if len(game.mastered) == 5 and st["done"] and kind == "wilds":
        head, body = "Mục tiêu", "Về Vương Quốc Hỏa gặp Hiền giả"
    elif st["done"]:
        head, body = "Đường đã mở!", "Đi tiếp qua cổng phía đông"
    elif kind == "castle":
        head, body = "Hạ 2 Tinh Anh", f"Còn {live} kẻ địch"
    elif kind == "boss":
        head, body = "Phòng Boss", "Hạ Ma Vương!"
    else:
        head, body = "Vượt thử thách", f"Đợt {min(st['wave'], len(S['waves']))}/{len(S['waves'])} - còn {live} kẻ địch"
    ui.text(head, (panel.x + 8, panel.y + 5), (255, 220, 120))
    ui.text(body, (panel.x + 8, panel.y + 29))
    s.set_clip(None)


class StageMixin:
    def enter_stage(self, i, spawn=None):
        self.i = i
        self.c.unlocked = ({FIRE} | self.mastered) if i < 9 else set(range(5))
        self.c.select(self.c.current if self.c.current in self.c.unlocked else FIRE)
        self.player.refill()
        self.player.shield = self.player.slow = 0
        self.combat.reset()
        self.combat.floor = CHAPTERS[i][2]
        self.combat.solids = stage_solids(i)
        self.combat.backdrop = lambda ui: stage_backdrop(ui, i)
        self.combat.foreground = lambda ui: stage_foreground(ui, self)
        self.player.pos.update(self.safe_pos(V(spawn) if spawn else SPAWN))
        self.reset_flags()
        self.stage = dict(wave=0, delay=0.8, done=i in self.cleared, spawned=False)
        self.near_prev, self.ft, self.stones = True, 0, len(self.mastered)
        self.sync_gear()
        self.state = "hub"
        if i not in self.visited:
            self.visited.add(i)
            self.speak(CHAPTERS[i][5])

    def spawn_wave(self, i, w):
        S = STAGES[i]
        melee, ranged = S["waves"][w]
        m, r, col = S["mob"]
        for k in range(melee + ranged):
            self.spawn(Enemy if k < melee else Shooter, m if k < melee else r, color=col)

    def stage_done(self, i):
        self.stage["done"] = True
        self.combat.bullets.clear()
        if STAGES[i]["kind"] == "wilds":
            self.cleared.add(i)
            self.save_cleared()
        self.combat.msg, self.combat.msg_t = "Đường phía trước đã mở!", 3
        sound.sfx("quest")

    def stage_tick(self, dt):
        i, st, S, p = self.i, self.stage, STAGES[self.i], self.player
        box = pygame.Rect(p.pos.x - 12, p.pos.y - 12, 24, 24)
        for rect, kind in build_stage(i)[1]:                 # bẫy: gây sát thương hoặc làm chậm
            if box.colliderect(rect):
                if kind == "mud":
                    p.slow = 0.15
                else:
                    p.hurt(DPS[kind] * dt)
        live = [e for e in self.combat.enemies if not e.passive]
        kind = S["kind"]
        if not st["done"]:
            if kind in ("wilds", "domain"):
                if not live:
                    st["delay"] -= dt
                    if st["delay"] <= 0:
                        if st["wave"] < len(S["waves"]):
                            self.spawn_wave(i, st["wave"])
                            st["wave"] += 1
                            st["delay"] = 1.2
                        else:
                            self.stage_done(i)
            elif kind == "castle":
                if not st["spawned"]:                        # 2 quái tinh anh canh cửa phòng Boss
                    st["spawned"] = True
                    sound.sfx("elite")
                    for y in (300, 460):
                        self.spawn(Elite, "demon", V(720, y), (230, 170, 50))
                elif not live:
                    self.stage_done(i)
            elif kind == "boss":
                if not st["spawned"]:
                    st["spawned"] = True
                    sound.sfx("boss")
                    b = self.spawn(DemonKing, "demon", V(720, 380), (190, 40, 60))
                    b.max_hp = b.hp = 1400
                    b.name = "Ma Vương - phá giáp bằng combo!"
                elif not live:
                    st["done"] = True
                    self.talk(CHAPTERS[11][6], self.finish)   # hạ Ma Vương -> chiến thắng
                    return
        for side, pos, spawn in (("west", PORTAL, SPAWN_E), ("east", EAST, SPAWN)):
            if S[side] is not None and self.gate_cd <= 0 and p.pos.distance_to(pos) < 40:
                if side == "west" or st["done"]:
                    self.go(S[side], spawn)
                else:
                    self.push_back(V(EAST.x - 100, 380), "Hạ hết kẻ địch để mở đường!")
                return
