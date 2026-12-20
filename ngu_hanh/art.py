"""Sprite pixel 8x8 tự vẽ. X: màu chính, D: tối, S: da, W: trắng, K: đen."""
import pygame

ART = {
 "hero": ["..DDDD..", ".DDDDDD.", ".DSSSSD.", ".SKSSKS.", "..SSSS..", ".XXWWXX.", "S.XXXX.S", "..K..K.."],
 "sage": ["...XX...", "..XXXX..", ".XXXXXX.", "..SKSK..", "..WWWW..", ".XWWWWX.", ".XXWWXX.", ".XXXXXX."],
 "slime": ["........", "..XXXX..", ".XXXXXX.", "XXWXXWXX", "XXKXXKXX", "XXXXXXXX", "XDXXXXDX", ".DDDDDD."],
 "mage": ["...DD...", "..DDDD..", ".DKKKKD.", ".DWKKWD.", ".XXXXXX.", "XXXDDXXX", ".XXXXXX.", ".X.XX.X."],
 "demon": ["W......W", "WW.XX.WW", ".XXXXXX.", ".XWKKWX.", ".XXXXXX.", "DXXWWXXD", "DDXXXXDD", ".DD..DD."],
 "staff": ["......XX", ".....XWX", "....DXX.", "...DD...", "..DD....", ".DD.....", "DD......", "D......."],
 "robe": ["..XXXX..", ".XXWWXX.", "XXXWWXXX", "XXXXXXXX", "XXDXXDXX", "XXDXXDXX", "XDDXXDDX", "DD....DD"],
 "charm": ["..D..D..", "...DD...", "...DD...", "..XXXX..", ".XXWXXX.", ".XXXXXX.", "..XXXX..", "........"],
 "gem": ["...XX...", "..XWXX..", ".XWXXXX.", "XXXXXXXD", ".XXXXXD.", "..XXXD..", "...XD...", "........"],
 "guard": ["..DDDD..", ".DWWWWD.", ".DSKKSD.", "..SSSS..", ".XXXXXX.", "SXXWWXXS", ".XXXXXX.", ".K....K."],
 "pmage": ["...WW...", "..XWWX..", ".XXXXXX.", "..SKKS..", "..SSSS..", ".XXWWXX.", "XXXWWXXX", "XXXXXXXX"],
 "master": ["..WWWW..", ".WXXXXW.", ".XSKKSX.", ".XWWWWX.", "XXXXXXXX", "XXWXXWXX", "XXXXXXXX", ".K....K."],
 "lantern": ["...XX...", "..DXXD..", ".DXWWXD.", ".DXWWXD.", ".DXXXXD.", "..DXXD..", "...DD...", "..D..D.."],
 "elder": ["..WWWW..", ".WWWWWW.", ".WSKKSW.", ".WWWWWW.", ".XWWWWX.", "XXXWWXXX", "XXXXXXXX", ".K....K."],
 "villager": ["..DDDD..", ".DDDDDD.", ".DSKKSD.", "..SSSS..", ".XXXXXX.", "SXXXXXXS", ".XXXXXX.", ".K....K."],
 "merchant": ["..XXXX..", ".XXXXXX.", ".XSKKSX.", "..SSSS..", "DXXXXXXD", "DXXWWXXD", "DDXXXXDD", ".K....K."],
}
CACHE = {}


def draw(surface, name, pos, color, scale):
    key = (name, tuple(color), int(scale))
    if key not in CACHE:
        pal = {"X": color, "D": [c // 2 for c in color], "S": (240, 200, 160),
               "W": (245, 245, 245), "K": (20, 20, 25)}
        img = pygame.Surface((8, 8), pygame.SRCALPHA)
        for y, row in enumerate(ART[name]):
            for x, ch in enumerate(row):
                if ch != ".":
                    img.set_at((x, y), pal[ch])
        CACHE[key] = pygame.transform.scale(img, (8 * key[2], 8 * key[2]))
    surface.blit(CACHE[key], CACHE[key].get_rect(center=(int(pos[0]), int(pos[1]))))
