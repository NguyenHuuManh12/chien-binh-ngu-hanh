import math
import random
import sound
import asset_loader as A
from config import *
from enemies import Boss


def _ang(v):
    """Vector hướng (y xuống) -> góc độ ngược chiều kim đồng hồ, dùng để xoay sprite."""
    return math.degrees(math.atan2(-v.y, v.x))


class Combat:
    def __init__(self, player):
        self.p = player
        self.cast_count = 0
        self.floor = (36, 40, 52)
        self.backdrop = self.foreground = None
        self.reset()

    def reset(self):
        self.enemies, self.shots, self.bullets = [], [], []
        self.orbs, self.fx, self.zones = [], [], []
        self.solids = []
        self.msg, self.msg_t = "", 0
        self.skill_cd = self.flame = self.flame_tick = 0
        self.last = ["", 0]
        self.sprites, self.flame_aim = [], V(1, 0)          # hàng đợi hiệu ứng hình ảnh (không ảnh hưởng gameplay)

    def vfx(self, key, pos, dur=0.5, delay=0.0, **kw):
        """Thêm 1 hiệu ứng PNG. kw: state, to (bay tới), angle, scale, fit_r (khớp bán kính), origin, follow (bám hero),
        over (vẽ đè lên hero), mode ('loop' | 'grow_loop'). Thiếu ảnh thì ui bỏ qua, gameplay không đổi."""
        if len(self.sprites) < 120:
            self.sprites.append(dict(key=key, pos=V(pos), dur=dur, t=-delay, **kw))

    def target(self):
        near = [e for e in self.enemies if not e.skip and e.pos.distance_to(self.p.pos) <= AIM_RANGE]
        near = [e for e in near if not e.passive] or near
        return min(near, key=lambda e: e.pos.distance_squared_to(self.p.pos), default=None)

    def in_range(self, pos, radius):
        return [e for e in self.enemies if e.pos.distance_to(pos) <= radius + e.radius]

    def ring(self, pos, radius, color):
        self.fx.append([V(pos), radius, color, 0.25])

    def shoot(self, pos, direction, element, dmg=None, art=None):
        speed = {METAL: 850, WATER: 430}.get(element, 500)
        self.shots.append({"pos": V(pos), "vel": direction * speed, "el": element,
                           "life": 1.2, "seen": set(), "dmg": dmg, "art": art})      # art: 'spear' | 'blade' | None

    def earth_pulse(self, radius, dmg, shield):
        self.p.shield = shield
        self.p.shield_max, self.p.shield_hits = shield, 0
        self.ring(self.p.pos, radius, COLORS[EARTH])
        self.bullets = [b for b in self.bullets if b[0].distance_to(self.p.pos) > radius]
        for e in self.in_range(self.p.pos, radius):
            e.stun = 0.15 if isinstance(e, Boss) else 0.6
            e.dizzy_t = e.stun
            self.hit(e, EARTH, dmg)

    def attack(self, element):
        cost = 6 if element == EARTH else 4
        t = self.target()
        if self.p.cd > 0 or self.p.mana < cost or (t is None and element != EARTH):
            return
        self.p.cd = ATTACK_CD
        self.p.mana -= cost
        sound.sfx("cast")
        self.p.cast(element, 0.3)
        if element == EARTH:
            self.earth_pulse(105, 14, 0.8)
        elif t.pos != self.p.pos:
            d = (t.pos - self.p.pos).normalize()
            for angle in (-12, 0, 12) if element == WATER else (0,):
                self.shoot(self.p.pos, d.rotate(angle), element)

    def say(self, msg):
        self.msg, self.msg_t = msg, 1.2

    def cone(self, aim, reach, angle):
        return [e for e in self.in_range(self.p.pos, reach)
                if e.pos == self.p.pos or abs((aim.angle_to(e.pos - self.p.pos) + 180) % 360 - 180) <= angle]

    def skill(self, element, slot):
        name, cost = SKILLS[element][slot - 1]
        if self.skill_cd > 0:
            return self.say("Đang hồi chiêu!")
        if self.p.mana < cost:
            return self.say("Không đủ mana!")
        self.p.mana -= cost
        self.cast_count += 1
        sound.sfx("skill")
        self.p.cast(element, 0.55)
        self.skill_cd, self.last = CAST_COOLDOWN, [name, 1.5]
        print(f"[SKILL] {NAMES[element]}: {name}")
        t = self.target() or min(self.enemies, key=lambda e: e.pos.distance_squared_to(self.p.pos), default=None)
        aim = (t.pos - self.p.pos).normalize() if t and t.pos != self.p.pos else V(1, 0)
        key = (element, slot)
        if key == (FIRE, 1):
            for off in (-12, 12):          # hai quả bay song song, cùng trúng mục tiêu
                self.shoot(self.p.pos + aim.rotate(90) * off, aim, FIRE, 35, art="spear")
        elif key == (FIRE, 2):
            self.flame, self.flame_tick, self.flame_aim = 1.5, 0, aim
        elif key == (WATER, 1):
            for i, r in enumerate((80, 140, 200)):
                self.ring(self.p.pos + aim * r, 40, COLORS[WATER])
                self.vfx(A.SLASH, self.p.pos + aim * r, dur=0.35, delay=i * 0.07, angle=_ang(aim), scale=3)
            for e in self.cone(aim, 230, 50):
                self.hit(e, WATER, 25)
                if not isinstance(e, Boss):
                    e.pos += aim * 70
        elif key == (WATER, 2):
            pos = V(t.pos) if t else self.p.pos + aim * 150
            self.zones.append([pos, 130, 4.0])
            self.ring(pos, 130, COLORS[WATER])
            to = pos - self.p.pos
            self.vfx(A.DRAGON, self.p.pos, to=pos, dur=0.5, angle=_ang(to if to.length_squared() else aim), scale=2)
            for e in self.in_range(pos, 130):
                self.hit(e, WATER, 22)
        elif key == (WOOD, 1):
            for a in (-30, -15, 0, 15, 30):
                self.shoot(self.p.pos, aim.rotate(a), WOOD, 20)
        elif key == (WOOD, 2):
            self.ring(self.p.pos, 220, COLORS[WOOD])
            self.p.gain(hp=15)
            self.vfx(A.VINES, self.p.pos, dur=2.0, fit_r=220, mode="grow_loop")
            self.vfx(A.HEAL, self.p.pos, dur=0.9, scale=3, follow=True, over=True)
            for e in self.in_range(self.p.pos, 220):
                e.stun = 0.5 if isinstance(e, Boss) else 2.0
                e.bind_t = e.stun
                self.hit(e, WOOD, 14)
        elif key == (METAL, 1):
            for a in range(0, 360, 22):
                self.shoot(self.p.pos, V(1, 0).rotate(a), METAL, 18, art="blade")
        elif key == (METAL, 2):
            near = sorted(self.enemies, key=lambda e: e.pos.distance_squared_to(self.p.pos))[:3]
            for e in near:
                if e.pos != self.p.pos:
                    self.shoot(self.p.pos, (e.pos - self.p.pos).normalize(), METAL, 40, art="blade")
            self.vfx(A.BLADES, self.p.pos, dur=0.3, angle=_ang(aim), scale=2, origin=4, mode="loop")
        elif key == (EARTH, 1):
            self.earth_pulse(210, 35, 1.0)
            for k in range(6):                         # sóng đất lan ra 6 hướng
                self.vfx(A.WAVE, self.p.pos, dur=0.7, angle=_ang(aim) + k * 60, scale=3, origin=4)
        else:
            self.p.gain(armor=30)
            self.earth_pulse(130, 10, 5.0)

    def hit(self, e, element, dmg):
        sound.sfx("hit")
        e.flash()
        combo = COMBOS.get((e.mark, element)) if e.mark_t > 0 else None
        e.damage(dmg, element == METAL)
        if element == FIRE:
            e.burn = max(e.burn, 3)
        elif element == WATER:
            e.slow = 2.5
        elif element == WOOD:
            e.stun = max(e.stun, 0.2 if isinstance(e, Boss) else 0.8)
            e.bind_t = max(e.bind_t, e.stun)
            self.p.gain(hp=1, mana=1)
        if combo:
            e.mark, e.mark_t = None, 0
            self.combo(combo, e)
        else:
            e.mark, e.mark_t = element, COMBO_TIME

    def combo(self, name, e):
        sound.sfx("combo")
        self.msg, self.msg_t = "COMBO: " + name + "!", 1.5
        e.broken = 4.0
        radius = 150
        self.ring(e.pos, radius, (255, 255, 255))
        near = self.in_range(e.pos, radius)
        for o in near:
            o.flash()
        if name == "Nổ Nhiệt":
            for o in near:
                o.damage(45)
        elif name == "Bùn Lầy":
            self.zones.append([V(e.pos), radius, 4.0])
        elif name == "Bùng Cháy":
            for o in near:
                o.burn = 6
                o.damage(15)
        elif name == "Phản Chấn":
            for o in near:
                o.damage(35, True)
                o.stun = 0.3
        elif name == "Hút Linh Lực":
            e.damage(20, True)
            self.p.gain(armor=25, mana=30)
            self.vfx(A.HEAL, self.p.pos, dur=0.9, scale=3, follow=True, over=True)

    def update(self, dt):
        self.msg_t -= dt
        self.skill_cd -= dt
        self.last[1] -= dt
        if self.flame > 0:
            self.flame -= dt
            self.flame_tick -= dt
            if self.flame_tick <= 0:
                self.flame_tick = 0.15
                t = self.target()
                aim = (t.pos - self.p.pos).normalize() if t and t.pos != self.p.pos else V(1, 0)
                self.flame_aim = aim
                for _ in range(8):
                    pos = self.p.pos + aim.rotate(random.uniform(-35, 35)) * random.uniform(30, 190)
                    self.ring(pos, 9, COLORS[FIRE])
                for e in self.cone(aim, 190, 35):
                    self.hit(e, FIRE, 6)
        for z in self.zones:
            z[2] -= dt
            for e in self.in_range(z[0], z[1]):
                e.slow = 0.2
        for e in self.enemies:
            e.tick(dt)
            e.update(dt, self.p, self.bullets)
        for s in self.shots:
            s["pos"] += s["vel"] * dt
            s["life"] -= dt
            el = s["el"]
            if el == METAL:                      # phi kiếm phá đạn
                for b in self.bullets:
                    if b[0].distance_to(s["pos"]) <= 22:
                        self.vfx(A.SPARK, b[0], dur=0.3, scale=2)          # tia lửa kim loại khi chém vỡ đạn
                self.bullets = [b for b in self.bullets if b[0].distance_to(s["pos"]) > 22]
            for e in self.enemies:
                if e in s["seen"] or e.pos.distance_to(s["pos"]) > e.radius + 7:
                    continue
                s["seen"].add(e)
                dmg = {FIRE: 18, WATER: 9, WOOD: 14, METAL: 17, EARTH: 14}[el]
                dmg = s["dmg"] or dmg
                if el == METAL and random.random() < 0.3:
                    dmg *= 2
                self.hit(e, el, dmg)
                if el == FIRE:
                    self.ring(s["pos"], 60, COLORS[FIRE])
                    self.vfx(A.SPEAR_BOOM, s["pos"], dur=0.4, scale=2)
                    for o in self.in_range(s["pos"], 60):
                        if o is not e:
                            self.hit(o, FIRE, 9)
                if el != WOOD:                   # chỉ Mộc xuyên mục tiêu
                    s["life"] = 0
                    break
        self.shots = [s for s in self.shots if s["life"] > 0 and ARENA.collidepoint(s["pos"])
                      and not any(r.collidepoint(s["pos"]) for r in self.solids)]
        for b in self.bullets:
            b[0] += b[1] * dt
            if b[0].distance_to(self.p.pos) < self.p.radius + 6:
                self.p.hurt(11)
                b[0] = V(-100, -100)
        self.bullets = [b for b in self.bullets if ARENA.collidepoint(b[0])]
        for e in self.enemies:
            if e.hp <= 0:
                self.orbs += [V(e.pos) + V(random.randint(-20, 20), random.randint(-20, 20)) for _ in range(2)]
        if any(e.hp <= 0 for e in self.enemies):
            sound.sfx("kill")
        self.enemies = [e for e in self.enemies if e.hp > 0]
        for orb in self.orbs[:]:
            d = self.p.pos - orb
            if d.length() < 20:
                self.p.gain(mana=8)
                sound.sfx("orb")
                self.orbs.remove(orb)
            elif d.length() < 130:
                orb += d.normalize() * 320 * dt
        for f in self.fx:
            f[3] -= dt
        self.fx = [f for f in self.fx if f[3] > 0]
        for v in self.sprites:
            v["t"] += dt
        self.sprites = [v for v in self.sprites if v["t"] < v["dur"]]
        self.zones = [z for z in self.zones if z[2] > 0]
