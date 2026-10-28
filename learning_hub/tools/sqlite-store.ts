import { DatabaseSync } from "node:sqlite";
import type { Store } from "../rayfin/functions/src/gates.ts";

export class PreviewStore implements Store {
  db: DatabaseSync;
  constructor(path: string) {
    this.db = new DatabaseSync(path);
    this.db.exec("CREATE TABLE IF NOT EXISTS release(id TEXT PRIMARY KEY, released INTEGER)");
  }
  async released() {
    return new Set(this.db.prepare("SELECT id FROM release WHERE released=1").all().map(row => row.id as string));
  }
  setReleased(id: string, released: boolean) {
    this.db.prepare("INSERT INTO release VALUES(?,?) ON CONFLICT(id) DO UPDATE SET released=excluded.released")
      .run(id, Number(released));
  }
  close() { this.db.close(); }
}
