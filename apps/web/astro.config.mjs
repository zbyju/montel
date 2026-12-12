import { defineConfig } from "astro/config";

import react from "@astrojs/react";
import tailwindcss from "@tailwindcss/vite";
import node from "@astrojs/node";
import sitemap from "@astrojs/sitemap";

// https://astro.build/config
export default defineConfig({
  server: {
    port: 8080,
  },
  site: "https://jurica-montel.cz",
  integrations: [react(), sitemap()],
  prefetch: true,
  vite: {
    plugins: [tailwindcss()],
  },
  output: "static",
  adapter: node({
    mode: "standalone",
  }),
});
