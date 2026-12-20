import { track } from './metrics'

/** The game's own address, left out of what is shared from a test copy. */
export const siteUrl = () => ['localhost', '127.0.0.1'].includes(location.hostname) ? '' : location.origin + location.pathname

const hasSheet = () => 'share' in navigator && matchMedia('(pointer: coarse)').matches

/** Whether the share sheet takes this file; where it does not, the file is offered as a download. */
export const canSend = (file: File) => hasSheet() && (navigator.canShare?.({ files: [file] }) ?? false)

/** Phones open their share sheet, others copy. Returns what to tell the player, if anything. */
export async function share(text: string, done: 'share_done' | 'cart_share', file?: File | null): Promise<string> {
  if (hasSheet()) {
    try { await navigator.share(file && canSend(file) ? { text, files: [file] } : { text }); track(done); return '' } catch (e) { if ((e as Error).name === 'AbortError') return '' }
  }
  try { await navigator.clipboard.writeText(text); track(done); return 'הועתק. אפשר להדביק בקבוצה.' }
  catch { return 'ההעתקה נחסמה בדפדפן.' }
}
