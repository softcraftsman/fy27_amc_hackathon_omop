import { createServer } from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import { resolve, extname, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { LearningHub, HubError } from "../rayfin/functions/src/gates.ts";
import { PreviewStore } from "./sqlite-store.ts";

const root = fileURLToPath(new URL("../", import.meta.url));
const built = spawnSync(process.execPath, [resolve(root, "node_modules/vite/bin/vite.js"),
  "build", "--mode", "local-preview", "--outDir", "preview-dist"], { cwd: root, stdio: "inherit" });
if (built.status !== 0) process.exit(1);
const port = Number(process.env.PREVIEW_PORT || 4177);
const origin = `http://127.0.0.1:${port}`;
const staticRoot = resolve(root, "preview-dist");
const state = process.env.PREVIEW_STATE || resolve(root, "../.workspace/learning-hub-preview");
await mkdir(state, { recursive: true });
const store = new PreviewStore(resolve(state, "gates.sqlite"));
const lessons = JSON.parse(await readFile(resolve(root, "rayfin/functions/src/lessons.json"), "utf8"));
const hub = new LearningHub(store, lessons);
const released = process.env.PREVIEW_RELEASED ?? "all";
for (const lesson of lessons) store.setReleased(lesson.id, released === "all" || released.split(",").includes(lesson.id));

const server = createServer(async (req, res) => {
  res.setHeader("Cache-Control", "no-store, private");
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("Referrer-Policy", "no-referrer");
  res.setHeader("Content-Security-Policy",
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'");
  const json = (status, data) => {
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(data));
  };
  try {
    if (req.headers.host !== `127.0.0.1:${port}`) throw new HubError(403, "Local preview only.");
    const url = new URL(req.url, origin);
    if (req.method === "POST") {
      if (req.headers.origin !== origin || !String(req.headers["content-type"]).startsWith("application/json")) throw new HubError(403, "Invalid origin.");
      let raw = "";
      for await (const chunk of req) {
        raw += chunk;
        if (Buffer.byteLength(raw) > 16384) throw new HubError(413, "Request too large.");
      }
      const input = JSON.parse(raw || "{}");
      if (url.pathname !== "/api/workshop") throw new HubError(404, "Unavailable.");
      const result = input.action === "catalog" ? await hub.catalog() :
        input.action === "read" ? await hub.read(input.input) :
        (() => { throw new HubError(400, "Invalid action."); })();
      return json(200, { ok: true, data: result });
    }
    if (req.method !== "GET") throw new HubError(405, "Unavailable.");
    const path = resolve(staticRoot, "." + decodeURIComponent(url.pathname === "/" ? "/index.html" : url.pathname));
    if (!path.startsWith(staticRoot + sep) || path.endsWith(".map")) throw new HubError(404, "Unavailable.");
    const bytes = await readFile(path);
    const type = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css" }[extname(path)];
    res.writeHead(200, { "Content-Type": type || "application/octet-stream" });
    res.end(bytes);
  } catch (error) {
    json(error instanceof HubError ? error.status : 404, {
      ok: false, error: error instanceof HubError ? error.message : "Unavailable.",
    });
  }
});
server.listen(port, "127.0.0.1", () => console.log(`Local-only preview ready: ${origin}`));
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => server.close(() => {
  store.close(); process.exit(0);
}));
