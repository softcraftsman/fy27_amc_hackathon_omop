import sql from "mssql";
import type { Store } from "./gates.js";

export class SqlStore implements Store {
  pool: sql.ConnectionPool;
  constructor(pool: sql.ConnectionPool) { this.pool = pool; }

  async released() {
    const result = await this.pool.request()
      .query("SELECT pageId FROM workshop.LessonRelease WHERE released = 1");
    return new Set<string>(result.recordset.map(row => row.pageId as string));
  }
}
