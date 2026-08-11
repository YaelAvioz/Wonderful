import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Forward /api/* to the FastAPI server so the browser never sees a CORS request.
      // Use 127.0.0.1, not localhost: Node can resolve "localhost" to the IPv6
      // ::1, while uvicorn's default bind (127.0.0.1) is IPv4-only, which makes
      // the proxy fail with ECONNREFUSED even though the API server is up.
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: path => path.replace(/^\/api/, ''),
      },
    },
  },
})
