import '@fontsource/karantina/400.css'
import '@fontsource/karantina/700.css'
import '@fontsource-variable/rubik'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import { startMetrics } from './metrics'
import './style.css'

startMetrics()
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
