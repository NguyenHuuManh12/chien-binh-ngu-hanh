"""Hiệu ứng môi trường theo vương quốc: hạt, tia sáng, nhịp sáng. ambient() vẽ sau nền, overlay() vẽ trên nhân vật."""
import math
import pygame
from config import *

_C = {}


def _beams():
    if "beams" not in _C:
        g = pygame.Surface(ARENA.size, pygame.SRCALPHA)
        for x in (160, 420, 700):
            pygame.draw.polygon(g, (190, 255, 200, 26), [(x, 0), (x + 70, 0), (x + 250, ARENA.h), (x + 150, ARENA.h)])
        _C["beams"] = g
    return _C["beams"]


def _vignette():
    if "vig" not in _C:
        g = pygame.Surface(ARENA.size, pygame.SRCALPHA)
        for r in range(60):
            pygame.draw.rect(g, (0, 0, 0, int(150 * (1 - r / 60) ** 2)), (4 * r, 2 * r, ARENA.w - 8 * r, ARENA.h - 4 * r), 4)
        _C["vig"] = g
    return _C["vig"]


def ambient(ui, fl, t):
    """Hạt đặc trưng: tàn lửa (Hỏa), lá rơi + tia nắng (Mộc), bong bóng (Thủy), bụi đá (Thổ), tia lửa (Kim), tro (Âm u)."""
    s, d, ox, oy = ui.s, pygame.draw, ARENA.left, ARENA.top
    if fl == "wood":
        s.blit(_beams(), (ox + 12 * math.sin(t * 0.3), oy))
    for k in range(16):
        u, v = (k * 71) % 960, (k * 53) % 480
        if fl == "fire":                                    # tàn lửa bay lên
            q = (t * (0.15 + k % 3 * 0.05) + k * 0.37) % 1
            d.circle(s, (255, 150 - k % 4 * 20, 40), (ox + (u + 20 * math.sin(t + k)) % 960, oy + 470 - q * 460), 2)
        elif fl == "wood":                                  # lá rơi
            q = (t * (0.07 + k % 3 * 0.02) + k * 0.31) % 1
            x, y = ox + (u + 40 * math.sin(t * 0.8 + k)) % 960, oy + q * 470
            d.ellipse(s, (90 + k % 3 * 40, 170, 80), (x, y, 7, 4 + int(2 * math.sin(t * 3 + k))))
        elif fl == "water":                                 # bong bóng nổi lên
            q = (t * (0.1 + k % 3 * 0.03) + k * 0.29) % 1
            d.circle(s, (170, 220, 255), (ox + (u + 15 * math.sin(t + k)) % 960, oy + 470 - q * 460), 2 + k % 3, 1)
        elif fl == "earth":                                 # bụi đá lơ lửng
            d.circle(s, (200, 170, 120), (ox + (u + t * 12 * (1 + k % 3)) % 960, oy + v * 0.9 + 6 * math.sin(t + k)), 1 + k % 2)
        elif fl == "metal":                                 # tia lửa bắn ra
            q = (t * 0.9 + k * 0.173) % 1
            if q < 0.25:
                x, y = ox + u, oy + 120 + v * 0.7
                d.line(s, (255, 190, 80), (x, y), (x + 14 * q * 4, y - 20 * q * 4 + 40 * q * q * 16), 2)
        elif fl in ("dark", "dead"):                        # tro bay chậm
            q = (t * 0.05 + k * 0.17) % 1
            d.circle(s, (120, 110, 120) if fl == "dead" else (150, 60, 70), (ox + (u + 30 * math.sin(t * 0.4 + k)) % 960, oy + q * 470), 1 + k % 2)


def overlay(ui, fl, t):
    """Nhịp sáng của cảnh phủ lên toàn khu vực (rất nhẹ)."""
    col, speed, hi = {"fire": ((255, 120, 40), 1.3, 24), "wood": ((60, 200, 120), 0.5, 14), "water": ((60, 140, 230), 0.8, 20),
                      "earth": ((220, 170, 80), 0.35, 14), "metal": ((255, 150, 60), 2.0, 16), "dead": ((120, 120, 140), 0.4, 14),
                      "dark": ((150, 0, 30), 1.6, 30)}[fl]
    beat = max(0, math.sin(t * speed * 2)) ** 3 if fl == "dark" else 0.5 + 0.5 * math.sin(t * speed)   # dark: nhịp tim
    k = hi * beat / 255
    ui.s.fill((int(col[0] * k), int(col[1] * k), int(col[2] * k)), ARENA, special_flags=pygame.BLEND_RGB_ADD)
    if fl in ("dark", "dead"):
        ui.s.blit(_vignette(), ARENA.topleft)
