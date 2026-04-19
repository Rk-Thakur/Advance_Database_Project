import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "../static",
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    // API: run FastAPI on http://127.0.0.1:8000 (see scripts/run_api.sh or `npm run dev` at repo root).
    // The React app calls that URL directly (CORS), so no proxy is required.
  },
});
