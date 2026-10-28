import { readdir, readFile } from "node:fs/promises";
import { resolve } from "node:path";
const root = resolve("dist");
const lessons = JSON.parse(await readFile("rayfin/functions/src/lessons.json", "utf8"));
async function walk(path) {
  for (const entry of await readdir(path, { withFileTypes: true })) {
    const child = resolve(path, entry.name);
    if (entry.isDirectory()) await walk(child);
    else {
      const text = await readFile(child, "utf8");
      if (/Synthetic OMOP evidence readiness|source_tables_uri|No assessable denominator:|LOCAL REVIEW ONLY/.test(text)) {
        throw new Error(`Protected content or preview code leaked into ${entry.name}`);
      }
      for (const lesson of lessons) {
        if (text.includes(lesson.body) || text.includes(JSON.stringify(lesson.body).slice(1, -1))) {
          throw new Error(`Protected lesson ${lesson.id} leaked into ${entry.name}`);
        }
      }
    }
  }
}
await walk(root);
console.log("Production static assets contain neither lesson bodies nor local-preview controls.");
