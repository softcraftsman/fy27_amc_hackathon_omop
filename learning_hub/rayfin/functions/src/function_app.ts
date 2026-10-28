import { AudienceType, UserDataFunctions, type RayfinContext } from "@microsoft/fabric-user-data-functions";
import sql from "mssql";
import { HubError, LearningHub, type Lesson } from "./gates.js";
import { SqlStore } from "./sql-store.js";
import lessons from "./lessons.json" with { type: "json" };

type AppSchema = { WorkshopMember: { id: string; subject: string } };
const udf = new UserDataFunctions();

async function dispatch(
  ctx: RayfinContext<AppSchema, AudienceType.Sql>,
  action: string,
  input: string,
): Promise<string> {
  let pool: sql.ConnectionPool | undefined;
  try {
    const server = ctx.Secrets.WORKSHOP_SQL_SERVER;
    const database = ctx.Secrets.WORKSHOP_SQL_DATABASE;
    if (!/^[a-zA-Z0-9.-]+\.database\.fabric\.microsoft\.com$/.test(server) || !database) {
      throw new HubError(503, "App configuration unavailable.");
    }
    pool = new sql.ConnectionPool({
      server, database, options: { encrypt: true, trustServerCertificate: false },
      authentication: { type: "azure-active-directory-access-token", options: { token: ctx.Tokens.Sql } },
    });
    await pool.connect();
    const hub = new LearningHub(new SqlStore(pool), lessons as Lesson[]);
    let data: unknown;
    if (action === "catalog") data = await hub.catalog();
    else if (action === "read") data = await hub.read(input);
    else throw new HubError(400, "Invalid action.");
    return JSON.stringify({ ok: true, data });
  } catch (error) {
    return JSON.stringify({
      ok: false,
      status: error instanceof HubError ? error.status : 503,
      error: error instanceof HubError ? error.message : "Service unavailable. No content returned.",
    });
  } finally {
    await pool?.close();
  }
}

udf.func("workshop", async (
  action: string,
  input: string,
  ctx: RayfinContext<AppSchema, AudienceType.Sql>,
): Promise<string> => dispatch(ctx, action, input), []);
