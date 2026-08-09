import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Standard Vite + React config. No custom aliasing yet — kept minimal per
// Phase 1 scope; add path aliases later only if the project genuinely
// needs them.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
});
