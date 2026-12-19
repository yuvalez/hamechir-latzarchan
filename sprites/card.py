"""Draw the 1200x630 picture shown when the game's link is shared. Needs `pnpm install` for the title font."""
from PIL import Image, ImageDraw, ImageFont

from draw import OUT, PAL, screamer
from scenery import store

FONT = OUT.parent.parent / "node_modules/@fontsource/karantina/files/karantina-hebrew-700-normal.woff"
W, H, S = 1200, 630, 7  # the storefront at 7x is 1260 wide; its edges are cut off evenly


def title(d: ImageDraw.ImageDraw, text: str, middle: tuple[int, int], size: int) -> None:
    font = ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.BASIC)
    d.text(middle, text[::-1], font=font, fill="#ffffff", anchor="mm")  # basic layout is left to right


if __name__ == "__main__":
    shop = store()
    shop = shop.resize((shop.width * S, shop.height * S), Image.NEAREST)
    card = Image.new("RGB", (W, H), PAL["red"])
    card.paste(shop.crop((30, 44 * S, 30 + W, 44 * S + H - 200)), (0, 200))  # the sign is redrawn, to fit the title
    d = ImageDraw.Draw(card)
    d.rectangle((0, 186, W, 199), fill=PAL["darkred"])
    title(d, "המחיר לצרחן", (W // 2, 90), 200)
    who = screamer(3).im.resize((64 * S, 64 * S), Image.NEAREST)
    card.paste(who, ((W - who.width) // 2, H - who.height + 14), who)
    card.quantize(64, dither=Image.Dither.NONE).save(OUT.parent / "card.png", optimize=True)
