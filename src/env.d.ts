/// <reference types="vite/client" />
declare module "@fontsource/karantina/*"
declare module "@fontsource-variable/rubik"
declare module "gifenc" {
  type Palette = number[][]
  export function quantize(rgba: Uint8Array, maxColors: number): Palette
  export function applyPalette(rgba: Uint8Array, palette: Palette): Uint8Array
  export function GIFEncoder(): {
    writeFrame(index: Uint8Array, width: number, height: number, opts: { palette?: Palette; delay: number; transparent: boolean; transparentIndex: number; dispose: number }): void
    finish(): void
    bytes(): Uint8Array<ArrayBuffer>
  }
}
