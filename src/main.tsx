import '@fontsource/karantina/400.css'
import '@fontsource/karantina/700.css'
import '@fontsource-variable/rubik'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import { handover } from './handover'
import { startMetrics } from './metrics'
import { load, save } from './store'
import './style.css'

const moved = handover(location.hash, load())
if (moved) {
  save(moved)
  history.replaceState(null, '', location.pathname + location.search) // so the address can be copied without it
}

startMetrics()
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
