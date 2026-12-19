"""Draw the category icons (32x32), the mystery shopper and the storefront. Same palette as the shoppers."""
from __future__ import annotations

import sys

from PIL import Image, ImageDraw

from draw import OUT, PAL, Frame, layer

ICONS = OUT.parent / "icons"


def bottle(f, c, cap, label="white"):
    f.r(13, 3, 6, 4, cap); f.p([(13, 7), (18, 7), (22, 13), (22, 29), (9, 29), (9, 13)], c)
    f.r(9, 16, 14, 8, label); f.r(11, 19, 8, 1, c); f.r(11, 21, 5, 1, c)


def drinks(f): bottle(f, "orange", "green")
def alcohol(f):
    f.r(14, 2, 4, 9, "darkgreen"); f.r(14, 2, 4, 3, "red"); f.p([(14, 10), (17, 10), (21, 15), (21, 29), (10, 29), (10, 15)], "darkgreen")
    f.r(10, 18, 12, 7, "paper"); f.o(13, 19, 6, 5, "darkred")
def dairy(f):
    f.p([(8, 12), (12, 5), (22, 5), (25, 12)], "silver"); f.r(12, 3, 11, 3, "blue"); f.r(8, 12, 18, 17, "white")
    f.r(8, 12, 4, 17, "silver"); f.r(12, 17, 14, 7, "blue"); f.o(16, 18, 6, 5, "white")
def pantry(f):
    f.p([(8, 8), (24, 8), (26, 29), (6, 29)], "paper"); f.r(8, 4, 17, 4, "yellow"); f.r(9, 14, 14, 9, "red")
    f.line([(16, 21), (16, 15)], "yellow"); f.line([(13, 17), (16, 20), (19, 17)], "yellow")
def cereal(f):
    f.r(7, 3, 18, 26, "yellow"); f.r(7, 3, 4, 26, "orange"); f.r(12, 6, 11, 4, "red"); f.o(12, 17, 12, 9, "blue"); f.o(13, 16, 10, 5, "white")
    f.r(15, 17, 2, 2, "orange"); f.r(19, 18, 2, 2, "orange")
def sweets(f):
    f.r(7, 4, 18, 13, "brown")
    for x in (8, 14, 20):
        for y in (5, 11):
            f.r(x, y, 4, 4, "skinD")
    f.r(6, 15, 20, 14, "red"); f.r(6, 15, 20, 2, "silver"); f.r(9, 20, 14, 4, "yellow")
def snacks(f):
    f.p([(7, 3), (25, 3), (23, 7), (26, 25), (24, 29), (8, 29), (6, 25), (9, 7)], "red"); f.r(8, 3, 17, 2, "silver"); f.r(8, 28, 16, 2, "silver")
    f.o(10, 10, 13, 12, "yellow"); f.line([(12, 18), (16, 13), (20, 18)], "orange", 2)
def cans(f):
    f.r(7, 6, 18, 22, "silver"); f.o(7, 3, 18, 6, "silver"); f.o(9, 4, 14, 4, "grey"); f.o(7, 25, 18, 5, "grey"); f.r(7, 10, 18, 14, "green")
    f.o(12, 12, 8, 9, "red"); f.r(15, 11, 2, 2, "darkgreen")
def hot(f):
    f.o(20, 14, 9, 10, "red"); f.o(22, 16, 5, 6, "white"); f.r(6, 12, 18, 16, "red"); f.r(6, 12, 4, 16, "darkred"); f.r(8, 12, 14, 2, "brown")
    for x in (10, 15, 20): f.line([(x, 9), (x + 1, 7), (x, 5), (x + 1, 3)], "grey")
def bread(f):
    f.o(3, 7, 26, 13, "orange"); f.r(5, 13, 22, 15, "orange"); f.o(6, 9, 20, 10, "yellow"); f.r(8, 14, 16, 11, "yellow")
    f.r(11, 14, 2, 2, "orange"); f.r(18, 19, 2, 2, "orange")
def frozen(f):
    f.r(14, 22, 4, 8, "skin"); f.o(8, 2, 16, 14, "pink"); f.r(8, 9, 16, 14, "pink"); f.r(8, 9, 3, 14, "red"); f.p([(8, 9), (24, 9), (24, 13), (19, 16), (14, 12), (8, 15)], "brown"); f.o(10, 4, 12, 8, "brown")
def meat(f):
    f.o(4, 6, 24, 20, "paper"); f.o(6, 8, 20, 16, "red"); f.o(17, 10, 7, 7, "paper"); f.o(19, 12, 3, 3, "silver")
    f.line([(9, 14), (13, 12)], "pink"); f.line([(10, 19), (16, 20)], "pink"); f.line([(13, 16), (15, 15)], "pink")
def veg(f):
    f.line([(17, 10), (13, 3)], "green", 2); f.line([(18, 10), (20, 2)], "green", 2); f.line([(19, 11), (26, 5)], "darkgreen", 2)
    f.p([(12, 10), (21, 11), (22, 16), (9, 29), (7, 28)], "orange"); f.line([(13, 15), (16, 16)], "red"); f.line([(12, 20), (14, 21)], "red")
def electric(f):
    f.r(10, 3, 3, 8, "silver"); f.r(19, 3, 3, 8, "silver"); f.r(7, 10, 18, 5, "steel"); f.p([(8, 15), (23, 15), (20, 23), (11, 23)], "grey")
    f.r(14, 23, 4, 7, "ink"); f.p([(17, 11), (12, 18), (15, 18), (14, 22), (19, 16), (16, 16)], "yellow")
def fish(f):
    f.o(3, 8, 20, 16, "blue"); f.o(5, 14, 16, 9, "silver"); f.p([(20, 15), (29, 8), (29, 24)], "blue"); f.r(7, 13, 2, 2, "ink"); f.line([(12, 11), (13, 15), (12, 20)], "navy")
def baby(f):
    f.o(12, 1, 8, 8, "skin"); f.r(9, 8, 14, 4, "blue"); f.r(8, 12, 16, 17, "white"); f.r(8, 18, 16, 11, "paper")
    for y in (15, 19, 23): f.r(19, y, 4, 1, "blue")
def care(f):
    f.r(13, 2, 8, 3, "grey"); f.r(15, 4, 3, 5, "grey"); f.r(7, 2, 8, 2, "grey"); f.r(8, 9, 16, 20, "pink"); f.r(8, 9, 4, 20, "flush"); f.r(13, 14, 10, 8, "white"); f.o(16, 15, 4, 6, "pink")
def clean(f):
    f.r(10, 3, 11, 5, "red"); f.r(6, 4, 4, 2, "white"); f.p([(9, 8), (12, 8), (11, 13), (8, 12)], "red"); f.r(14, 8, 5, 5, "white")
    f.p([(14, 13), (19, 13), (24, 18), (24, 29), (9, 29), (9, 18)], "blue"); f.r(11, 20, 11, 6, "white"); f.r(15, 21, 3, 4, "yellow")
def paper(f):
    f.r(5, 10, 17, 18, "white"); f.o(5, 4, 22, 11, "white"); f.o(12, 7, 8, 5, "grey"); f.r(21, 10, 6, 14, "white"); f.r(21, 24, 8, 3, "silver"); f.r(5, 10, 4, 18, "silver")
def produce(f):
    f.o(5, 9, 13, 19, "red"); f.o(14, 9, 13, 19, "red"); f.o(5, 12, 6, 12, "darkred"); f.r(15, 4, 2, 8, "brown"); f.p([(17, 7), (22, 2), (27, 4), (22, 8)], "green"); f.r(21, 13, 2, 4, "white")
def pets(f):
    f.p([(3, 18), (28, 18), (31, 28), (0, 28)], "blue"); f.o(5, 12, 22, 11, "brown"); f.r(3, 19, 26, 2, "navy"); f.r(12, 23, 8, 3, "white")


def mystery(f):
    """Stand-in for shoppers that are not collected or not drawn yet."""
    f.o(19, 9, 26, 27, "steel"); f.r(21, 36, 22, 20, "steel"); f.r(16, 38, 6, 14, "steel"); f.r(42, 38, 6, 14, "steel")
    f.r(23, 54, 7, 8, "steel"); f.r(34, 54, 7, 8, "steel")


def store() -> Image.Image:
    w, h = 180, 150
    im = Image.new("RGB", (w, h), "#bfe3d0")
    d = ImageDraw.Draw(im)
    r = lambda x, y, ww, hh, c: d.rectangle((x, y, x + ww - 1, y + hh - 1), fill=PAL.get(c, c))
    r(0, 0, w, 128, "ink"); r(0, 2, w, 126, "paper")                      # facade
    for y in range(58, 128, 8):
        r(0, y, w, 1, "#d9c7a4")
    r(0, 2, w, 42, "red"); r(0, 40, w, 4, "darkred")                        # blank sign: the title sits here as text
    r(0, 44, w, 1, "ink")
    for i in range(0, w, 12):                                                # awning
        c, s = ("white", "silver") if i // 12 % 2 else ("red", "darkred")
        r(i, 45, 12, 10, c); r(i, 55, 12, 3, s); d.ellipse((i, 53, i + 11, 62), fill=PAL[c], outline=PAL["ink"])
        r(i + 1, 45, 10, 12, c)
    goods = ["red", "yellow", "green", "blue", "orange", "pink", "white"]

    def window(x, ww):
        r(x - 2, 68, ww + 4, 52, "ink"); r(x, 70, ww, 48, "#8fd0cf"); r(x, 70, ww, 5, "#6fb5ba")
        for row, y in enumerate((88, 103, 117)):
            r(x, y, ww, 2, "brown")
            gx, k = x + 2, row * 3
            while gx < x + ww - 5:
                tall = 6 + (k * 5 + row) % 5
                r(gx, y - tall, 5, tall, "ink"); r(gx + 1, y - tall + 1, 4, tall - 1, goods[(k + row) % 7]); r(gx + 1, y - 4, 4, 1, "white")
                gx += 7; k += 1
        d.line((x + 4, 84, x + 14, 72), fill="#d8f2ec"); d.line((x + 4, 90, x + 19, 72), fill="#d8f2ec")

    window(6, 42); window(132, 42)
    r(56, 66, 68, 62, "ink"); r(58, 68, 64, 60, "#fff1b8"); r(58, 68, 64, 8, "#f3d98a")   # open doorway, lit inside
    for y in (90, 104, 118):
        r(62, y, 56, 1, "#dcb968")
        for k in range(8):
            r(63 + k * 7, y - 6, 5, 6, ["#e7c779", "#e2b867", "#edd28e"][(k + y) % 3])
    r(58, 68, 9, 60, "#8fd0cf"); r(67, 68, 1, 60, "ink"); r(113, 68, 9, 60, "#8fd0cf"); r(112, 68, 1, 60, "ink")
    r(0, 128, w, 1, "ink"); r(0, 129, w, 21, "silver"); r(0, 129, w, 2, "white")                # pavement
    for x in range(-10, w, 30):
        d.line((x + 12, 131, x, 149), fill=PAL["grey"])
    r(0, 140, w, 1, "grey"); d.polygon([(58, 129), (122, 129), (130, 146), (50, 146)], fill="#fff1b8")
    return im


def icon(paint) -> Image.Image:
    return layer(paint).im.crop((0, 0, 32, 32))


if __name__ == "__main__":
    ICONS.mkdir(parents=True, exist_ok=True)
    names = ["drinks", "alcohol", "dairy", "pantry", "cereal", "sweets", "snacks", "cans", "hot", "bread", "frozen", "meat",
             "baby", "care", "clean", "paper", "produce", "pets", "veg", "fish", "electric"]
    icons = {n: icon(globals()[n]) for n in names}
    for n, im in icons.items():
        im.save(ICONS / f"{n}.png", optimize=True)
    m = layer(mystery)
    for x, y, w, h in ((28, 15, 8, 3), (34, 17, 3, 6), (30, 21, 5, 3), (30, 23, 3, 4), (30, 29, 3, 3)):
        m.r(x, y, w, h, "yellow")
    m.im.save(OUT / "mystery.png", optimize=True)
    s = store()
    s.save(OUT.parent / "store.png", optimize=True)
    if len(sys.argv) > 1:
        sheet = Image.new("RGB", (6 * 128 + 720, 600), "#ffffff")
        for i, im in enumerate(icons.values()):
            b = im.resize((128, 128), Image.NEAREST); sheet.paste(b, (i % 6 * 128, i // 6 * 128), b)
        b = m.im.resize((192, 192), Image.NEAREST); sheet.paste(b, (480, 400), b)
        sheet.paste(s.resize((720, 600), Image.NEAREST), (768, 0))
        sheet.save(sys.argv[1])
