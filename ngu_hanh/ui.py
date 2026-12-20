import art
import asset_loader as A
from player import SLOTS
import math
import time
import pygame
from config import *
from enemies import Boss


class UI:
    def __init__(self, screen):
        self.s = screen
        self.font = pygame.font.SysFont("segoeui,arial,dejavusans", 17)
        self.small = pygame.font.SysFont("segoeui,arial,dejavusans", 12)
        self.big = pygame.font.SysFont("segoeui,arial,dejavusans", 32, bold=True)

    def text(self, msg, pos, color=(235, 235, 235), big=False, center=False):
        img = (self.big if big else self.font).render(msg, True, color)
        self.s.blit(img, img.get_rect(center=pos) if center else pos)

    def bar(self, x, y, w, ratio, color):
        pygame.draw.rect(self.s, (60, 60, 70), (x, y, w, 14))
        pygame.draw.rect(self.s, color, (x, y, w * max(0, min(1, ratio)), 14))

    def draw(self, p, combat, ctrl, wave, banner):
        s, d = self.s, pygame.draw
        s.fill((18, 20, 28))
        d.rect(s, combat.floor, ARENA)
        for x in range(ARENA.left, ARENA.right, 48):
            for y in range(ARENA.top, ARENA.bottom, 48):
                d.rect(s, [c + 8 for c in combat.floor], (x + 6, y + 6, 6, 6))
        if combat.backdrop:
            combat.backdrop(self)
        for pos, r, _ in combat.zones:
            self.zone(pos, r)
        for pos, r, color, life in combat.fx:
            self.ring_fx(pos, r, color, life)
        for orb in combat.orbs:
            if not A.draw(s, "vien_mana", "orb", orb, scale=2, phase=(id(orb) % 9) * 0.1):
                d.circle(s, (90, 180, 255), orb, 5)
        for e in combat.enemies:
            if isinstance(e, Boss) and e.windup > 0:
                d.line(s, (255, 60, 60), e.pos, e.pos + e.aim * 360, 6)
            self.enemy(e)
            if e.mark_t > 0:
                d.circle(s, COLORS[e.mark], e.pos, e.radius + 5, 3)
            if e.elite:                                     # Tinh Anh: vòng vàng + thanh máu riêng
                d.circle(s, (255, 210, 80), e.pos, e.radius + 8, 3)
                self.bar(e.pos.x - 30, e.pos.y - e.radius - 22, 60, e.hp / e.max_hp, (230, 170, 50))
                label = self.small.render("TINH ANH", True, (255, 210, 80))
                s.blit(label, label.get_rect(center=(e.pos.x, e.pos.y - e.radius - 30)))
            elif isinstance(e, Boss):
                self.text(e.name, (W // 2, 112), center=True)
                self.bar(250, 126, 500, e.hp / e.max_hp, (220, 50, 70))
            elif not e.nobar:
                self.bar(e.pos.x - 18, e.pos.y - 28, 36, e.hp / e.max_hp, (220, 70, 70))
        for v in combat.sprites:                            # hiệu ứng kỹ năng nằm DƯỚI hero
            if not v.get("over"):
                self.sprite_fx(v, p)
        if combat.flame > 0:
            A.draw(s, A.FLAME, "", p.pos, scale=3, angle=self.angle(combat.flame_aim), origin=3)
        for shot in combat.shots:
            self.shot(shot)
        for pos, _ in combat.bullets:
            if not A.draw(s, "dan_quai", "bullet", pos, scale=2, phase=(id(pos) % 5) * 0.1):
                d.circle(s, (255, 120, 200), pos, 6)
        self.hero(p, ctrl.current)
        self.draw_joystick(p)
        if p.shield > 0:
            self.shield(p)
        for v in combat.sprites:                            # hiệu ứng bám hero nằm TRÊN hero
            if v.get("over"):
                self.sprite_fx(v, p)
        t = combat.target()
        if t:
            d.circle(s, (255, 255, 255), t.pos, t.radius + 11, 1)
            for off in (V(1, 0), V(-1, 0), V(0, 1), V(0, -1)):
                d.line(s, (255, 255, 255), t.pos + off * (t.radius + 5), t.pos + off * (t.radius + 17), 2)

        if combat.foreground:
            combat.foreground(self)
        stats = [("HP", p.hp, MAX_HP, (210, 60, 60)), ("Giáp", p.armor, MAX_ARMOR, (160, 160, 170)),
                 ("Mana", p.mana, MAX_MANA, (60, 130, 230))]
        for i, (name, value, top, color) in enumerate(stats):
            self.bar(20, 8 + i * 22, 220, value / top, color)
            self.text(f"{name} {max(0, int(value))}/{top}", (250, 4 + i * 22))
        for n, el in enumerate(KEY_ORDER):                 # danh sách nguyên tố dưới thanh Mana
            r = pygame.Rect(20 + n * 76, 72, 72, 24)
            have, using = el in ctrl.unlocked, el == ctrl.current and ctrl.selected
            col = COLORS[el] if have else (75, 75, 88)
            if using:
                d.rect(s, col, r)
            d.rect(s, col, r, 2)
            badge = "huy_hieu_24_chon" if using else "huy_hieu_24" if have else "huy_hieu_24_khoa"
            cx = r.centerx
            if A.draw(s, "icon/" + A.EL[el], badge, (r.x + 13, r.centery), scale=1):   # huy hiệu 24px đúng chiều cao ô
                cx = r.x + 24 + (r.w - 24) // 2
            self.text(f"{n + 1} {NAMES[el]}" if have else "? ???", (cx, r.centery), (20, 20, 30) if using else col, center=True)
        self.top_right(p, ctrl, wave)
        self.hud(ctrl, combat, t)
        if combat.msg_t > 0:
            self.text(combat.msg, (W // 2, 170), (255, 235, 120), True, True)
        if banner:
            self.text(banner, (W // 2, H // 2), (255, 220, 120), True, True)

    def hand(self, cx, cy, pose, color, k=1.0):
        """Biểu tượng bàn tay: số vạch = số ngón duỗi, không vạch = nắm đấm. k = tỉ lệ thu nhỏ."""
        pygame.draw.rect(self.s, color, (cx - 17 * k, cy, 34 * k, 20 * k), border_radius=max(1, int(6 * k)))
        for i in range(pose):
            pygame.draw.rect(self.s, color, (cx - 17 * k + i * 7 * k, cy - 20 * k, 5 * k, 22 * k), border_radius=max(1, int(2 * k)))
        if not pose:
            for i in range(4):
                pygame.draw.circle(self.s, color, (cx - 12 * k + i * 8 * k, cy), max(2, int(5 * k)))

    def box(self, rect, color):
        pygame.draw.rect(self.s, (24, 22, 38), rect)
        pygame.draw.rect(self.s, color, rect, 4)

    def hud(self, ctrl, combat, target):
        """Cụm kết ấn 1-000: ô nguyên tố hiện tại + 3 ô tiến trình kết ấn."""
        s, now, grey = self.s, time.monotonic(), (100, 100, 115)
        color = COLORS[ctrl.current] if ctrl.selected else grey
        self.box((270, 590, 150, 76), color)
        self.text(NAMES[ctrl.current] if ctrl.selected else "Chọn hệ", (345, 618), color, True, True)
        self.text("đang dùng" if ctrl.selected else "giơ 1-5 ngón", (345, 650), center=True)
        casting = now < ctrl.flash[1]
        done = ctrl.flash[0] if casting else ctrl.seq
        seqs = [tuple(q) for q in SEQUENCES[ctrl.current]]
        part = () if casting else tuple(ctrl.seq)
        alive = [q for q in seqs if q[:len(part)] == part] or seqs          # các chuỗi còn khớp với những gì đã làm
        dim = [int(c * 0.45) for c in color]
        for i in range(3):
            x, lit = 440 + i * 100, i < len(done)
            self.box((x, 590, 90, 76), color if lit else grey)
            if lit:
                self.hand(x + 45, 624, done[i], color)
            elif ctrl.selected and not casting:                              # gợi ý mờ: động tác cần làm ở bước này
                nxt = sorted({q[i] for q in alive})
                if len(nxt) == 1:
                    self.hand(x + 45, 624, nxt[0], dim)
                elif i == len(part):                                         # bước kế tiếp có 2 lựa chọn: hai biểu tượng nhỏ
                    for j, pz in enumerate(nxt):
                        self.hand(x + 45 + (j * 2 - 1) * 20, 628, pz, dim, 0.62)
                else:
                    self.text("?", (x + 45, 628), grey, True, True)
            else:
                self.text(str(i + 1), (x + 45, 628), grey, True, True)
        if ctrl.seq:
            pygame.draw.rect(s, (60, 60, 70), (440, 670, 290, 6))
            pygame.draw.rect(s, color, (440, 670, 290 * max(0, ctrl.seq_until - now) / STEP_TIMEOUT, 6))
        if target and target.mark_t > 0:
            self.text(f"Dính {NAMES[target.mark]}", (750, 596), COLORS[target.mark])
            self.bar(750, 620, 100, target.mark_t / COMBO_TIME, COLORS[target.mark])
            tips = [(b, n) for (a, b), n in COMBOS.items() if a == target.mark and b in ctrl.unlocked]
            for i, (b, n) in enumerate(tips[:2]):
                self.text(f"{KEY_ORDER.index(b) + 1} {NAMES[b]} → {n}", (750, 642 + i * 18))
        if ctrl.selected:
            for k, (seq, (name, cost)) in enumerate(zip(seqs, SKILLS[ctrl.current])):
                on = seq[:len(part)] == part                                 # chuỗi còn khớp thì sáng, hết khớp thì mờ
                self.text(f"{seal_text(seq)}: {name} ({cost})", (W // 2 + (k * 2 - 1) * 215, 564), color if on else (95, 95, 110), center=True)
        if now < ctrl.notice[1] and ctrl.notice[0]:
            self.text(ctrl.notice[0], (W // 2, 536), (255, 130, 130), center=True)
        if combat.last[1] > 0:
            self.text(combat.last[0] + "!", (W // 2, 500), color, True, True)

    def top_right(self, p, ctrl, title):
        """Dải trên cùng, bên phải cụm HP/Giáp/Mana: Avatar | 4 ô Trang bị | tên chương."""
        s, d = self.s, pygame.draw
        color = COLORS[ctrl.current] if ctrl.selected else (110, 110, 125)
        av = pygame.Rect(420, 4, 96, 92)                                   # Avatar
        d.rect(s, (22, 20, 36), av)
        d.circle(s, [c // 5 for c in color], (av.centerx, 38), 30)
        d.circle(s, [c // 2 for c in color], (av.centerx, 38), 30, 2)
        if not A.draw(s, "hero_" + A.EL[ctrl.current], "idle", (av.centerx, 38), scale=3):
            art.draw(s, "hero", (av.centerx, 38), (70, 110, 200), 6)
        d.rect(s, color, av, 4)
        self.text(f"Hệ {NAMES[ctrl.current]}" if ctrl.selected else "Chưa chọn", (av.centerx, 82), color, center=True)
        small = self.small
        for n, (key, label, icon) in enumerate(SLOTS):                      # Trang bị
            r = pygame.Rect(528 + n * 70, 4, 64, 92)
            item = p.equipment.get(key)
            col = item["color"] if item else (70, 70, 84)
            d.rect(s, (24, 22, 38), r)
            d.rect(s, col, r, 2)
            art.draw(s, icon, (r.centerx, 38), col, 4)
            text = small.render(item["name"] if item else label, True, col if item else (120, 120, 135))
            s.blit(text, text.get_rect(center=(r.centerx, 74)))
        head, _, stones = title.partition(" | ")                            # tên chương
        chap, _, name = head.partition(" ")
        for k, line in enumerate((chap + ("  [BẤT TỬ]" if p.god else ""), name, stones)):
            self.text(line, (814, 12 + k * 24), (255, 220, 120) if k == 0 else (235, 235, 235))
    # ------------------------------------------------------------------ vẽ bằng PNG (mỗi hàm tự quay về cách vẽ cũ nếu thiếu ảnh)
    @staticmethod
    def angle(v):
        return math.degrees(math.atan2(-v[1], v[0]))          # góc ngược chiều kim đồng hồ (y màn hình hướng xuống)

    def zone(self, pos, r):
        size = A.fit("vung_bun_nuoc", "zone", r)
        if not (size and A.draw(self.s, "vung_bun_nuoc", "zone", pos, size=size)):
            pygame.draw.circle(self.s, (100, 85, 60), pos, r)

    def ring_fx(self, pos, r, color, life):
        """Vòng hiệu ứng combat.fx = [pos, r, color, life]; bán kính vẽ đúng bằng r thật."""
        c = tuple(color)
        el = COLORS.index(c) if c in COLORS else None
        idx = min(3, max(0, int((0.25 - life) / 0.25 * 4)))
        if el == FIRE and r <= 14:
            key, state = "hieu_ung_no_nho", "lua"
        else:
            key, state = "hieu_ung_vong_no", A.EL[el] if el is not None else "combo_trang"
        size = A.fit(key, state, r)
        if not (size and A.draw(self.s, key, state, pos, idx=idx, size=size)):
            pygame.draw.circle(self.s, color, pos, r, 3)

    def enemy(self, e):
        """Quái/Tinh Anh/Boss/Đèn thiêng: bộ PNG theo e.anim_key, trạng thái theo e.anim_state(); cỡ giữ như art cũ (radius*2.4)."""
        s, key, ok = self.s, getattr(e, "anim_key", None), False
        if key:
            state = e.anim_state()
            base, col = getattr(e, "anim_base", None), tuple(e.color[:3])
            tint = (base, col) if base and col != base else None
            if tint and key == "quai_ban_mage":
                tint += ((255, 120, 200),)                   # giữ nguyên màu cầu phép
            elif tint and key in ("boss_mavuong", "tinh_anh"):
                tint += ((255, 225, 90),)                    # giữ nguyên mắt/ngọc vàng
            ok = A.draw(s, key, state, e.pos, scale=A.px_for(key, state, e.radius * 2.4),
                        flip=e.face < 0 and key == "quai_ban_mage", tint=tint, phase=(id(e) % 97) / 97 * 2)
        if not ok:
            art.draw(s, e.sprite, e.pos, e.color, e.radius * 2.4 // 8)
        if e.burn > 0:                                       # đang cháy
            A.draw(s, A.BURN, "", (e.pos.x, e.pos.y - e.radius * 0.3), scale=2, phase=(id(e) % 7) * 0.1)
        if e.bind_t > 0:                                     # bị dây leo trói chân
            A.draw(s, A.BIND, "", (e.pos.x, e.pos.y + e.radius * 0.6), scale=2)
        if e.dizzy_t > 0:                                    # choáng
            A.draw(s, A.DIZZY, "", (e.pos.x, e.pos.y - e.radius - 8), scale=2)

    def shot(self, shot):
        el, vel, art_kind = shot["el"], shot["vel"], shot.get("art")
        ang = self.angle(vel)
        if art_kind in ("spear", "blade"):
            key = A.SPEAR_FLY if art_kind == "spear" else A.BLADE
            nw = A.native_size(key)[0]
            ok = A.draw(self.s, key, "", shot["pos"], scale=2, angle=ang, lead=-(nw - 5) if art_kind == "spear" else -(nw - 4))
        else:
            ok = A.draw(self.s, "dan_nguyen_to", A.EL[el], shot["pos"], scale=2, angle=0 if el == EARTH else ang)
        if not ok:
            pygame.draw.circle(self.s, COLORS[el], shot["pos"], 6)

    def hero(self, p, element):
        s, key = self.s, "hero_" + A.EL[element]
        cast = p.cast_t > 0
        if not A.draw(s, "vong_an_hero", f"{A.EL[element]}_{'cast' if cast else 'idle'}", p.pos, scale=2):
            pygame.draw.circle(s, COLORS[element], p.pos, 23, 3)
        if not A.draw(s, key, p.anim_state(), p.pos, scale=2, flip=p.face < 0):
            art.draw(s, "hero", p.pos, (70, 110, 200), 4)

    def shield(self, p):
        """Khiên Thổ; khiên dài (Kim Cang Thuẫn) thêm giáp đá + tấm khiên kim loại xoay + tia lửa/mảnh đá khi chặn đòn."""
        s = self.s
        if not A.draw(s, "khien_tho", "shield", p.pos, scale=2):
            pygame.draw.circle(s, COLORS[EARTH], p.pos, 32, 4)
        if p.shield_max < 3:
            return
        hits = p.shield_hits
        rock = A.ROCK_BROKEN if hits >= 3 or p.shield < 1.0 else A.ROCK_CRACK if hits >= 1 else A.ROCK_OK
        A.draw(s, rock, "", p.pos, scale=2)
        A.draw(s, A.PLATES2 if p.shield > p.shield_max * 0.5 else A.PLATES1, "", p.pos, scale=3)
        if p.block_t > 0:
            at = p.pos + V(26, 0).rotate(p.block_ang)
            idx = min(4, int((0.35 - p.block_t) / 0.35 * 5))
            A.draw(s, A.SPARK, "", at, idx=idx, scale=2)
            A.draw(s, A.ROCK_SHARDS, "", at, idx=idx, scale=2)

    def sprite_fx(self, v, p):
        """Một hiệu ứng trong combat.sprites (xem Combat.vfx)."""
        t, key, state = v["t"], v["key"], v.get("state", "")
        if t < 0:
            return
        n = A.count(key, state) or 1
        mode = v.get("mode")
        if mode == "grow_loop":                              # 0-3 mọc lên, 4-7 lặp
            idx = int(t / 0.1) if t < 0.4 else 4 + int((t - 0.4) * 8) % 4
        elif mode == "loop":
            idx = int(t * A.fps_of(key, state)) % n
        else:
            idx = min(n - 1, int(t / v["dur"] * n))
        pos = p.pos if v.get("follow") else v["pos"]
        if v.get("to") is not None:
            pos = pos.lerp(v["to"], min(1.0, t / v["dur"]))
        kw = {"size": A.fit(key, state, v["fit_r"])} if v.get("fit_r") else {"scale": v.get("scale", 2)}
        A.draw(self.s, key, state, pos, idx=idx, angle=v.get("angle", 0), origin=v.get("origin"), **kw)

    def draw_joystick(self, p):
        """Vẽ cần analog ảo quanh vị trí người chơi khi tay Joystick đang điều khiển."""
        vec = getattr(p, "joy_vec", V(0, 0))
        if vec.length_squared() <= 0.01:
            return
        s, d = self.s, pygame.draw
        base = V(p.pos.x, p.pos.y)
        max_r = 42
        tip = base + vec * max_r
        d.circle(s, (220, 245, 255), (int(base.x), int(base.y)), max_r, 1)
        d.line(s, (120, 220, 255), (int(base.x), int(base.y)), (int(tip.x), int(tip.y)), 3)
        d.circle(s, (80, 220, 255), (int(tip.x), int(tip.y)), 8)
    
    def draw_camera(self, g, p=None):
        """Cột phải: vòng triệu hồi bọc camera, Avatar, Trang bị. Không có chữ hướng dẫn."""
        s, d, x, w = self.s, pygame.draw, W + 12, g.worker
        center = V(W + PANEL_W // 2, 140)
        ctrl = g.c
        color = COLORS[ctrl.current] if ctrl.selected else (110, 110, 125)
        d.rect(s, (28, 30, 40), (W, 0, PANEL_W, H))
        d.circle(s, (12, 12, 20), center, 84)
        if w and w.running and w.result[3]:
            frame = pygame.image.frombuffer(w.result[3], (224, 168), "RGB")
            face = pygame.Surface((168, 168), pygame.SRCALPHA)
            d.circle(face, (255, 255, 255), (84, 84), 84)
            face.blit(frame, (-28, 0), special_flags=pygame.BLEND_RGBA_MIN)
            s.blit(face, face.get_rect(center=center))
        spin = pygame.time.get_ticks() / 40
        for r in (88, 108):
            d.circle(s, (150, 120, 220), center, r, 2)
        for i in range(24):
            a = V(1, 0).rotate(spin + i * 15)
            d.line(s, (150, 120, 220), center + a * 90, center + a * (96 if i % 2 else 104), 2)
        for i in range(5):
            node = center + V(0, -98).rotate(i * 72 - spin / 2)
            if not A.draw(s, "icon/" + A.EL[i], "icon_16" if i in ctrl.unlocked else "huy_hieu_24_khoa", node, scale=1):
                d.circle(s, COLORS[i] if i in ctrl.unlocked else (80, 80, 90), node, 9)
        status = (110, 110, 125) if not w else (120, 220, 140) if w.running and w.result[3] else \
            (255, 200, 90) if w.running else (255, 100, 100)      # tắt / sẵn sàng / đang khởi động / lỗi
        d.circle(s, (20, 20, 28), center + V(76, 76), 9)
        d.circle(s, status, center + V(76, 76), 6)
