import { track } from './metrics'

/** The game's own address, left out of what is shared from a test copy. */
export const siteUrl = () => ['localhost', '127.0.0.1'].includes(location.hostname) ? '' : location.origin + location.pathname

/** Phones open their share sheet, others copy. Returns what to tell the player, if anything. */
export async function share(text: string, done: 'share_done' | 'cart_share'): Promise<string> {
  if (navigator.share && matchMedia('(pointer: coarse)').matches) {
    try { await navigator.share({ text }); track(done); return '' } catch (e) { if ((e as Error).name === 'AbortError') return '' }
  }
  try { await navigator.clipboard.writeText(text); track(done); return 'הועתק. אפשר להדביק בקבוצה.' }
  catch { return 'ההעתקה נחסמה בדפדפן.' }
}
