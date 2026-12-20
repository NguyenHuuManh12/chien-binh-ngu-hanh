import random
from config import *


class Enemy:
    radius, max_hp, speed, defense, color = 16, 60, 90, 0.0, (170, 80, 90)
    broken = 0
    passive = skip = nobar = elite = False
    # --- chỉ phục vụ hình ảnh (asset_loader/ui): không ảnh hưởng gameplay, hitbox ---
    anim_key, anim_base = "quai_slime", (170, 80, 90)      # bộ PNG và màu gốc của nó (khác e.color thì tự đổi tông)
    atk_t = hurt_t = move_t = bind_t = dizzy_t = 0         # đang đánh / nháy trúng đòn / đang đi / bị trói / choáng
    face = 1

    def __init__(self):
        self.pos = V(random.randint(600, 940), random.randint(140, 540))
        self.hp = self.max_hp
        self.mark, self.mark_t = None, 0
        self.burn = self.slow = self.stun = 0
        self.cd = random.uniform(1.0, 2.0)

    def damage(self, amount, pierce=False):
        self.hp -= amount if pierce else amount * (1 - self.defense)

    def flash(self):
        self.hurt_t = 0.12                                   # combat.hit() gọi: nháy trắng ngắn

    def anim_state(self):
        if self.hurt_t > 0:
            return "hurt"
        if self.atk_t > 0:
            return "attack"
        return "move" if self.move_t > 0 else "idle"

    def move(self, direction, dt, speed=None):
        if self.stun > 0 or not direction.length_squared():
            return
        self.move_t = 0.15
        if direction.x:
            self.face = 1 if direction.x > 0 else -1
        factor = 0.55 if self.slow > 0 else 1
        self.pos += direction.normalize() * (speed or self.speed) * factor * dt
        self.pos.x = max(ARENA.left, min(ARENA.right, self.pos.x))
        self.pos.y = max(ARENA.top, min(ARENA.bottom, self.pos.y))

    def tick(self, dt):
        self.mark_t -= dt
        self.slow -= dt
        self.stun -= dt
        self.cd -= dt
        self.atk_t -= dt
        self.hurt_t -= dt
        self.move_t -= dt
        self.bind_t -= dt
        self.dizzy_t -= dt
        if self.burn > 0:
            self.burn -= dt
            self.damage(7 * dt, True)

    def update(self, dt, player, bullets):   # cận chiến
        d = player.pos - self.pos
        if d.length() > self.radius + player.radius:
            self.move(d, dt)
        elif self.cd <= 0 and self.stun <= 0:
            player.hurt(12)
            self.cd = 0.9
            self.atk_t = 0.3

    def fire(self, bullets, direction, speed=220):
        bullets.append([V(self.pos), direction * speed])
        self.atk_t = 0.3


class Shooter(Enemy):
    max_hp, speed, defense, color = 45, 70, 0.15, (150, 90, 190)
    anim_key, anim_base = "quai_ban_mage", (150, 90, 190)

    def anim_state(self):
        if self.hurt_t > 0:
            return "hurt"
        if self.atk_t > 0:
            return "attack"
        if 0 < self.cd < 0.55 and self.stun <= 0:            # sắp bắn: tụ cầu phép
            return "aim"
        return "move" if self.move_t > 0 else "idle"

    def update(self, dt, player, bullets):
        d = player.pos - self.pos
        if d.length() > 300:
            self.move(d, dt)
        elif d.length() < 200:
            self.move(-d, dt)
        if self.cd <= 0 and self.stun <= 0 and d.length_squared():
            self.fire(bullets, d.normalize())
            self.cd = 2.0


class Boss(Enemy):
    radius, max_hp, speed, defense, color = 40, 900, 55, 0.25, (190, 40, 60)
    anim_key, anim_base = "boss_mavuong", (190, 40, 60)

    def anim_state(self):
        if self.hurt_t > 0:
            return "hurt"
        if self.windup > 0 or (0 < self.cd < 0.45 and self.dash <= 0 and self.stun <= 0):   # gồng chiêu
            return "windup"
        if self.dash > 0 or self.atk_t > 0:
            return "attack"
        return "move" if self.move_t > 0 else "idle"

    def __init__(self):
        super().__init__()
        self.cd, self.turn, self.windup, self.dash = 2.0, 0, 0, 0
        self.aim = V(-1, 0)

    def update(self, dt, player, bullets):
        d = player.pos - self.pos
        touching = d.length() < self.radius + player.radius
        if self.windup > 0:                  # báo trước cú lao
            self.windup -= dt
            if self.windup <= 0:
                self.dash = 0.6
        elif self.dash > 0:
            self.dash -= dt
            self.move(self.aim, dt, 600)
            if touching:
                player.hurt(25)
                self.dash = 0
                self.atk_t = 0.3
        else:
            self.move(d, dt)
            if touching:
                player.hurt(20 * dt)
            if self.cd <= 0 and self.stun <= 0 and d.length_squared():
                attack = self.turn % 3
                if attack == 0:              # vòng đạn
                    for a in range(0, 360, 24):
                        self.fire(bullets, V(1, 0).rotate(a), 180)
                elif attack == 1:            # lao húc
                    self.aim, self.windup = d.normalize(), 0.8
                else:                        # đạn chùm
                    for a in (-30, -15, 0, 15, 30):
                        self.fire(bullets, d.normalize().rotate(a), 280)
                self.turn += 1
                self.cd = 2.2 if self.hp > self.max_hp / 2 else 1.4


class Dummy(Enemy):
    """Cọc gỗ tập luyện ở Tế Đàn: không đánh trả, không bao giờ chết."""
    radius, max_hp, color = 20, 500, (150, 105, 60)
    passive = True
    anim_key, anim_base = "quai_slime", (170, 80, 90)

    def damage(self, amount, pierce=False):
        self.hp = max(1, self.hp - amount)

    def tick(self, dt):
        super().tick(dt)
        self.hp = min(self.max_hp, self.hp + 40 * dt)

    def update(self, dt, player, bullets):
        pass


class Totem(Dummy):
    """Đèn thiêng: chạm sát thương là sáng; khi sáng thì không bị khóa mục tiêu nữa."""
    skip, nobar = False, True
    anim_key, anim_base = "den_thieng", None

    def anim_state(self):
        return "lit" if self.lit else "off"

    def __init__(self):
        super().__init__()
        self.lit, self.color = False, (120, 120, 140)

    def damage(self, amount, pierce=False):
        self.lit, self.skip, self.color = True, True, (255, 215, 90)


class Elite(Boss):
    """Quái tinh anh: máu và đòn đánh như Boss thu nhỏ, có vòng vàng và thanh máu riêng."""
    radius, max_hp, speed, defense, color = 26, 300, 75, 0.1, (230, 170, 50)
    elite = True
    anim_key, anim_base = "tinh_anh", (230, 170, 50)
