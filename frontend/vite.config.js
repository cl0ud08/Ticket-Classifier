import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // The backend only allows this port, so do not switch to another one.
  server: { port: 5173, strictPort: true },
});
