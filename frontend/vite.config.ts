// Configuracao do servidor de desenvolvimento do frontend.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  // Plugin oficial para React.
  plugins: [react()],
  server: {
    // Mantemos host e porta fixos para simplificar o pareamento com o backend local.
    host: "127.0.0.1",
    port: 5173,
  },
});
