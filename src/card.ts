/** The animated picture that goes out with a shared result. It is drawn on the player's own device, and loaded only on the result screen. */
import { applyPalette, GIFEncoder, quantize } from 'gifenc'
import times from './frames.json'
import type { Mark } from './game'
import type { Shopper } from './shoppers'

const W = 540, H = 720, SPRITE = 64, BIG = SPRITE * 6
const INK = '#2b1b2e', RED = '#e0342b', YELLOW = '#ffc82e', GREEN = '#3fa34d'
const COLOURS: Record<Exclude<Mark, '🎯'>, string> = { '🟩': GREEN, '🟨': YELLOW, '🟧': '#f58a1f', '🟥': RED, '⬛': INK }
const TITLE = 'Karantina', BODY = '"Rubik Variable"'

function text(c: CanvasRenderingContext2D, words: string, x: number, y: number, font: string, size: number, colour: string, room = W - 40) {
  c.font = `700 ${size}px ${font}, Arial, sans-serif`
  const wide = c.measureText(words).width
  if (wide > room) c.font = `700 ${Math.floor(size * room / wide)}px ${font}, Arial, sans-serif`
  c.fillStyle = colour
  c.fillText(words, x, y)
}

function framed(c: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, line: number, colour: string) {
  c.fillStyle = INK
  c.fillRect(x, y, w, h)
  c.fillStyle = colour
  c.fillRect(x + line, y + line, w - line * 2, h - line * 2)
}

/** A round pixel-art target, 11 by 11 pixels, for an exact price. */
function bullseye(c: CanvasRenderingContext2D, left: number, top: number, side: number) {
  const px = side / 11
  for (let y = 0; y < 11; y++) for (let x = 0; x < 11; x++) {
    const far = Math.hypot(x - 5, y - 5)
    if (far > 5.5) continue
    c.fillStyle = far > 4.4 ? INK : far > 3.2 ? RED : far > 1.5 ? '#fff' : RED
    c.fillRect(left + x * px, top + y * px, px, px)
  }
}

function draw(c: CanvasRenderingContext2D, sheet: HTMLImageElement, frame: number, name: string, score: number, marks: Mark[]) {
  const band = (y: number, h: number, colour: string) => { c.fillStyle = colour; c.fillRect(0, y, W, h) }
  band(0, 150, RED)
  band(150, 5, INK)
  band(155, 385, '#bfe3d0')
  band(540, 128, '#cfcad6')
  band(668, 52, INK)
  c.direction = 'rtl'
  c.textAlign = 'center'
  text(c, 'הקונה שיצא לי היום', W / 2, 40, BODY, 24, '#fff')
  text(c, name, W / 2, 122, TITLE, 84, '#fff')
  c.imageSmoothingEnabled = false
  c.drawImage(sheet, frame * SPRITE, 0, SPRITE, SPRITE, (W - BIG) / 2, 152, BIG, BIG)

  const digits = String(score)
  c.font = `700 124px ${TITLE}, Arial, sans-serif`
  const number = c.measureText(digits).width
  c.font = `700 24px ${BODY}, Arial, sans-serif`
  const unit = c.measureText('נקודות').width
  const tag = Math.round(number + unit + 12 + 58), left = Math.round((W - tag) / 2)
  framed(c, left, 488, tag, 112, 5, YELLOW)
  c.textAlign = 'left'
  text(c, 'נקודות', left + 29, 582, BODY, 24, INK)
  text(c, digits, left + 29 + unit + 12, 582, TITLE, 124, INK)
  c.textAlign = 'center'

  const side = 44, gap = 8, row = marks.length * (side + gap) - gap
  marks.forEach((mark, i) => { // right to left, as in the shared text
    const x = (W + row) / 2 - side - i * (side + gap)
    if (mark === '🎯') bullseye(c, x, 612, side)
    else framed(c, x, 612, side, side, 4, COLOURS[mark])
  })
  text(c, 'המחיר לצרחן · hamechir.pages.dev', W / 2, 701, BODY, 22, '#fff')
}

export async function resultGif(who: Shopper, score: number, marks: Mark[]): Promise<File> {
  const sheet = new Image()
  sheet.src = `./shoppers/${who.id}-frames.png`
  await Promise.all([sheet.decode(), document.fonts.load(`700 84px ${TITLE}`, `${who.name}0`), document.fonts.load(`700 24px ${BODY}`, 'אa')])
  const canvas = document.createElement('canvas')
  canvas.width = W
  canvas.height = H
  const c = canvas.getContext('2d', { willReadFrequently: true })!
  const delays = times[who.id]
  const size = W * H * 4
  const all = new Uint8Array(size * delays.length)
  for (let i = 0; i < delays.length; i++) {
    draw(c, sheet, i, who.name, score, marks)
    all.set(c.getImageData(0, 0, W, H).data, i * size)
  }
  const palette = quantize(all, 127) // one palette for all frames, so colours that appear only later are kept and nothing flickers
  const same = palette.length // one more colour, see-through: marks what did not change since the last frame, so the file stays small
  palette.push([0, 0, 0])
  const colours = palette.slice(0, same)
  const gif = GIFEncoder()
  let last: Uint8Array | null = null
  for (let i = 0; i < delays.length; i++) {
    await new Promise(next => setTimeout(next)) // lets the screen answer taps between frames
    // A copy, not subarray: gifenc reads the whole buffer behind a view, which made every frame the first one.
    const now = applyPalette(all.slice(i * size, (i + 1) * size), colours)
    const before = last
    gif.writeFrame(before ? now.map((colour, at) => (colour === before[at] ? same : colour)) : now, W, H,
      { palette: before ? undefined : palette, delay: delays[i], transparent: before !== null, transparentIndex: same, dispose: 1 })
    last = now
  }
  gif.finish()
  return new File([gif.bytes()], 'hamechir-latzarchan.gif', { type: 'image/gif' })
}
