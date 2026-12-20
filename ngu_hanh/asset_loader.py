"""asset_loader.py - nạp ảnh PNG pixel-art trong assets/ cho "Chiến Binh Ngũ Hành".

Cấu trúc tự quét (không cần khai báo từng file):
  assets/pixel_art/<tên>[_xN]/<trạng_thái>_<số>.png      key = "<tên>",            state = "<trạng_thái>"
  assets/skill_art/png/<chiêu>/<phần>/{1x,xN}/<số>.png    key = "<chiêu>/<phần>",   state = ""
  assets/element_icons/png/<hệ>/<tên>[_xN].png            key = "icon/<hệ>",        state = "icon_16" | "huy_hieu_24[_chon|_khoa]"

Nguyên tắc:
  * Luôn ưu tiên bản 1x (đúng lưới pixel). Chỉ khi thiếu 1x mới dùng bản xN nhỏ nhất.
  * Phóng to bằng pygame.transform.scale (nearest, KHÔNG smooth) -> nét pixel không bị nhòe.
  * Cache theo (key, state, idx, scale|size, flip, angle, tint) -> mỗi frame chỉ dựng một lần.
  * Thiếu file / tắt ENABLED: draw() trả về False để chỗ gọi tự vẽ lại bằng cách vẽ thủ công cũ.
  * Module chỉ VẼ: không đụng tới pos / radius / hitbox của bất kỳ thực thể nào.
"""
import colorsys
import math
import os
import re
import time
import pygame

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
EL = ("hoa", "thuy", "moc", "kim", "tho")           # theo thứ tự config: FIRE, WATER, WOOD, METAL, EARTH

ENABLED = True
GLOBAL_SPEED = 1.0                                   # nhân chung tốc độ mọi animation (0.5 = chậm một nửa)
MAX_FIT_PX = 5                                       # trần kích thước 1 pixel khi phóng sprite theo bán kính (vùng rất to)

# fps animation: theo key (hoặc "hero" cho mọi hero_*), rồi theo state; "*" = mặc định của key
ANIM_FPS = {
    "hero": {"idle": 4, "move": 10, "cast": 14, "hurt": 10},
    "quai_slime": {"idle": 5, "move": 8, "attack": 12, "hurt": 10},
    "quai_ban_mage": {"idle": 4, "move": 8, "aim": 10, "attack": 12, "hurt": 10},
    "boss_mavuong": {"idle": 5, "move": 8, "windup": 12, "attack": 14, "hurt": 10},
    "tinh_anh": {"idle": 5, "move": 8, "windup": 12, "attack": 14, "hurt": 10},
    "den_thieng": {"lit": 8, "off": 2},
    "dan_nguyen_to": {"*": 12}, "dan_quai": {"*": 10}, "vien_mana": {"*": 6},
    "vong_an_hero": {"*": 8}, "khien_tho": {"*": 10},
    "hoa_1_thuong_lua/bay": {"*": 12}, "hoa_2_phun_lua/luong_lua": {"*": 12},
    "hoa_2_phun_lua/trang_thai_chay": {"*": 10}, "moc_2_day_leo/troi_chan": {"*": 6},
    "tho_1_song_dat/choang": {"*": 8}, "kim_1_mua_kiem_khi/kiem_don": {"*": 12},
    "kim_1_mua_kiem_khi/chum_kiem": {"*": 14}, "kim_2_khien_kim_loai/khien_2_luot": {"*": 8},
    "kim_2_khien_kim_loai/khien_1_luot": {"*": 8}, "tho_2_giap_da/nguyen_ven": {"*": 6},
    "tho_2_giap_da/nut": {"*": 6}, "tho_2_giap_da/vo": {"*": 6},
}
DEFAULT_FPS = 10

# bán kính (tính bằng pixel logic của ảnh gốc) mà sprite đại diện, dùng để khớp ảnh với bán kính vùng thật
NATIVE_R = {"hieu_ung_vong_no": 24, "vung_bun_nuoc": 24, "hieu_ung_no_nho": 6, "khien_tho": 16,
            "moc_2_day_leo/vung_day_leo": 30}

# tên key hay dùng (cho combat/ui khỏi gõ sai)
SPEAR_FLY, SPEAR_BOOM = "hoa_1_thuong_lua/bay", "hoa_1_thuong_lua/no"
FLAME, BURN = "hoa_2_phun_lua/luong_lua", "hoa_2_phun_lua/trang_thai_chay"
HEAL, VINES, BIND = "moc_1_sinh_khi/hoi_mau_mana", "moc_2_day_leo/vung_day_leo", "moc_2_day_leo/troi_chan"
SLASH, DRAGON = "thuy_1_kiem_khi/lat_kiem", "thuy_2_rong_nuoc/rong"
BLADES, BLADE = "kim_1_mua_kiem_khi/chum_kiem", "kim_1_mua_kiem_khi/kiem_don"
PLATES2, PLATES1, SPARK = ("kim_2_khien_kim_loai/khien_2_luot", "kim_2_khien_kim_loai/khien_1_luot",
                           "kim_2_khien_kim_loai/tia_lua_chan_don")
WAVE, DIZZY = "tho_1_song_dat/song_dat", "tho_1_song_dat/choang"
ROCK_OK, ROCK_CRACK, ROCK_BROKEN, ROCK_SHARDS = ("tho_2_giap_da/nguyen_ven", "tho_2_giap_da/nut",
                                                 "tho_2_giap_da/vo", "tho_2_giap_da/manh_vo_khi_trung_don")
# khóa cần có để đủ bộ (dùng cho check())
REQUIRED = [(k, "") for k in (SPEAR_FLY, SPEAR_BOOM, FLAME, BURN, HEAL, VINES, BIND, SLASH, DRAGON, BLADES, BLADE,
                             PLATES2, PLATES1, SPARK, WAVE, DIZZY, ROCK_OK, ROCK_CRACK, ROCK_BROKEN, ROCK_SHARDS)] + [
    ("hero_" + e, s) for e in EL for s in ("idle", "move", "cast", "hurt")] + [
    ("vong_an_hero", e + "_" + s) for e in EL for s in ("idle", "cast")] + [
    ("dan_nguyen_to", e) for e in EL] + [("hieu_ung_vong_no", e) for e in EL + ("combo_trang",)] + [
    ("quai_slime", s) for s in ("idle", "move", "attack", "hurt")] + [
    ("quai_ban_mage", s) for s in ("idle", "move", "aim", "attack", "hurt")] + [
    (k, s) for k in ("boss_mavuong", "tinh_anh") for s in ("idle", "move", "windup", "attack", "hurt")] + [
    ("den_thieng", "off"), ("den_thieng", "lit"), ("dan_quai", "bullet"), ("vien_mana", "orb"),
    ("hieu_ung_no_nho", "lua"), ("khien_tho", "shield"), ("vung_bun_nuoc", "zone")] + [
    ("icon/" + e, s) for e in EL for s in ("icon_16", "huy_hieu_24", "huy_hieu_24_chon", "huy_hieu_24_khoa")]

_FILES = {}        # (key, state) -> {scale: {idx: path}}
_RAW = {}          # path -> Surface
_CACHE = {}        # (key, state, idx, scale, size, flip, angle, tint) -> Surface
_MISSING = set()
_scanned = False


# ----------------------------------------------------------------------------- quét thư mục
def _add(key, state, idx, scale, path):
    _FILES.setdefault((key, state), {}).setdefault(scale, {})[idx] = path


def _scan():
    global _scanned
    _scanned = True
    _FILES.clear()
    pa = os.path.join(ROOT, "pixel_art")
    if os.path.isdir(pa):
        for name in sorted(os.listdir(pa)):
            full = os.path.join(pa, name)
            if not os.path.isdir(full) or name == "sheets":
                continue
            m = re.match(r"^(.*)_x(\d+)$", name)
            base, scale = (m.group(1), int(m.group(2))) if m else (name, 1)
            for fn in os.listdir(full):
                mm = re.match(r"^(.*)_(\d+)\.png$", fn)
                if mm:
                    _add(base, mm.group(1), int(mm.group(2)), scale, os.path.join(full, fn))
    sa = os.path.join(ROOT, "skill_art", "png")
    if os.path.isdir(sa):
        for skill in sorted(os.listdir(sa)):
            if skill.startswith("_") or not os.path.isdir(os.path.join(sa, skill)):
                continue                                           # bỏ _gif_xem_thu
            for part in sorted(os.listdir(os.path.join(sa, skill))):
                pdir = os.path.join(sa, skill, part)
                if not os.path.isdir(pdir):
                    continue
                for res in os.listdir(pdir):
                    rm = re.match(r"^(1x|x(\d+))$", res)
                    if not rm or not os.path.isdir(os.path.join(pdir, res)):
                        continue
                    scale = 1 if res == "1x" else int(rm.group(2))
                    for fn in os.listdir(os.path.join(pdir, res)):
                        fm = re.match(r"^(\d+)\.png$", fn)
                        if fm:
                            _add(f"{skill}/{part}", "", int(fm.group(1)), scale, os.path.join(pdir, res, fn))
    ea = os.path.join(ROOT, "element_icons", "png")
    if os.path.isdir(ea):
        for el in EL:
            d = os.path.join(ea, el)
            if os.path.isdir(d):
                for fn in os.listdir(d):
                    m = re.match(r"^(.*?)(?:_x(\d+))?\.png$", fn)
                    if m:
                        _add("icon/" + el, m.group(1), 0, int(m.group(2) or 1), os.path.join(d, fn))


def init(enabled=True):
    """Gọi 1 lần sau khi tạo cửa sổ. Trả về danh sách (key, state) còn thiếu."""
    global ENABLED
    ENABLED = bool(enabled)
    _scan()
    miss = check()
    if ENABLED and miss:
        print(f"[assets] thiếu {len(miss)} mục, sẽ vẽ thủ công thay thế: {miss[:6]}{' ...' if len(miss) > 6 else ''}")
    elif ENABLED:
        print(f"[assets] OK: {len(_FILES)} bộ frame từ {ROOT}")
    if ENABLED:
        prewarm()
    return miss


def check():
    if not _scanned:
        _scan()
    return [(k, s) for k, s in REQUIRED if (k, s) not in _FILES]


# ----------------------------------------------------------------------------- truy vấn
def _best(key, state):
    if not _scanned:
        _scan()
    by = _FILES.get((key, state))
    if not by:
        return None
    sc = 1 if 1 in by else min(by)                         # ưu tiên 1x; thiếu thì bản nhỏ nhất
    frames = by[sc]
    return sc, [frames[i] for i in sorted(frames)]


def has(key, state=""):
    return _best(key, state) is not None


def count(key, state=""):
    b = _best(key, state)
    return len(b[1]) if b else 0


def _raw(path):
    s = _RAW.get(path)
    if s is None:
        s = pygame.image.load(path)
        try:
            s = s.convert_alpha()
        except pygame.error:                               # chưa có cửa sổ (chạy test) vẫn dùng được
            pass
        _RAW[path] = s
    return s


def native_size(key, state=""):
    """Kích thước ảnh gốc 1x (đúng lưới pixel); (0, 0) nếu thiếu."""
    b = _best(key, state)
    if not b:
        return 0, 0
    s = _raw(b[1][0])
    return s.get_width() // b[0], s.get_height() // b[0]


def px_for(key, state, target):
    """Số pixel màn hình / 1 pixel logic (nguyên, >= 1) để sprite rộng gần `target` px. Dùng để KHÔNG đổi cỡ so với art cũ."""
    nw = native_size(key, state)[0]
    return max(1, round(target / nw)) if nw else 1


def fit(key, state, radius, native_r=None, max_px=MAX_FIT_PX):
    """size=(w,h) để vòng/vùng trong ảnh có bán kính đúng bằng `radius` px (vùng thật không đổi); pixel to nhất = max_px."""
    nw, nh = native_size(key, state)
    r0 = native_r or NATIVE_R.get(key)
    if not nw or not r0:
        return None
    k = radius / r0
    if max_px:
        k = min(k, max_px)
    return max(1, round(nw * k)), max(1, round(nh * k))


def _recolor(surf, src, dst, keep=None):
    """Đổi tông màu ảnh gốc từ src sang dst (xoay hue + chỉnh độ bão hòa/sáng), giữ nguyên da/trắng/đen và màu `keep`."""
    hs, ss, vs = colorsys.rgb_to_hsv(*(c / 255 for c in src))
    hd, sd, vd = colorsys.rgb_to_hsv(*(c / 255 for c in dst))
    dh, sk, vk = hd - hs, max(.5, min(1.5, sd / max(ss, .05))), max(.7, min(1.3, vd / max(vs, .05)))
    hk = colorsys.rgb_to_hsv(*(c / 255 for c in keep))[0] if keep else None
    out = surf.copy()
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            r, g, b, a = out.get_at((x, y))
            if not a:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s < .2 or v < .15:
                continue
            if hk is not None and min(abs(h - hk), 1 - abs(h - hk)) < .06:
                continue
            nr, ng, nb = colorsys.hsv_to_rgb((h + dh) % 1, min(1, s * sk), min(1, v * vk))
            out.set_at((x, y), (int(nr * 255), int(ng * 255), int(nb * 255), a))
    return out


def get(key, state="", idx=0, scale=None, size=None, flip=False, angle=0, tint=None):
    """Surface của một frame (hoặc None nếu thiếu). scale = số nguyên px/pixel logic; size = (w,h) bất kỳ;
    angle = độ xoay ngược chiều kim đồng hồ (lượng tử 15°); tint = (màu_gốc, màu_mới[, màu_giữ_nguyên])."""
    b = _best(key, state)
    if not b:
        return None
    sc, frames = b
    idx %= len(frames)
    angle = int(round(angle / 15.0)) * 15 % 360
    ck = (key, state, idx, scale, size, flip, angle, tint)
    img = _CACHE.get(ck)
    if img is None:
        src = _raw(frames[idx])
        nw, nh = src.get_width() // sc, src.get_height() // sc
        if tint:
            src = _recolor(src, *tint)
        tw, th = size if size else (nw * (scale or 1), nh * (scale or 1))
        img = src if (tw, th) == src.get_size() else pygame.transform.scale(src, (tw, th))
        if flip:
            img = pygame.transform.flip(img, True, False)
        if angle:
            img = pygame.transform.rotate(img, angle)
        _CACHE[ck] = img
    return img


def fps_of(key, state=""):
    table = ANIM_FPS.get("hero" if key.startswith("hero_") else key, {})
    return table.get(state, table.get("*", DEFAULT_FPS)) * GLOBAL_SPEED


def loop_idx(key, state="", t=None, phase=0.0, fps=None):
    n = count(key, state)
    if not n:
        return 0
    t = time.monotonic() if t is None else t
    return int((t + phase) * (fps or fps_of(key, state))) % n


def draw(surface, key, state, pos, *, idx=None, phase=0.0, scale=None, size=None, flip=False, angle=0,
         tint=None, lead=0.0, origin=None):
    """Vẽ 1 frame canh giữa `pos`. idx=None -> tự lặp theo thời gian (phase để lệch pha giữa các thực thể).
    lead: dời tâm ảnh dọc theo hướng `angle` (âm = lùi về sau). origin: số pixel logic từ mép trái tới điểm gốc (vd luồng lửa)
    để điểm đó nằm đúng tại `pos` khi ảnh xoay. Trả về False nếu không vẽ được -> chỗ gọi tự vẽ thủ công."""
    if not ENABLED:
        return False
    if idx is None:
        idx = loop_idx(key, state, phase=phase)
    img = get(key, state, idx, scale, size, flip, angle, tint)
    if img is None:
        if (key, state) not in _MISSING:
            _MISSING.add((key, state))
            print(f"[assets] thiếu {key!r}/{state!r} -> dùng cách vẽ cũ")
        return False
    x, y = pos[0], pos[1]
    if origin is not None:
        nw = native_size(key, state)[0] or 1
        w = size[0] if size else nw * (scale or 1)
        lead = w / 2 - origin * w / nw
    if lead:
        a = math.radians(angle)
        x, y = x + math.cos(a) * lead, y - math.sin(a) * lead
    surface.blit(img, (int(x) - img.get_width() // 2, int(y) - img.get_height() // 2))
    return True


def prewarm():
    """Nạp & dựng sẵn các frame cố định để lần đầu vào trận không bị khựng."""
    for e in EL:
        for s in ("idle", "move", "cast", "hurt"):
            for i in range(count("hero_" + e, s)):
                get("hero_" + e, s, i, scale=2)
    for k, sc in (("quai_slime", 2), ("quai_ban_mage", 2), ("boss_mavuong", 3), ("tinh_anh", 2)):
        for s in ("idle", "move", "attack", "windup", "aim", "hurt"):
            for i in range(count(k, s)):
                get(k, s, i, scale=sc)
    return len(_CACHE)


def cache_size():
    return len(_CACHE)


def clear_cache():
    _CACHE.clear()
    _RAW.clear()
