import random
import pygame
import sound
from config import *


# (khóa ô, tên ô, icon trong art.py)
SLOTS = [("weapon", "Trượng Ấn", "staff"), ("armor", "Áo Choàng", "robe"),
         ("charm", "Ngọc Bội", "charm"), ("stone", "Linh Thạch", "gem")]


class Player:
    def __init__(self):
        self.pos = V(150, 340)
        self.radius = 14
        self.cd = self.shield = self.calm = 0
        self.god = False
        self.slow = 0
        self.joy_vec = V(0, 0)
        # --- chỉ phục vụ hình ảnh (asset_loader/ui): không ảnh hưởng gameplay, hitbox ---
        self.cast_t = self.hurt_t = self.move_t = self.block_t = 0
        self.face, self.block_ang = 1, 0
        self.shield_max = self.shield_hits = 0              # khiên dài (Kim Cang Thuẫn): tổng thời gian / số đòn đã chặn
        # mỗi ô: None (trống) hoặc {"name": str, "color": (r, g, b)}; sau này nhặt đồ chỉ cần gọi equip()
        self.equipment = {key: None for key, _, _ in SLOTS}
        self.equip("weapon", {"name": "Trượng Ấn", "color": (205, 160, 90)})
        self.refill()

    def equip(self, slot, item):
        self.equipment[slot] = item

    def refill(self):
        self.hp, self.armor, self.mana = MAX_HP, MAX_ARMOR, MAX_MANA

    def gain(self, hp=0, armor=0, mana=0):
        self.hp = min(MAX_HP, self.hp + hp)
        self.armor = min(MAX_ARMOR, self.armor + armor)
        self.mana = min(MAX_MANA, self.mana + mana)

    def cast(self, element, t=0.3):
        """combat gọi khi đánh thường (0.3s) / tung chiêu (0.55s): hero chuyển frame 'cast'."""
        self.cast_t = t

    def anim_state(self):
        if self.hurt_t > 0:
            return "hurt"
        if self.cast_t > 0:
            return "cast"
        return "move" if self.move_t > 0 else "idle"

    def hurt(self, dmg):
        if self.god:
            return
        self.hurt_t = 0.3
        if self.shield > 0:
            dmg *= 0.4
            if self.block_t <= 0:                           # mỗi lần chặn: tia lửa + mảnh đá (không lặp mỗi khung hình)
                self.block_t, self.block_ang = 0.35, random.uniform(0, 360)
                self.shield_hits += 1
        used = min(self.armor, dmg)
        self.armor -= used
        self.hp -= dmg - used
        self.calm = 0
        sound.sfx("hurt")

    @staticmethod
    def free_at(x, y, solids):
        box = pygame.Rect(x - 12, y - 12, 24, 24)
        return (ARENA.left + 14 <= x <= ARENA.right - 14 and ARENA.top + 14 <= y <= ARENA.bottom - 14
                and not any(box.colliderect(r) for r in solids))

    def unstick(self, solids):
        """Đang nằm trong vật cản (hồ nước, trụ đá, NPC...): thử đẩy ra theo từng hướng xuyên ít nhất,
        chỉ nhận vị trí THỰC SỰ trống; nếu không có thì tìm vòng xoắn quanh đó tới chỗ trống gần nhất."""
        if self.free_at(self.pos.x, self.pos.y, solids):
            return
        box = pygame.Rect(self.pos.x - 12, self.pos.y - 12, 24, 24)
        hit = next(r for r in solids if box.colliderect(r))
        for depth, dx, dy in sorted([(box.right - hit.left, -1, 0), (hit.right - box.left, 1, 0),
                                     (box.bottom - hit.top, 0, -1), (hit.bottom - box.top, 0, 1)]):
            x, y = self.pos.x + dx * (depth + 1), self.pos.y + dy * (depth + 1)
            if self.free_at(x, y, solids):
                self.pos.update(x, y)
                return
        for radius in range(4, 480, 4):
            for deg in range(0, 360, 15):
                cand = self.pos + V(radius, 0).rotate(deg)
                if self.free_at(cand.x, cand.y, solids):
                    self.pos.update(cand)
                    return

    def update(self, dt, solids=(), joy_vec=None):
        if solids:
            self.unstick(solids)
        k = pygame.key.get_pressed()
        key_move = V((k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT]),
                     (k[pygame.K_s] or k[pygame.K_DOWN]) - (k[pygame.K_w] or k[pygame.K_UP]))
        joy = V(joy_vec.x, joy_vec.y) if joy_vec is not None else V(0, 0)
        if joy.length() > 1.0:
            joy.scale_to_length(1.0)
        self.joy_vec = joy

        # Ưu tiên analog joystick khi có độ lệch vượt ngưỡng; nếu không thì dùng bàn phím (chuẩn hóa khi đi chéo)
        if joy.length_squared() > 0.01:
            move = joy
        elif key_move.length_squared():
            move = key_move.normalize()
        else:
            move = V(0, 0)

        if move.length_squared():
            step = move * 240 * dt * (0.5 if self.slow > 0 else 1)
            for axis in (0, 1):                  # từng trục để trượt dọc tường
                old = self.pos[axis]
                self.pos[axis] += step[axis]
                self.pos[axis] = max(ARENA.topleft[axis] + 14, min(ARENA.bottomright[axis] - 14, self.pos[axis]))
                box = pygame.Rect(self.pos.x - 12, self.pos.y - 12, 24, 24)
                if any(box.colliderect(r) for r in solids):
                    self.pos[axis] = old
        self.pos.x = max(ARENA.left + 14, min(ARENA.right - 14, self.pos.x))
        self.pos.y = max(ARENA.top + 14, min(ARENA.bottom - 14, self.pos.y))
        if move.length_squared():                           # hình ảnh: đang đi + hướng nhìn
            self.move_t = 0.12
            if abs(move.x) > 0.05:
                self.face = 1 if move.x > 0 else -1
        self.cast_t -= dt
        self.hurt_t -= dt
        self.move_t -= dt
        self.block_t -= dt
        self.cd -= dt
        self.slow -= dt
        self.shield -= dt
        self.calm += dt
        self.gain(mana=6 * dt, armor=15 * dt if self.calm > 3 else 0)