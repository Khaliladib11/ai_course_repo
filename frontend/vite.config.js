import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// local.sh exports BACKEND_PORT when port 8000 is taken.
const backendPort = process.env.BACKEND_PORT || '8000'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': `http://127.0.0.1:${backendPort}` } },
})
