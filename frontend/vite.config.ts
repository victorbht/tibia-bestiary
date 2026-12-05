import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { offlineFiles, serviceWorkerSource } from "./pwa-worker.mjs";

export default defineConfig({
  plugins: [react(), {
    name: 'tracker-offline-tools',
    enforce: 'post',
    apply: 'build',
    generateBundle(_options, bundle) {
      const files = offlineFiles(bundle);
      const hash = createHash('sha256').update(serviceWorkerSource(files, '')).update(String(bundle['offline.html']?.source ?? ''));
      for (const file of files.filter(file => !file.startsWith('/assets/') && file !== '/offline.html')) {
        hash.update(readFileSync(new URL(`./public${file}`, import.meta.url)));
      }
      const version = hash.digest('hex').slice(0, 16);
      this.emitFile({type: 'asset', fileName: 'sw.js', source: serviceWorkerSource(files, version)});
    },
  }],
  build: {rollupOptions: {input: {
    main: fileURLToPath(new URL('./index.html', import.meta.url)),
    offline: fileURLToPath(new URL('./offline.html', import.meta.url)),
  }}},
  server: {port: 5173},
});
