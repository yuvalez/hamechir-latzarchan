import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Relative base: the built site works from any folder on any static host.
export default defineConfig({ base: './', plugins: [react()] })
