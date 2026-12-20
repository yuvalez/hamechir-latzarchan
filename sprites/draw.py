"""Draw the pixel-art shoppers: 64x64, 8 frames, one shared palette. Output: public/shoppers/<id>.gif,
.png (still) and -frames.png (all frames in a row), and src/frames.json (how long each frame lasts). The last two are for src/card.ts."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "shoppers"
W = H = 64
FRAMES = 8
PAL = {
    "ink": "#2b1b2e", "white": "#fff8e7", "paper": "#e9dcc0", "grey": "#9a93a5", "steel": "#5e5a73",
    "red": "#e0342b", "darkred": "#9c1f2b", "yellow": "#ffc82e", "orange": "#f58a1f", "green": "#3fa34d",
    "darkgreen": "#24694a", "blue": "#2f6fd0", "navy": "#24407f", "pink": "#f58fa0", "mouth": "#6b1426",
    "skin": "#e8a878", "skinD": "#c47f55", "flush": "#ee7056", "flushD": "#c4483c", "brown": "#6e3f2a",
    "hair": "#3a2430", "silver": "#cfcad6",
}


class Frame:
    def __init__(self):
        self.im = Image.new("RGBA", (W, H))
        self.d = ImageDraw.Draw(self.im)

    def r(self, x, y, w, h, c):
        self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=PAL[c])

    def o(self, x, y, w, h, c):
        self.d.ellipse((x, y, x + w - 1, y + h - 1), fill=PAL[c])

    def p(self, pts, c):
        self.d.polygon(pts, fill=PAL[c])

    def line(self, pts, c, w=1):
        self.d.line(pts, fill=PAL[c], width=w)

    def outline(self):
        """One-pixel ink edge around everything drawn so far."""
        a = self.im.getchannel("A").load()
        px = self.im.load()
        ink = tuple(int(PAL["ink"][i:i + 2], 16) for i in (1, 3, 5)) + (255,)
        edge = [(x, y) for x in range(W) for y in range(H) if not a[x, y] and any(
            0 <= x + i < W and 0 <= y + j < H and a[x + i, y + j] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for xy in edge:
            px[xy] = ink

    def over(self, other: "Frame"):
        self.im.alpha_composite(other.im)


def layer(paint) -> Frame:
    f = Frame()
    paint(f)
    f.outline()
    return f


def screamer(n: int) -> Frame:
    """Yelling at the till: winds up for two frames, then bellows at a very long receipt."""
    loud = n not in (0, 1)
    shake = (0, 0, 1, -1, 1, -1, 1, 0)[n]
    crouch = 1 if n == 1 else 0
    x, y = 12 + shake, 9 + crouch
    face, shade = ("flush", "flushD") if loud else ("skin", "skinD")

    def body(f):
        f.r(x + 5, 51, 6, 9, "navy"); f.r(x + 14, 51, 6, 9, "navy")
        f.r(x + 4, 59, 8, 3, "white"); f.r(x + 14, 59, 8, 3, "white")
        f.r(x + 3, y + 25, 19, 19 - crouch, "blue")
        f.r(x + 3, y + 25, 4, 19 - crouch, "navy")
        f.r(x + 7, y + 31, 15, 3, "white")

    def back_arm(f):
        if loud:
            up = (n % 2) * 2
            f.p([(x + 4, y + 27), (x - 3, y + 19 - up), (x - 6, y + 22 - up), (x + 2, y + 32)], "navy")
            f.o(x - 9, y + 14 - up, 7, 7, face)
        else:
            f.r(x - 1, y + 27, 5, 12, "navy"); f.o(x - 2, y + 37, 6, 6, face)

    def head(f):
        f.o(x - 1, y + 10, 5, 7, shade)
        f.o(x, y, 25, 27, face)
        f.p([(x + 1, y + 10), (x + 1, y + 18), (x + 6, y + 25), (x + 11, y + 26), (x + 6, y + 19), (x + 5, y + 9)], shade)
        f.r(x + 1, y + 6, 4, 7, "hair"); f.o(x + 1, y - 2, 22, 9, "hair")
        if loud:
            for i in (3, 9, 15):
                f.p([(x + i, y), (x + i + 2, y - 5 - (n + i) % 2), (x + i + 5, y)], "hair")

    def features(f):
        if loud:
            f.line([(x + 8, y + 7), (x + 12, y + 10)], "ink", 2); f.line([(x + 22, y + 7), (x + 18, y + 10)], "ink", 2)
            f.r(x + 9, y + 11, 4, 1, "ink"); f.r(x + 18, y + 11, 4, 1, "ink")
            gape = 10 + n % 2
            f.o(x + 8, y + 14, 15, gape, "ink"); f.o(x + 9, y + 15, 13, gape - 2, "mouth")
            f.r(x + 11, y + 15, 9, 2, "white"); f.o(x + 12, y + 20, 8, 4, "pink")
        else:
            f.r(x + 8, y + 8, 5, 2, "ink"); f.r(x + 17, y + 8, 5, 2, "ink")
            f.r(x + 9, y + 10, 4, 4, "white"); f.r(x + 18, y + 10, 4, 4, "white")
            f.r(x + 11, y + 11, 2, 3, "ink"); f.r(x + 20, y + 11, 2, 3, "ink")
            f.r(x + 14, y + 13, 4, 4, shade)
            f.r(x + 12, y + 20, 9, 1 + n, "ink")

    def till(f):
        f.r(39, 47, 25, 15, "red"); f.r(39, 47, 25, 3, "silver"); f.r(39, 57, 25, 5, "darkred")
        f.r(49, 37, 13, 10, "steel"); f.r(51, 39, 9, 5, "green"); f.r(52, 40, 4, 1, "white"); f.r(52, 42, 6, 1, "white")

    def receipt(f):
        f.r(43, 42, 7, 18, "white")
        for i in range(4):
            f.r(44, 44 + i * 4, 5 - i % 2, 1, "grey")
        f.r(43, 60, 2, 1, "white"); f.r(46, 60, 2, 1, "white")

    def front_arm(f):
        dy = n % 2 if loud else 3
        f.p([(x + 18, y + 27), (x + 28, y + 30 + dy), (x + 28, y + 34 + dy), (x + 18, y + 33)], "blue")
        f.o(x + 26, y + 28 + dy, 7, 7, face); f.r(x + 32, y + 30 + dy, 4, 2, face)

    def noise(f):
        k = n % 3
        for dx, dy in ((0, 0), (2, 7), (0, 14)):
            f.r(40 + dx + k, 14 + dy + (dy - 7) // 4 * k, 5 + k, 2, "yellow")
        f.r(55, 8 + n % 2, 4, 11, "red"); f.r(55, 21 + n % 2, 4, 4, "red")

    out = layer(back_arm)
    for part in (body, head, till, receipt):
        out.over(layer(part))
    eyes = Frame(); features(eyes); out.over(eyes)
    out.over(layer(front_arm))
    if loud:
        out.over(layer(noise))
    return out


def coupons(n: int) -> Frame:
    """Up to the chest in coupons, snipping another one and grinning."""
    bob = (0, 0, 1, 1, 0, 0, 1, 1)[n]
    x, y = 19, 12 + bob

    def slip(f, sx, sy, c, w=9, h=6):
        f.r(sx, sy, w, h, "white"); f.r(sx, sy, w, 2, c)
        f.r(sx + 2, sy + 3, 1, 1, "ink"); f.r(sx + 5, sy + 4, 1, 1, "ink"); f.r(sx + 3, sy + 4, 2, 1, c)

    def falling(f):
        for i, (sx, start, c) in enumerate(((2, 0, "red"), (52, 27, "green"), (8, 41, "blue"))):
            sy = (start + n * 7) % 56 - 6
            slip(f, sx + (1 if (n + i) % 4 < 2 else -1), sy, c)

    def body(f):
        f.r(x + 1, y + 24, 24, 24, "green"); f.r(x + 1, y + 24, 5, 24, "darkgreen")
        f.p([(x + 8, y + 24), (x + 18, y + 24), (x + 13, y + 31)], "white")

    def head(f):
        f.o(x - 2, y + 10, 5, 7, "skinD"); f.o(x + 23, y + 10, 5, 7, "skin")
        f.o(x, y, 26, 26, "skin")
        f.p([(x + 1, y + 10), (x + 1, y + 17), (x + 6, y + 24), (x + 11, y + 25), (x + 6, y + 18), (x + 5, y + 10)], "skinD")
        f.o(x + 1, y - 3, 24, 11, "yellow"); f.r(x + 1, y + 3, 24, 4, "yellow")
        f.r(x + 1, y + 3, 4, 4, "orange"); f.r(x + 12, y + 6, 18, 2, "orange")
        f.r(x + 10, y - 1, 7, 6, "red")

    def features(f):
        for i in (0, 1):
            f.r(x + 12 + i, y + 3 - i * 3 + 0, 1, 1, "white")
        f.r(x + 11, y + 0, 2, 2, "white"); f.r(x + 14, y + 2, 2, 2, "white")
        for ex in (6, 15):
            f.r(x + ex, y + 9, 8, 7, "ink"); f.r(x + ex + 1, y + 10, 6, 5, "white")
            look = (2, 2, 1, 1, 3, 3, 4, 4)[n]
            if n == 7:
                f.r(x + ex + 1, y + 10, 6, 5, "skin"); f.r(x + ex + 1, y + 13, 6, 1, "ink")
            else:
                f.r(x + ex + look, y + 11, 2, 3, "ink")
        f.r(x + 14, y + 11, 1, 1, "ink")
        f.r(x + 8, y + 18, 12, 1, "ink"); f.r(x + 9, y + 19, 10, 2, "white"); f.r(x + 10, y + 21, 8, 1, "ink")
        f.r(x + 4, y + 17, 3, 2, "pink"); f.r(x + 21, y + 17, 3, 2, "pink")

    def pile(f):
        colours = ("red", "blue", "yellow", "green", "orange")
        spots = [(0, 54), (8, 56), (17, 54), (26, 56), (35, 54), (44, 56), (53, 54), (4, 48), (13, 50), (22, 49),
                 (32, 50), (41, 48), (49, 50), (10, 45), (44, 44)]
        f.over(layer(lambda g: g.o(-4, 50, 72, 26, "paper")))
        for i, (sx, sy) in sorted(enumerate(spots), key=lambda s: s[1][1]):
            dy = 1 if (n // 2 + i) % 4 == 0 else 0
            f.over(layer(lambda g: slip(g, sx, sy + dy, colours[i % 5], 11, 7)))

    def scissors(f):
        wide = n % 2
        f.p([(x - 4, y + 31), (x + 3, y + 25), (x + 7, y + 31), (x, y + 37)], "green")
        f.o(x - 9, y + 24, 9, 8, "skin")
        hx, hy = x - 5, y + 21
        f.line([(hx, hy), (hx - 4 - wide * 2, hy - 12)], "silver", 2)
        f.line([(hx, hy), (hx + 1 + wide * 2 - 2, hy - 12)], "grey", 2)
        f.o(hx - 5, hy, 5, 5, "red"); f.o(hx + 1, hy, 5, 5, "red")

    def held(f):
        f.p([(x + 20, y + 28), (x + 24, y + 26), (x + 32, y + 32), (x + 28, y + 37)], "green")
        f.r(x + 26, y + 17, 15, 13, "white"); f.r(x + 26, y + 17, 15, 3, "red")
        f.line([(x + 30, y + 27), (x + 36, y + 22)], "red")
        f.r(x + 29, y + 22, 2, 2, "red"); f.r(x + 36, y + 26, 2, 2, "red")
        f.o(x + 27, y + 27, 8, 7, "skin")

    out = layer(falling)
    for part in (body, head):
        out.over(layer(part))
    eyes = Frame(); features(eyes); out.over(eyes)
    for part in (held, scissors):
        out.over(layer(part))
    heap = Frame(); pile(heap); out.over(heap)
    return out


def legs(f, x, c="navy", shoe="white", a=0, b=0):
    """Two legs standing on the floor; a and b lift each foot for walking."""
    for lx, up in ((x + 5, a), (x + 14, b)):
        f.r(lx, 51, 6, 9 - up, c); f.r(lx - (lx == x + 5), 59 - up, 8, 3, shoe)


def skull(f, x, y):
    """Bare head, lit from the right, 25 wide and 27 tall."""
    f.o(x - 1, y + 10, 5, 7, "skinD")
    f.o(x, y, 25, 27, "skin")
    f.p([(x + 1, y + 10), (x + 1, y + 18), (x + 6, y + 25), (x + 11, y + 26), (x + 6, y + 19), (x + 5, y + 9)], "skinD")


def trolley(f, x, y):
    """Shopping trolley with its handle on the left; the basket is 27 wide."""
    f.r(x - 5, y - 3, 6, 3, "red")
    f.p([(x, y), (x + 27, y), (x + 23, y + 13), (x + 3, y + 13)], "silver")
    for i in range(5, 24, 5):
        f.line([(x + i, y + 2), (x + i, y + 11)], "steel")
    f.line([(x + 2, y + 6), (x + 25, y + 6)], "steel")
    f.r(x + 3, y + 13, 3, 4, "steel"); f.r(x + 3, y + 16, 21, 2, "steel")
    f.o(x + 3, y + 18, 5, 5, "grey"); f.o(x + 19, y + 18, 5, 5, "grey")


def stack(*parts) -> Frame:
    """Compose parts back to front; a part in a one-item tuple gets no ink edge."""
    out = Frame()
    for part in parts:
        if isinstance(part, tuple):
            part[0](out)
        else:
            out.over(layer(part))
    return out


def cashier(n: int) -> Frame:
    """Queen of till 4: groceries fly past the scanner while she looks at her nails."""
    y = 10 + (0, 0, 0, 1, 1, 1, 1, 0)[n]
    x = 19
    beep = n % 3 == 0

    def hair(f):
        for hx, hy, s in ((-6, 4, 15), (-8, 13, 14), (16, 4, 15), (19, 13, 14), (-1, -3, 27)):
            f.o(x + hx, y + hy, s, s, "darkred")

    def body(f):
        f.r(x + 1, y + 25, 23, 24, "red"); f.r(x + 1, y + 25, 4, 24, "darkred")
        f.p([(x + 7, y + 25), (x + 18, y + 25), (x + 12, y + 32)], "white")
        f.r(x + 15, y + 33, 7, 4, "white"); f.r(x + 16, y + 34, 4, 1, "grey")

    def fringe(f):
        f.o(x + 1, y - 2, 23, 10, "darkred"); f.r(x + 4, y, 9, 2, "red")

    def crown(f):
        f.p([(x + 5, y), (x + 4, y - 7), (x + 9, y - 3), (x + 12, y - 8), (x + 16, y - 3), (x + 21, y - 7), (x + 20, y)], "yellow")
        f.r(x + 12, y - 3, 2, 2, "red")

    def features(f):
        for ex in (6, 15):
            f.r(x + ex, y + 10, 6, 3, "blue"); f.r(x + ex - 1, y + 12, 7, 1, "ink")
            if n != 6:
                f.r(x + ex, y + 13, 5, 2, "white"); f.r(x + ex + 3, y + 13, 2, 2, "ink")
        f.r(x + 12, y + 16, 3, 2, "skinD")
        f.r(x + 10, y + 20, 7, 2, "red"); f.r(x + 16, y + 19, 2, 1, "red")
        f.r(x + 4, y + 16, 3, 2, "pink"); f.r(x + 20, y + 16, 3, 2, "pink")
        f.r(x - 1, y + 17, 2, 3, "yellow"); f.r(x + 24, y + 17, 2, 3, "yellow")

    def nails(f):
        f.p([(x + 20, y + 27), (x + 25, y + 26), (x + 34, y + 33), (x + 28, y + 38)], "red")
        f.p([(x + 28, y + 35), (x + 34, y + 35), (x + 36, y + 26), (x + 31, y + 26)], "red")
        f.o(x + 30, y + 20, 8, 8, "skin")
        for i in range(3):
            f.r(x + 30 + i * 3, y + 17 + (i != 1), 2, 4, "skin")

    def polish(f):
        for i in range(3):
            f.r(x + 30 + i * 3, y + 17 + (i != 1), 2, 2, "pink")

    def counter(f):
        f.r(-2, 50, 68, 16, "steel"); f.r(-2, 50, 68, 2, "silver"); f.r(-2, 57, 68, 9, "red")

    def glass(f):
        f.r(15, 52, 14, 4, "ink"); f.r(16, 53, 12, 2, "red" if beep else "darkred")

    def goods(f):
        for i in range(3):
            gx = (i * 24 + n * 9) % 72 - 10
            if i == 0:
                f.r(gx, 45, 9, 9, "white"); f.r(gx, 48, 9, 3, "blue")
            elif i == 1:
                f.r(gx + 2, 40, 3, 4, "white"); f.r(gx, 43, 7, 11, "green"); f.r(gx, 47, 7, 3, "yellow")
            else:
                f.r(gx, 46, 11, 8, "orange"); f.r(gx + 2, 48, 7, 2, "white")

    def swipe(f):
        ax = (0, 2, 4, 2)[n % 4]
        f.p([(x + 1, y + 27), (x + 6, y + 31), (x - 2 + ax, 46), (x - 8 + ax, 43)], "darkred")
        f.o(x - 10 + ax, 41, 8, 7, "skin")

    def beam(f):
        if beep:
            f.r(4, 27, 2, 5, "yellow"); f.r(8, 24, 2, 9, "yellow"); f.r(0, 29, 2, 3, "yellow")

    return stack(hair, body, lambda f: skull(f, x, y), fringe, crown, (features,), nails, (polish,), counter, (glass,),
                 goods, swipe, beam)


def hungry(n: int) -> Frame:
    """Chewing a drumstick behind a trolley that has no room left."""
    step = n % 4
    y = 10 + (step in (1, 3))
    x = 5
    bite = n in (0, 1, 4, 5)
    jolt = n % 2

    def body(f):
        f.o(x + 1, y + 23, 25, 23, "orange")

    def hair(f):
        f.o(x + 1, y - 2, 23, 9, "brown"); f.r(x + 1, y + 5, 4, 6, "brown"); f.p([(x + 10, y), (x + 13, y - 5), (x + 17, y)], "brown")

    def features(f):
        for ex in (8, 17):
            f.o(x + ex, y + 8, 6, 7, "ink"); f.o(x + ex + 1, y + 9, 4, 5, "white"); f.r(x + ex + 3, y + 11, 2, 2, "ink")
        f.r(x + 14, y + 14, 3, 3, "skinD")
        if bite:
            f.o(x + 10, y + 17, 13, 8, "ink"); f.o(x + 11, y + 18, 11, 6, "mouth"); f.r(x + 13, y + 18, 7, 1, "white")
        else:
            f.r(x + 11, y + 20, 10, 1, "ink"); f.o(x + 5, y + 16, 6, 6, "pink")
        f.r(x + 12, y + 23, 2, 2 + n // 2, "blue")

    def heap() -> list:
        j = jolt
        return [
            lambda f: (f.p([(51, 36), (57, 35), (60, 10 + j), (55, 8 + j)], "orange"),
                       [f.line([(55, v + j), (58, v + 2 + j)], "yellow") for v in (14, 20, 26)]),
            lambda f: (f.r(33, 12 - j, 13, 10, "red"), f.r(35, 14 - j, 9, 4, "yellow")),
            lambda f: (f.o(44, 15 - j, 12, 12, "green"), f.line([(48, 17 - j), (47, 24 - j)], "darkgreen", 2),
                       f.line([(52, 17 - j), (53, 24 - j)], "darkgreen", 2)),
            lambda f: (f.r(32, 22, 13, 8, "white"), f.r(32, 24, 13, 3, "blue")),
            lambda f: (f.o(45, 25, 14, 10, "yellow"), f.r(49, 27, 2, 2, "orange"), f.r(54, 29, 2, 2, "orange"), f.r(50, 31, 2, 2, "orange")),
            lambda f: (f.r(33, 30, 12, 9, "pink"), f.r(35, 32, 8, 2, "white")),
            lambda f: (f.r(45, 32, 11, 8, "brown"), f.r(47, 34, 7, 2, "yellow")),
        ]

    def push(f):
        f.p([(x + 16, y + 28), (x + 24, y + 29), (x + 27, 38), (x + 22, 40)], "orange"); f.o(x + 22, 34, 7, 7, "skin")

    def leg(f):
        hy = 0 if bite else 8
        f.p([(x + 1, y + 27 + hy // 2), (x + 8, y + 27 + hy // 2), (x + 9, y + 36), (x + 4, y + 38), (x + 1, y + 35)], "red")
        hx, top = x + 9, y + 18 + hy
        f.line([(hx - 3, top + 7), (hx + 2, top + 2)], "white", 3)
        f.o(hx, top - 4, 10, 8, "brown"); f.r(hx + 5, top - 3, 3, 1, "orange")
        f.o(hx - 8, top + 4, 8, 7, "skin")

    return stack(lambda f: legs(f, x, "navy", "white", (2, 1, 0, 0)[step], (0, 0, 2, 1)[step]), body,
                 lambda f: skull(f, x, y), hair, (features,), *heap(), lambda f: trolley(f, 33, 39), push, leg)


def milk(n: int) -> Frame:
    """One carton of milk in the hand, and an armful that was never on the list."""
    sway = (0, 1, 2, 1, 0, -1, -2, -1)[n]
    y = 13 + (n % 4 == 2)
    x = 27

    def body(f):
        f.r(x + 3, y + 25, 19, 15, "pink"); f.r(x + 3, y + 25, 4, 15, "flush"); f.r(x + 7, y + 32, 15, 2, "white"); f.r(x + 7, y + 37, 15, 2, "white")

    def bun(f):
        f.o(x + 8, y - 8, 10, 9, "hair")

    def hair(f):
        f.o(x + 1, y - 2, 23, 11, "hair"); f.r(x + 1, y + 5, 3, 8, "hair"); f.r(x + 21, y + 5, 3, 8, "hair")

    def features(f):
        look = -1 if n < 5 else 1
        for ex in (6, 14):
            f.r(x + ex, y + 9, 5, 5, "white"); f.r(x + ex + 2 + look, y + 10, 2, 3, "ink")
        f.line([(x + 6, y + 8), (x + 9, y + 6)], "ink"); f.line([(x + 18, y + 8), (x + 15, y + 6)], "ink")
        f.r(x + 12, y + 14, 3, 2, "skinD")
        f.r(x + 8, y + 19, 10, 4, "ink"); f.r(x + 9, y + 20, 8, 2, "white")
        for i in (11, 14):
            f.r(x + i, y + 20, 1, 2, "ink")
        drop = n % 4
        f.r(x + 20, y + 7 + drop * 2, 2, 3, "blue")

    def s(k):
        return round(sway * k / 4)

    tower = [
        lambda f: (f.r(4, 41, 24, 8, "red"), f.r(7, 43, 12, 3, "yellow")),
        lambda f: (f.r(7 + s(1), 32, 19, 9, "blue"), f.r(10 + s(1), 34, 9, 4, "white")),
        lambda f: (f.r(5 + s(2), 25, 10, 7, "green"), f.r(5 + s(2), 27, 10, 2, "white")),
        lambda f: (f.r(16 + s(2), 24, 9, 8, "orange"), f.r(16 + s(2), 24, 9, 2, "silver")),
        lambda f: (f.r(6 + s(4), 15, 17, 9, "yellow"), f.r(9 + s(4), 17, 8, 3, "red")),
        lambda f: (f.o(9 + s(6), 5, 11, 11, "green"), f.line([(13 + s(6), 7), (12 + s(6), 13)], "darkgreen", 2)),
    ]

    def hold(f):
        f.p([(x + 4, y + 27), (x + 9, y + 33), (x - 2, 53), (x - 8, 50)], "pink")
        f.r(5, 49, 18, 5, "pink"); f.o(2, 47, 7, 7, "skin")

    def arm(f):
        f.p([(x + 19, y + 26), (x + 23, y + 26), (x + 31, y + 34), (x + 26, y + 36), (x + 19, y + 33)], "pink")

    def carton(f):
        f.p([(x + 25, 34), (x + 28, 29), (x + 33, 29), (x + 35, 34)], "silver")
        f.r(x + 25, 34, 11, 15, "white"); f.r(x + 25, 41, 11, 4, "blue"); f.r(x + 29, 36, 3, 3, "blue")

    def hand(f):
        f.o(x + 23, 44, 7, 7, "skin")

    return stack(bun, lambda f: legs(f, x), body, lambda f: skull(f, x, y), hair, (features,), *tower, hold, arm, carton, hand)


def tourist(n: int) -> Frame:
    """Holiday shirt, socks with sandals, and a photo shoot for a tub of hummus."""
    flash = n in (4, 5)
    x, y = 3, 12 + (1 if n in (2, 3) else 0)

    def body(f):
        f.r(x + 3, y + 25, 19, 11, "flush"); f.r(x + 3, y + 25, 4, 11, "flushD")

    def flowers(f):
        for fx, fy, c in ((9, 28, "yellow"), (12, 33, "white"), (4, 32, "yellow")):
            f.r(x + fx, y + fy, 3, 1, c); f.r(x + fx + 1, y + fy - 1, 1, 3, c)

    def shins(f):
        for lx in (6, 14):
            f.r(x + lx, 50, 5, 8, "skin"); f.r(x + lx, 55, 5, 4, "white"); f.r(x + lx - 1, 59, 8, 3, "brown")

    def shorts(f):
        f.r(x + 3, y + 35, 19, 4, "paper"); f.r(x + 3, y + 38, 9, 3, "paper"); f.r(x + 13, y + 38, 9, 3, "paper")

    def hat(f):
        f.o(x + 2, y - 5, 21, 14, "paper"); f.r(x + 2, y + 3, 21, 3, "red"); f.r(x - 2, y + 6, 30, 3, "paper")

    def features(f):
        f.r(x + 6, y + 11, 18, 2, "ink")
        for ex in (6, 16):
            f.r(x + ex, y + 11, 8, 6, "ink"); f.r(x + ex + 1, y + 12, 3, 2, "white" if flash else "blue")
        f.r(x + 13, y + 17, 4, 2, "flush")
        f.r(x + 4, y + 18, 3, 2, "flush"); f.r(x + 21, y + 18, 2, 2, "flush")
        f.r(x + 9, y + 21, 11, 1, "ink"); f.r(x + 10, y + 22, 9, 1, "white"); f.r(x + 11, y + 23, 7, 1, "ink")

    def shelf(f):
        f.r(41, 48, 25, 4, "silver"); f.r(44, 52, 22, 14, "steel")

    def tag(f):
        f.r(49, 50, 11, 6, "yellow"); f.r(51, 52, 7, 1, "ink"); f.r(51, 54, 5, 1, "ink")

    def hummus(f):
        f.p([(45, 36), (62, 36), (60, 48), (47, 48)], "white"); f.r(46, 39, 15, 5, "green"); f.r(49, 41, 9, 1, "white")
        f.o(45, 31, 18, 8, "paper")

    def swirl(f):
        f.o(48, 33, 11, 4, "orange"); f.o(50, 33, 7, 3, "paper"); f.r(53, 34, 2, 1, "darkgreen")

    def arm(f):
        f.p([(x + 17, y + 27), (x + 23, y + 27), (x + 28, y + 24), (x + 31, y + 28), (x + 22, y + 35), (x + 17, y + 34)], "flush")

    def camera(f):
        f.r(x + 29, y + 13, 6, 3, "silver"); f.r(x + 26, y + 16, 13, 10, "steel"); f.o(x + 33, y + 17, 8, 8, "ink"); f.r(x + 36, y + 19, 3, 3, "blue")

    def hand(f):
        f.o(x + 25, y + 22, 8, 7, "skin")

    def pop(f):
        if flash:
            cx, cy, r = 45, 17, 12 if n == 4 else 8
            f.p([(cx, cy - r), (cx + 3, cy - 3), (cx + r, cy), (cx + 3, cy + 3), (cx, cy + r), (cx - 3, cy + 3), (cx - r, cy), (cx - 3, cy - 3)],
                "white" if n == 4 else "yellow")

    def sparkle(f):
        if n in (6, 7, 0):
            for sx, sy in ((47, 23), (59, 26 - n % 2)):
                f.r(sx - 1, sy, 3, 1, "yellow"); f.r(sx, sy - 1, 1, 3, "yellow")

    return stack(shins, body, shorts, (flowers,), lambda f: skull(f, x, y), hat, (features,), shelf, tag, hummus, (swirl,),
                 arm, camera, hand, sparkle, pop)


def nostalgic(n: int) -> Frame:
    """Opens the old wallet, a moth gets out, and the price tag has not gone down."""
    x, y = 4, 12 + (n in (3, 4, 5))
    swing = (-1, 0, 0, -1, -1, -2, -2, -1)[n]

    def body(f):
        f.r(x + 3, y + 25, 20, 20, "brown"); f.r(x + 3, y + 25, 4, 20, "hair")
        f.p([(x + 9, y + 25), (x + 20, y + 25), (x + 15, y + 34)], "paper"); f.r(x + 14, y + 27, 3, 5, "darkred")

    def hair(f):
        f.o(x - 2, y + 4, 8, 11, "silver"); f.o(x + 20, y + 5, 6, 8, "silver")

    def cap(f):
        f.o(x, y - 4, 25, 13, "steel"); f.r(x + 1, y + 3, 24, 4, "steel"); f.r(x + 12, y + 5, 18, 3, "grey")

    def features(f):
        wide = n in (3, 4, 5)
        for ex in (7, 16):
            f.o(x + ex, y + 9, 8, 8, "orange"); f.o(x + ex + 1, y + 10, 6, 6, "white")
            f.r(x + ex + (4 if wide else 3), y + (11 if wide else 13), 2, 2, "ink")
            f.r(x + ex + 1, y + (7 if wide else 8), 6, 1, "silver")
        f.r(x + 14, y + 15, 4, 4, "skinD")
        f.o(x + 8, y + 18, 9, 5, "silver"); f.o(x + 15, y + 18, 9, 5, "silver")
        if wide:
            f.o(x + 13, y + 21, 6, 5, "ink")

    def tag(f):
        f.line([(51, -1), (51 + swing, 6)], "grey")
        f.p([(40 + swing, 11), (45 + swing, 6), (62 + swing, 6), (62 + swing, 27), (40 + swing, 27)], "yellow")

    def price(f):
        t = swing
        f.o(50 + t, 7, 3, 3, "ink")
        for dx, shape in ((43, ("111", "001", "011", "001", "111")), (48, ("111", "101", "111", "001", "111")), (55, ("111", "101", "111", "001", "111"))):
            for j, row in enumerate(shape):
                for i, bit in enumerate(row):
                    if bit == "1":
                        f.r(dx + t + i, 13 + j * 2, 1, 2, "red")
        f.r(53 + t, 21, 1, 2, "red"); f.r(43 + t, 25, 15, 1, "ink")

    def wallet(f):
        f.p([(x + 24, y + 30), (x + 42, y + 30), (x + 40, y + 42), (x + 26, y + 42)], "darkred")
        f.r(x + 24, y + 29, 19, 2, "yellow"); f.r(x + 32, y + 27, 3, 3, "yellow")

    def seams(f):
        f.r(x + 28, y + 39, 11, 1, "red"); f.r(x + 30, y + 34, 4, 3, "orange")

    def arms(f):
        f.p([(x + 6, y + 28), (x + 13, y + 29), (x + 24, y + 36), (x + 22, y + 41), (x + 8, y + 36)], "brown")
        f.o(x + 21, y + 35, 8, 7, "skin")

    def moth(f):
        if n < 1:
            return
        mx, my = ((0, 0), (39, 37), (42, 34), (39, 31), (36, 33), (35, 29), (36, 24), (33, 20))[n]
        up = n % 2
        f.p([(mx, my + 2), (mx - 4, my - 2 * up), (mx - 4, my + 3)], "paper"); f.p([(mx + 1, my + 2), (mx + 5, my - 2 * up), (mx + 5, my + 3)], "paper")
        f.r(mx, my, 2, 5, "grey")

    return stack(tag, (price,), lambda f: legs(f, x + 1, "steel", "brown"), body, lambda f: skull(f, x, y), hair, cap,
                 (features,), wallet, (seams,), arms, moth)


def phone(n: int) -> Frame:
    """Mid-call, mid-aisle, trolley parked sideways. Just a second."""
    x, y = 8, 11 + (n in (2, 3, 6, 7))
    talk = (3, 1, 2, 0, 3, 2, 1, 0)[n]

    def body(f):
        f.r(x + 3, y + 25, 19, 20, "yellow"); f.r(x + 3, y + 25, 4, 20, "orange"); f.p([(x + 8, y + 25), (x + 19, y + 25), (x + 14, y + 30)], "white")

    def tail(f):
        f.o(x - 6, y + 4, 10, 20, "brown")

    def hair(f):
        f.o(x, y - 3, 25, 12, "brown"); f.r(x, y + 4, 5, 9, "brown"); f.r(x + 4, y + 1, 7, 1, "orange")

    def features(f):
        if n in (3, 7):
            f.r(x + 9, y + 12, 5, 1, "ink"); f.r(x + 18, y + 12, 5, 1, "ink")
        else:
            for ex in (9, 18):
                f.r(x + ex, y + 10, 5, 4, "white"); f.r(x + ex + 2, y + 10, 2, 3, "ink")
        f.r(x + 9, y + 8, 5, 1, "ink"); f.r(x + 18, y + 7, 5, 1, "ink")
        f.r(x + 15, y + 14, 3, 3, "skinD")
        f.r(x + 12, y + 20 - talk // 2, 9, 2 + talk, "ink")
        if talk > 1:
            f.r(x + 13, y + 20 - talk // 2 + 1, 7, talk, "mouth"); f.r(x + 13, y + 20 - talk // 2, 7, 1, "white")

    def handset(f):
        f.p([(x + 1, y + 8), (x + 5, y + 7), (x + 8, y + 22), (x + 4, y + 23)], "steel")

    def hold(f):
        f.p([(x + 3, y + 27), (x + 9, y + 31), (x + 1, y + 38), (x - 5, y + 33)], "orange")
        f.p([(x - 5, y + 34), (x + 1, y + 34), (x + 4, y + 22), (x - 1, y + 20)], "orange")
        f.o(x - 1, y + 14, 7, 9, "skin")

    def wave(f):
        up = (0, 2, 4, 2)[n % 4]
        f.p([(x + 18, y + 26), (x + 22, y + 26), (x + 31, y + 25 - up), (x + 32, y + 30 - up), (x + 20, y + 34)], "yellow")
        f.o(x + 29, y + 22 - up, 8, 8, "skin"); f.r(x + 32, y + 16 - up, 2, 8, "skin")

    def bubble(f):
        f.o(37, 1, 26, 15, "white"); f.p([(39, 10), (36, 19), (46, 14)], "white")

    def dots(f):
        for i in range(3):
            f.r(43 + i * 6, 7 - (n // 2 % 4 == i), 3, 3, "ink")

    def shopping(f):
        f.r(39, 34, 9, 8, "red"); f.r(50, 32, 7, 10, "green")

    return stack(tail, lambda f: legs(f, x), body, lambda f: skull(f, x, y), hair, (features,), handset, hold, bubble, (dots,),
                 shopping, lambda f: trolley(f, 34, 39), wave)


SHOPPERS = {
    "screamer": (screamer, [380, 240, 90, 90, 90, 90, 90, 160], 3),
    "coupons": (coupons, [150] * 8, 0),
    "cashier": (cashier, [120] * 8, 0),
    "hungry": (hungry, [140] * 8, 0),
    "milk": (milk, [150] * 8, 0),
    "tourist": (tourist, [300, 200, 200, 260, 90, 110, 200, 260], 6),
    "nostalgic": (nostalgic, [500, 160, 160, 200, 200, 200, 160, 160], 3),
    "phone": (phone, [140] * 8, 0),
}


def save(name: str) -> list[Image.Image]:
    paint, times, still = SHOPPERS[name]
    frames = [paint(i).im for i in range(FRAMES)]
    colours = [tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for v in PAL.values()]
    index = {c: i + 1 for i, c in enumerate(colours)}
    flat = [255, 0, 255] + [v for c in colours for v in c]
    out = []
    for im in frames:
        p = Image.new("P", im.size, 0)
        p.putpalette(flat + [0] * (768 - len(flat)))
        p.putdata([index[q[:3]] if q[3] else 0 for q in im.getdata()])
        out.append(p)
    out[0].save(OUT / f"{name}.gif", save_all=True, append_images=out[1:], duration=times, loop=0,
                transparency=0, disposal=2, optimize=False)
    frames[still].save(OUT / f"{name}.png", optimize=True)
    strip = Image.new("RGBA", (W * FRAMES, H))
    for i, im in enumerate(frames):
        strip.paste(im, (i * W, 0))
    strip.save(OUT / f"{name}-frames.png", optimize=True)
    return frames


if __name__ == "__main__":
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = {n: save(n) for n in SHOPPERS}
    (OUT.parent.parent / "src" / "frames.json").write_text(json.dumps({n: s[1] for n, s in SHOPPERS.items()}, indent=2) + "\n")
    if len(sys.argv) > 1:  # contact sheet for checking by eye
        s = Image.new("RGB", (4 * 256, 2 * 256 * len(sheets)), "#bfe3d0")
        for r, frames in enumerate(sheets.values()):
            for i, im in enumerate(frames):
                big = im.resize((256, 256), Image.NEAREST)
                s.paste(big, (i % 4 * 256, (r * 2 + i // 4) * 256), big)
        s.save(sys.argv[1])
