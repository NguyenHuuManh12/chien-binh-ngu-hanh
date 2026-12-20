"""Âm thanh: nhạc nền + SFX sinh bằng code (không cần file). Nếu có file trong thư mục sounds/
(ví dụ sounds/k1.ogg, sounds/cast_fire.wav) thì dùng file; thiếu file, thiếu numpy hay không có
thiết bị âm thanh đều không gây lỗi, game chỉ im lặng."""
import threading
import time
from pathlib import Path
import pygame

try:
    import numpy as np
except ImportError:
    np = None

enabled = True
_ok, _cur, _chan, _flavor = False, None, 0, "fire"
SR, CH = 22050, 1
_cache, _last, _lock = {}, {}, threading.Lock()
ASSETS = Path(__file__).with_name("sounds")
FLAVORS = {0: "fire", 1: "wood", 2: "water", 3: "earth", 4: "metal", 5: "wood", 6: "water", 7: "earth", 8: "metal",
           9: "dark", 10: "dark", 11: "dark"}
GAP = {"hit": 0.08, "kill": 0.1, "hurt": 0.3, "cast": 0.12, "blip": 0.05, "orb": 0.05, "seal": 0.05, "ui": 0.04}
INDEP = {"ui", "click", "blip", "seal", "quest", "orb", "awaken", "hurt", "gate"}
FL = {"fire": (240, "saw", "crackle"), "wood": (330, "tri", "wind"), "water": (392, "sine", "bubble"),
      "earth": (110, "square", "rumble"), "metal": (523, "sine", "gear"), "dark": (82, "saw", "hiss")}
MIN, PENT, DOR, PHR = [0, 2, 3, 5, 7, 8, 10], [0, 2, 4, 7, 9], [0, 2, 3, 5, 7, 9, 10], [0, 1, 3, 5, 7, 8, 10]
# L: độ dài vòng lặp (giây) | bpm | root (Hz) | scale | pad: nốt nền | arp: bước giai điệu | wave | decay
# perc: k=trống, h=hat, c=chuông kim loại, t=tom | noise | mix=(pad, arp, perc, noise)
TRACKS = {
    "menu":   dict(L=8, bpm=60, root=110, scale=PENT, pad=[0, 7, 12, 16], arp=[0, 2, 4, 3, 1, 2, 0, None], wave="sine", decay=1.2, perc="", noise="wind", mix=(.6, .5, 0, .15)),
    "k0":     dict(L=8, bpm=84, root=98, scale=DOR, pad=[0, 7, 12], padwave="saw", arp=[0, 2, 3, 2, 4, 3, 2, 0], wave="saw", decay=.35, perc="k...k.h.", noise="crackle", mix=(.35, .4, .6, .5)),
    "k1":     dict(L=8, bpm=72, root=146.8, scale=PENT, pad=[0, 7, 14, 19], arp=[5, None, 7, 6, None, 8, 5, None], wave="sine", decay=1.0, perc="", noise="wind", mix=(.6, .55, 0, .25)),
    "k2":     dict(L=8, bpm=66, root=130.8, scale=PENT, pad=[0, 7, 12, 16], arp=[0, 1, 2, 3, 4, 3, 2, 1], wave="sine", decay=.9, perc="", noise="bubble", mix=(.55, .5, 0, .45)),
    "k3":     dict(L=8, bpm=70, root=65.4, scale=MIN, pad=[0, 7], padwave="saw", arp=[0, None, None, 2, None, 0, None, None], wave="square", decay=.5, perc="t..t.t..", noise="rumble", mix=(.45, .3, .8, .5)),
    "k4":     dict(L=8, bpm=100, root=110, scale=MIN, pad=[0, 5, 7], padwave="tri", arp=[0, 0, 2, 0, 4, 0, 2, 0], wave="square", decay=.12, perc="c.h.c.h.", noise="gear", mix=(.4, .35, .6, .6)),
    "w5":     dict(L=8, bpm=54, root=82.4, scale=PHR, pad=[0, 1, 7], padwave="saw", arp=[0, None, None, None, 3, None, None, None], wave="sine", decay=1.5, perc="", noise="wind", mix=(.5, .4, 0, .4)),
    "w6":     dict(L=8, bpm=56, root=87.3, scale=MIN, pad=[0, 3, 7], arp=[0, None, 2, None, None, 4, None, None], wave="sine", decay=1.2, perc="", noise="bubble", mix=(.6, .4, 0, .45)),
    "w7":     dict(L=8, bpm=60, root=73.4, scale=PHR, pad=[0, 7], padwave="saw", arp=[0, None, None, 1, None, None, 0, None], wave="square", decay=.6, perc="t...t...", noise="wind", mix=(.4, .3, .7, .35)),
    "w8":     dict(L=8, bpm=64, root=92.5, scale=MIN, pad=[0, 6], padwave="tri", arp=[0, None, 2, None, None, 3, None, None], wave="sine", decay=.8, perc="c.......", noise="gear", mix=(.5, .4, .4, .5)),
    "demon0": dict(L=10, bpm=48, root=55, scale=PHR, pad=[0, 1, 6, 7], padwave="saw", arp=[0, None, None, 1, None, None, 3, None, None, None], wave="sine", decay=2.0, perc="k.k.....", noise="hiss", mix=(.7, .3, .6, .35)),
    "demon1": dict(L=10, bpm=44, root=49, scale=PHR, pad=[0, 3, 6, 10], padwave="saw", arp=[0, None, None, None, 2, None, None, None], wave="tri", decay=2.5, perc="c.......", noise="hiss", mix=(.8, .35, .4, .45)),
    "demon2": dict(L=8, bpm=76, root=55, scale=PHR, pad=[0, 1, 7], padwave="saw", arp=[0, 1, 0, 3, 0, 1, 0, 5], wave="square", decay=.2, perc="k.k.k.kk", noise="rumble", mix=(.6, .35, .9, .5))}


def init():
    """Bật mixer. Trả về True nếu có thể phát âm thanh."""
    global _ok, SR, CH
    if np is None:
        print("Không có numpy: tắt âm thanh sinh bằng code.")
        return False
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(22050, -16, 1, 512)
        SR, fmt, CH = pygame.mixer.get_init()
        if fmt != -16 or CH not in (1, 2):
            raise RuntimeError("định dạng mixer không hỗ trợ")
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(2)
        _ok = True
        threading.Thread(target=_warm, daemon=True).start()          # sinh trước nhạc nền ở luồng riêng
    except Exception as e:
        print("Không bật được âm thanh:", e)
        _ok = False
    return _ok


# ---------- tổng hợp âm ----------
def _t(n):
    return np.arange(n) / SR


def _wave(kind, f, n):
    ph = np.cumsum(np.broadcast_to(np.asarray(f, float), (n,))) / SR
    if kind == "saw":
        return 2 * (ph % 1) - 1
    if kind == "square":
        return np.sign(np.sin(2 * np.pi * ph)) * 0.6
    if kind == "tri":
        return 2 * np.abs(2 * (ph % 1) - 1) - 1
    return np.sin(2 * np.pi * ph)


def _env(n, a=0.005, d=0.3):
    i = np.arange(n)
    return np.minimum(1, i / (a * SR + 1)) * np.exp(-i / (d * SR))


def _lp(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


def _noise(kind, n, rng):
    if kind == "crackle":
        x = _lp((rng.random(n) < 0.0015) * rng.uniform(-1, 1, n), 3)
    elif kind == "wind":
        x = _lp(rng.normal(0, 1, n), 60) * (0.55 + 0.45 * np.sin(2 * np.pi * 2 * _t(n) / max(n / SR, 0.1)))
    elif kind == "bubble":
        x = np.zeros(n)
        for _ in range(max(2, int(n / SR * 1.5))):
            s = int(rng.integers(0, max(1, n - 2)))
            m = min(int(0.09 * SR), n - s)
            f0 = rng.uniform(350, 700)
            x[s:s + m] += _wave("sine", np.linspace(f0, f0 * 2, m), m) * _env(m, 0.005, 0.03)
    elif kind == "rumble":
        x = _lp(rng.normal(0, 1, n), 400)
    elif kind == "hiss":
        w = rng.normal(0, 1, n)
        x = (w - _lp(w, 8)) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.5 * _t(n) / max(n / SR, 0.1)))
    else:                                                   # gear: tiếng bánh răng tích tắc
        x = np.zeros(n)
        x[::max(1, SR // 8)] = 1
        x = _lp(x, 5)
    return x / (np.max(np.abs(x)) + 1e-9)


def _add(out, seg, start):
    start = int(start * SR)
    if 0 <= start < len(out):
        m = min(len(seg), len(out) - start)
        out[start:start + m] += seg[:m]


def _compose(L, bpm, root, scale, pad, arp, wave, decay, perc, noise, mix, padwave="sine"):
    n, step = int(L * SR), 60 / bpm / 2
    out, rng = np.zeros(n), np.random.default_rng(len(arp) * 7 + int(root))
    fq = lambda semi: root * 2 ** (semi / 12)
    for k, semi in enumerate(pad):                          # nền: tần số khớp chu kỳ để lặp liền mạch
        f = round(fq(semi) * L) / L
        out += _wave(padwave, f, n) * (0.7 + 0.3 * np.sin(2 * np.pi * (k + 1) / L * _t(n))) * mix[0] / len(pad)
    for j in range(int(L / step)):
        idx = arp[j % len(arp)]
        if idx is not None:
            semi = scale[idx % len(scale)] + 12 * (idx // len(scale)) + 12
            m = int(min(decay * 4, 3.5) * SR)
            _add(out, _wave(wave, fq(semi), m) * _env(m, 0.004, decay) * mix[1], j * step)
        ch = perc[j % len(perc)] if perc else "."
        if ch == "k":
            m = int(.25 * SR); _add(out, _wave("sine", np.linspace(120, 40, m), m) * _env(m, .002, .1) * mix[2], j * step)
        elif ch == "t":
            m = int(.35 * SR); _add(out, _wave("sine", np.linspace(95, 55, m), m) * _env(m, .002, .18) * mix[2], j * step)
        elif ch == "h":
            m = int(.05 * SR); _add(out, _noise("hiss", m, rng) * _env(m, .001, .015) * mix[2] * .5, j * step)
        elif ch == "c":
            m = int(.6 * SR)
            _add(out, (_wave("sine", 830, m) + .6 * _wave("sine", 1250, m) + .4 * _wave("sine", 2100, m)) * _env(m, .002, .25) * mix[2] * .4, j * step)
    out += _noise(noise, n, rng) * mix[3] * 0.5
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.8
    f = int(0.02 * SR)
    out[:f] *= np.linspace(0, 1, f)
    out[-f:] *= np.linspace(1, 0, f)
    return out


def _sfx(name, fl, arg):
    f, w, nz = FL[fl]
    rng = np.random.default_rng(abs(hash((name, fl, arg))) % (2 ** 32))

    def sw(f0, f1, d, wave=w, a=.004, dec=None):
        n = int(d * SR)
        return _wave(wave, np.linspace(f0, f1, n), n) * _env(n, a, dec or d / 3)

    def bu(d, kind=nz, amp=.5):
        n = int(d * SR)
        return _noise(kind, n, rng) * _env(n, .002, d / 3) * amp

    def mixp(*parts):
        out = np.zeros(max(len(p) for p, _ in parts))
        for p, off in parts:
            _add(out, p, off)
        return out
    if name == "cast":
        x = mixp((sw(f, f * 2, .2), 0), (bu(.12, amp=.4), 0))
    elif name == "skill":
        x = mixp((sw(f, f * 1.5, .45), 0), (sw(f * 1.5, f * 3, .45), 0), (bu(.3, amp=.5), 0))
    elif name == "hit":
        x = mixp((bu(.06, amp=.7), 0), (sw(160, 60, .08, "sine"), 0))
    elif name == "kill":
        x = mixp((sw(f * 2, f * .5, .3), 0), (bu(.15, amp=.3), 0))
    elif name == "hurt":
        x = mixp((sw(110, 55, .22, "saw"), 0), (bu(.1, "hiss", .5), 0))
    elif name == "orb":
        x = mixp((sw(880, 880, .12, "sine"), 0), (sw(1320, 1320, .14, "sine"), .06))
    elif name == "combo":
        x = mixp(*[(sw(f * 2 * m, f * 2 * m, .14), i * .07) for i, m in enumerate((1, 1.25, 1.5, 2))], (bu(.3, amp=.35), 0))
    elif name == "ui":
        x = sw(660, 660, .05, "sine") * .5
    elif name == "click":
        x = sw(880, 440, .08, "sine")
    elif name == "gate":
        x = mixp((bu(.6, "wind", .7), 0), (sw(200, 600, .6, "sine"), 0))
    elif name == "quest":
        x = mixp(*[(sw(fr, fr, .18, "sine"), i * .1) for i, fr in enumerate((523, 659, 784))])
    elif name == "awaken":
        x = mixp((sw(f, f * 4, 1.2, "sine", .3, .8), 0), (bu(1.0, "wind", .5), 0), (sw(f * 3, f * 6, 1.0, "tri", .2, .6), .1))
    elif name == "seal":
        x = sw(300 + arg * 160, 300 + arg * 160, .09, "sine")
    elif name == "blip":
        fr = 500 + int(rng.integers(0, 200))
        x = sw(fr, fr, .035, "square") * .3
    else:                                                   # elite / boss: tiếng gầm
        d = .6 if name == "elite" else .9
        x = mixp((sw(90 if name == "elite" else 60, 50, d, "saw", .02, d / 2), 0), (bu(d * .6, "hiss", .4), 0))
    return x / (np.max(np.abs(x)) + 1e-9) * 0.8


def _to_sound(x, vol):
    pcm = (np.clip(x, -1, 1) * 30000).astype(np.int16)
    if CH == 2:
        pcm = np.column_stack([pcm, pcm])
    s = pygame.mixer.Sound(buffer=pcm.tobytes())
    s.set_volume(vol)
    return s


def _get(key):
    with _lock:
        if key in _cache:
            return _cache[key]
    kind = key[0]
    names = [key[1]] if kind == "music" else [f"{key[1]}_{key[2]}", key[1]]     # cast_fire.wav, rồi cast.wav
    snd = None
    for name in names:
        for ext in (".ogg", ".wav", ".mp3"):                # ưu tiên file người dùng tự thêm vào thư mục sounds/
            p = ASSETS / (name + ext)
            if snd is None and p.exists():
                try:
                    snd = pygame.mixer.Sound(str(p))
                except pygame.error:
                    snd = None
    if snd is None:
        if kind == "music":
            snd = _to_sound(_compose(**TRACKS[key[1]]), 0.45)
        else:
            snd = _to_sound(_sfx(key[1], key[2], key[3]), 0.6)
    with _lock:
        _cache[key] = snd
    return snd


def _warm():
    try:
        for t in TRACKS:
            _get(("music", t))
        for fl in FL:
            for ev in ("cast", "hit", "kill", "skill"):
                _get(("sfx", ev, fl, 0))
    except Exception as e:
        print("Lỗi khi sinh âm thanh:", e)


# ---------- giao diện dùng trong game ----------
def track_for(zone):
    if zone == "menu":
        return "menu"
    return f"k{zone}" if zone <= 4 else f"w{zone}" if zone <= 8 else f"demon{zone - 9}"


def flavor_for(zone):
    return FLAVORS.get(zone, "fire")


def set_flavor(fl):
    global _flavor
    _flavor = fl


def sfx(name, arg=0):
    if not (_ok and enabled):
        return
    now = time.monotonic()
    if now - _last.get(name, 0) < GAP.get(name, 0.03):
        return
    _last[name] = now
    try:
        _get(("sfx", name, "fire" if name in INDEP else _flavor, arg)).play()
    except Exception as e:
        print("Lỗi phát âm thanh:", e)


def music(track):
    """Chuyển nhạc nền mượt (fade chéo). Gọi mỗi khung hình cũng được: cùng bài thì bỏ qua."""
    global _cur, _chan
    want = track if (_ok and enabled) else None
    if want == _cur:
        return
    try:
        if _cur:
            pygame.mixer.Channel(_chan).fadeout(900)
        _cur = want
        if want:
            _chan = 1 - _chan
            pygame.mixer.Channel(_chan).play(_get(("music", want)), loops=-1, fade_ms=1200)
    except Exception as e:
        print("Lỗi phát nhạc:", e)


def toggle():
    global enabled
    enabled = not enabled
    if not enabled:
        music(None)
    return enabled
