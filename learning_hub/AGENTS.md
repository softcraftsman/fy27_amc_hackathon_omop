# Learning hub

Rayfin app with no app roles: open to anyone with Fabric access to the item.
Read https://rayfin.ai/docs/reference/agent-rules.md before changing SDK code.
All Rayfin packages are pinned to 1.36.2; use Stage 3 decorators.

- `src` is the static shell only. Never import lesson JSON or backend modules.
- `rayfin/functions/src` holds server-only lessons and reads `workshop.LessonRelease`.
- Release is controlled only by SQL (`tools/release.sql`); there is no browser write path.
- `tools/preview.mjs` is a loopback-only simulation, never a deployment.
- Run `npm test`, `npm run build`, `npm run check:static`, and the Functions build.
