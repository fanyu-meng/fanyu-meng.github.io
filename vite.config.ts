import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";
import { creationStatsPlugin } from "./scripts/creation-stats";
import { englishPagePlugin } from "./scripts/english-page";

// In-article videos live in largeFiles (published at /largeFiles/), title videos in the acoustics-media-N sites.
// Local development and preview read the published copy.
const media = { target: "https://fanyumeng.com", changeOrigin: true };
const mediaProxy = { "/largeFiles": media, "^/acoustics-media-\\d+/": media };

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  base: "/", // GitHub Pages base path (use "/repository-name/" if not using username.github.io)
  server: {
    host: "::",
    port: 8080,
    proxy: mediaProxy,
  },
  preview: {
    proxy: mediaProxy,
  },
  plugins: [react(), creationStatsPlugin(), englishPagePlugin(), mode === "development" && componentTagger()].filter(Boolean),
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
}));
