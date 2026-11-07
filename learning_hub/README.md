# OMOP Learning Hub

Native Rayfin shell for the twelve course lessons. There are no app roles and no
user management: anyone who can open the Fabric App sees the course navigation.
A facilitator-controlled table, `workshop.LessonRelease`, decides which lessons
appear. Lesson bodies stay in the Functions backend and are returned only for
released lessons.
Availability updates on manual **Refresh lessons**, navigation, or sign-in, not
on a timer or tab focus. Already displayed content remains until the next check.

## Local review

From this directory, run `npm install` and `npm run preview:local`, then open
`http://127.0.0.1:4177`. All lessons are released by default; set
`PREVIEW_RELEASED=01_intro,03_lab1_omop_notebook` to try a subset. The preview
binds only to loopback and is not a deployment.

Run `npm test`, `npm run build`, and `npm run check:static`.
Node 24+ is required for the local SQLite preview/tests.

The four labs target 30–40 minutes each, using short Fabric notebook Copilot
prompts and manual fallbacks. Learners create a schema-enabled lakehouse with
approved OMOP shortcuts in their capacity-backed assigned participant workspace.
Labs 1-3 reuse one
notebook for source checks, two analytical Delta tables, and charts. Lab 4
selects the summary tables directly in a Data Agent. The path connects
reproducible analysis and visual evidence with checked conversational answers.
Setup covers account and capacity requirements; source permissions, AI settings,
and participant end-to-end rehearsal remain separate prerequisites.
Lesson source and offline HTML filenames describe the current lab content.
Internal lesson IDs and SQL release keys retain their original values, mapped
by the guidance builder, so protected-app bookmarks and release decisions survive.

## Native Fabric deployment

1. `npx rayfin login`, review `npx rayfin up --dry-run --workspace-id <id>`, then
   `npx rayfin up --workspace-id <id>`.
2. Run `tools\initialize.sql` against the app child SQL database. It creates only
   `workshop.LessonRelease`; intro and setup start open, and the other ten lessons
   start closed. Existing release decisions are preserved.
3. Set `WORKSHOP_SQL_SERVER` and `WORKSHOP_SQL_DATABASE` with `npx rayfin secret set`.
4. Re-run `npx rayfin up`.
5. Release or withdraw lessons by editing and running `tools\release.sql`
   (`sqlcmd -S <server>,1433 -d <db> -G -i tools\release.sql`). Navigation updates
   when participants select **Refresh lessons**; no redeploy is needed.
6. Share the App with participants (Run and interact) and verify Catalog discovery.

Withdrawal cannot erase content a participant has already read.
