# OMOP learning hub: native Fabric App (Rayfin) deployment

**Status: local deliverables only. Not published, deployed, connected to Git, or shared in Fabric.**  
**Microsoft Learn capability review: 26 October 2026.**

The deployment target is **Microsoft Fabric Apps (preview), built on Rayfin**.
It is **not an Org app or Power BI workspace app**. The app will use Fabric-hosted
frontend assets, Fabric-brokered Entra SSO, and native backend/data services for
workshop authorization and release state. No external guidance host is required
by the selected architecture.

The current deliverables include the reviewed static course package and the
[`learning_hub`](../learning_hub/README.md) Rayfin project: protected lesson reads,
a SQL-table release control (`workshop.LessonRelease`), and a loopback-only
preview. **Simplified design: there are no app roles or per-user authorization;
the Admin/Coach/Participant sections below are superseded.** The App is deployed to
AMC-HDAA-DE but not yet shared, and no lessons are released.
Nothing in the local build creates a workspace item, grants access, starts Fabric
compute, or publishes an app.
The workspace's earlier F8 assignment is historical context, not a current capacity or readiness check.
The intended platform workspace is **AMC-HDAA-DE**, which hosts the separately
rehearsed OMOP reference solution. That rehearsal does not establish current App
prerequisites or participant readiness; local definitions alone are not evidence
of live items. The learning-App build did not recheck the live workspace.

## What is ready locally

| Deliverable | Purpose |
|---|---|
| `hackathon_guidance/app/index.html` | Offline course index with navigation only; no lesson bodies |
| `hackathon_guidance/app/01_intro.html` through `12_cms_reference.html` | Twelve independent lesson documents, each with its own styles, navigation, and previous/next links |
| `hackathon_guidance/app/manifest.json` | Deterministic source, generator, and output hashes; unresolved-reference review list; no workspace or hosting binding |
| `hackathon_guidance/diagrams/` | Reviewed, locally rendered SVGs and source/toolchain/hash receipt; graphics are embedded in the corresponding lesson HTML |
| `organizer/tools/build_guidance_app.py` | Standard-library-only local packager with drift and link checks |
| `learning_hub/` | Native App source, Functions backend, SQL initialization script, and explicitly simulated local role preview |
| `organizer/tools/build_learning_hub.py` | Compiles reviewed lessons into backend-only content and copies the shared theme |
| This guide | Reviewed capabilities, app navigation, permissions, and a gated manual publishing procedure |

Each lab targets 30–40 minutes, with short Fabric notebook Copilot prompts,
fallback snippets or manual steps, and a checkpoint. Participants create
`OMOP_Learning_Lakehouse` with schemas and approved OMOP shortcuts in
the assigned Fabric-capacity workspace. Labs 1-3 reuse one notebook for exploration,
saved analytical summaries and charts; Lab 4 selects those summaries directly
in a lakehouse Data Agent. No Power BI items or Pro/PPU are required.
`AMC_OMOP_Lab_Reference` is an optional independent fictional example, not
the core source or a replacement for live participant validation.
Rehearse the full revised path under a genuine Free identity; local builds
do not establish source access, agent answers, or timed completion.

Open `hackathon_guidance/app/index.html` directly in a browser for review. No local server,
external scripts, telemetry, runtime downloads, or data connections are required.
External hyperlinks navigate only when selected. Images are represented as links or source
references, not fetched. Tables and code blocks scroll horizontally when needed.
Mermaid flowcharts render as embedded SVG graphics, not code-only placeholders.
They inherit the page's light/dark colors, retain a collapsible source equivalent,
and scroll inside their own region at readable size rather than widening the page.
The hub follows the Clawpilot light/dark theme, OS preference, and optional
`?scoutTheme=light` / `?scoutTheme=dark` override. All lessons remain available without JavaScript.
Each page can also be opened directly, without first visiting the index. No lesson
body is embedded in the index or in a sibling lesson. The course's learning/data
dependencies are unchanged by separating its documents.
The **Course menu** expands/collapses with a mouse, touch, Enter, or Space. It starts
collapsed below 54rem and expanded on wider screens, and adapts when crossing that
breakpoint. With JavaScript disabled it starts expanded and still toggles natively.
Collapsing it on desktop also gives the lesson the full content width.

**This is an unrestricted static review package, not the role-controlled participant
application.** Microsoft Entra sign-in and the Admin/Coach/Participant release
contract below are implemented separately in `learning_hub` and still require a
native runtime pilot. They are not implemented by separate HTML files or this manifest.

The numbered Markdown pages remain authoritative. Do not edit the generated HTML.
The existing `organizer/tools/build_site.py` is a separate **Jekyll site preparer**:
it adds front matter, rewrites page links, and relies on a hosted theme/build pipeline.
It is not a single-file renderer or a Fabric publisher. The offline packager keeps that
pipeline unchanged and uses a small escaped Markdown subset without a frontend framework.
These are two outputs from the same teaching sources, not two curricula.
The legacy `.github/site/_config.yml` selects `jekyll-theme-hacker`; its
`_includes/head-custom.html` loads Mermaid from a CDN. Those templates were inspected,
not reused: their external runtime is incompatible with the offline requirement.
The hub uses the pinned local Mermaid CLI at build time instead. The Python packager
verifies the checked-in graphic/source/toolchain hashes, removes active/unsupported SVG
content and renderer styling, applies Clawpilot colors, and embeds each graphic in
only its own lesson. No Mermaid library, CDN, or image request is needed in the browser.
Existing website release mechanisms do not confer security on this offline artifact.

The separately maintained `.github/workflows/publish-guidance.yml` is now an
**optional, manual public release**, triggered only by `workflow_dispatch`.
Its `publish_public` acknowledgement defaults to **false**; only an explicit
true acknowledgement enables the public-repository publishing step. It builds
the legacy Jekyll output, not this offline hub, and is **not a native Fabric Apps
deployment**. Do not dispatch it during preparation or interpret
`robots.txt`/`noindex` as authentication. Public publication requires its own
content review and explicit approval; this guide does not authorize it.

### Build after the final course edits

Run from the repository root:

```powershell
python organizer/tools/build_guidance_app.py --strict-links
python organizer/tools/build_guidance_app.py --check --strict-links
python -m unittest discover -s organizer/tools/tests -p test_build_guidance_app.py -v
```

For a changed or new Mermaid fence, install the pinned npm development dependencies
and regenerate the diagrams and pages together:

```powershell
npm install --no-audit --no-fund
npm run build:guidance
npm run test:guidance-ui
```

The renderer uses local headless Chrome via Puppeteer, not an external rendering
service. Retain the generated `diagrams` directory and its receipt in Git alongside
the HTML. Normal Python builds/checks consume those reviewed graphics and need no
Node/browser installation. Missing, changed, or tampered graphics, or a changed npm
lock/toolchain, fail the build rather than quietly reverting to code-only diagrams.
`--check` never renders or writes diagrams. Browser checks cover expansion/collapse,
keyboard controls, small-screen layout, both diagram themes, and no-JavaScript use.

`--check` compares the index, every lesson, and manifest bytes without writing. Source changes, generator
changes, missing outputs, and manually edited outputs cause drift failure. No timestamps,
machine paths, tenant IDs, or physical item IDs are emitted in the manifest.
Missing required pages, unclosed fenced code blocks, and malformed tables fail the build.
Obsolete numbered lesson HTML files also fail build/check and require explicit
review and cleanup; the packager never silently deletes other files.

The supported Markdown subset includes headings, paragraphs, ordered/unordered nested
lists, fenced code, inline code, emphasis, links, pipe tables, blockquotes, and
`!!! note/tip/warning`-style indented admonitions, and closed reference blocks
(`::: details Title` through `:::`). Raw HTML is escaped, not executed.
This is not a general CommonMark engine. Review unfamiliar Markdown syntax visually.

Canonical course links become relative `.html` links with validated heading fragments;
same-page heading links remain local anchors. Unknown
numbered course links, missing heading fragments, and unsafe URL schemes fail
`--strict-links`. Other repository paths are visibly marked **source references**, recorded
as `source-reference-not-bundled`, and deliberately not turned into broken offline file links.
Review these references and provide an approved repository/download location separately
if learners need those artifacts. The manifest is a **local provenance receipt**, not a
Fabric app definition, item definition, deployment manifest, or REST payload.

## Selected runtime: Fabric Apps / Rayfin

Microsoft documents native Fabric Apps as managed applications with TypeScript
models, generated GraphQL APIs, authentication, and static hosting [1-5].

| Component | Native platform capability | Workshop requirement |
|---|---|---|
| Frontend | Static hosting built/deployed with `rayfin up` | Independent lesson routes, responsive menu, inline SVGs, Clawpilot theme |
| Sign-in | Fabric-brokered Microsoft Entra SSO for deployed apps | Require signed-in users with app access; no custom external identity provider |
| Data and APIs | TypeScript model decorators generate SQL schema, GraphQL endpoints, and permission policies | Persistent page revisions, releases, approved identity/role mapping, and audit |
| Server logic | Rayfin Functions for logic that must not run in a browser | Authorization/concurrency/audit logic not expressible in verified model policies |
| Deployment | Rayfin CLI creates/updates a native Fabric App and its enabled child services | Explicit target workspace, reviewed dry-run, then separately approved apply |

The existing static packager is reusable content tooling, **not** a Rayfin project.
The separate [`learning_hub`](../learning_hub/README.md) project supplies the
Rayfin configuration, static shell, scoped identity entity, protected Functions,
SQL release/audit state, and a loopback-only role preview. Its native identity
mapping, SQL bootstrap/access, and runtime isolation still require a restricted
Fabric pilot before sharing. Do not
invent an item definition or assume the Fabric REST tooling for other item types
can create/deploy this app. Use the supported Rayfin workflow.

### Protected lesson delivery

Fabric Apps can protect static assets using item access, but that is only an
outer authentication gate [1, 4]. Every app reader could otherwise retrieve all
lesson files in that static bundle. Therefore:

- Publish only the frontend shell and nonrestricted assets as static content.
  Do **not** publish the current unrestricted review directory as the participant app.
- Store lesson bodies and their diagrams behind authorized native data/API access.
  The backend must enforce role and released revision before returning a body.
- Preserve each lesson's independent route; generate navigation from the caller's
  authorized pages. A route is not permission to read its content.
- Use verified Rayfin model policies and/or Functions for enforcement, never
  client-only filtering. Validate the installed SDK's custom role/identity mapping
  before choosing claim-based roles versus protected membership records.
- Links to notebooks, lakehouses, and Data Agents grant no authoring or source
  permission. These remain separately built, validated, and shared lab artifacts.

## Proposed navigation

Use these sections and labels in the native frontend. The static review package
already uses this order and the paths below. The protected app must preserve
stable page IDs/routes without copying all lesson bodies into its static assets.

| Section | Label | Authoritative source | Independent page |
|---|---|---|---|
| Start | 01 · Introduction | `01_intro.md` | `01_intro.html` |
| Start | 02 · Environment check | `02_environment_check.md` | `02_environment_check.html` |
| Guided labs | 03 · Lab 1: Notebook | `03_lab1_omop_notebook.md` | `03_lab1_omop_notebook.html` |
| Guided labs | 04 · Lab 2: Analytical tables | `04_lab2_omop_analytical_tables.md` | `04_lab2_omop_analytical_tables.html` |
| Guided labs | 05 · Lab 3: Notebook charts | `05_lab3_omop_notebook_charts.md` | `05_lab3_omop_notebook_charts.html` |
| Guided labs | 06 · Lab 4: Lakehouse agent | `06_lab4_omop_data_agent.md` | `06_lab4_omop_data_agent.html` |
| Open hack | 07 · Kickoff | `07_open_hack_kickoff.md` | `07_open_hack_kickoff.html` |
| Open hack | 08 · Challenges | `08_open_hack_challenges.md` | `08_open_hack_challenges.html` |
| Open hack | 09 · Architecture | `09_architecture.md` | `09_architecture.html` |
| Stretch | 10 · Foundry | `10_foundry_stretch.md` | `10_foundry_stretch.html` |
| Optional references | 11 · OMOP reference | `11_omop_data_reference.md` | `11_omop_data_reference.html` |
| Optional references | 12 · CMS reference | `12_cms_reference.md` | `12_cms_reference.html` |

Suggested overview header:

> **OMOP: build, verify, explain.** Start with the environment check, then carry
> one checked result through notebook exploration, analytical lakehouse tables,
> notebook charts, and a lakehouse Data Agent. Bring those skills into your team's open hack.

Source and offline HTML filenames describe the current labs. The guidance builder
maps Lab 2 and Lab 3 to the original internal lesson IDs
`04_lab2_omop_semantic_model` and `05_lab3_omop_report`; protected-app bookmarks
and SQL release decisions remain unchanged. The protected content build rewrites
offline page links to those stable IDs before the normal release filtering.

Progression remains facilitated through checkpoints. The static package exposes all
lessons by design; separating files is preparation for a protected host, not access
control. Hiding navigation, publishing fewer links, or adding a browser role
selector cannot prevent access through direct URLs.

## Entra role and page-release contract

The native application will use **Fabric-brokered Microsoft Entra SSO** with
assigned workshop roles. Fabric Apps is the selected host, not an open hosting
decision. The local implementation is in `learning_hub`; native role mapping/
bootstrap, deployment preflight, and runtime acceptance remain outstanding.
Do not assume a separate Entra
app registration or external host is required; validate the native SSO integration.
Do not treat the current generated files as an authenticated application or expose
their directory as a participant site.

### Permission matrix

| Action | Admin | Coach | Participant |
|---|---|---|---|
| Read released pages | Yes | Yes | Yes |
| Read unreleased pages | Yes | Yes | No |
| Read workshop release controls/status | Yes | Yes, read-only | No administrative view |
| Release or withdraw an individual page | Yes | No | No |
| Modify other workshop controls | Yes, within explicitly implemented controls | No | No |

These are **application roles**, not Fabric workspace roles. Workshop Admin does not
grant Fabric workspace Admin, Entra tenant administration, permission to assign roles,
or source-data access. Coach does not need workspace author rights to read lessons.
Participants still need separately approved team authoring/source permissions for
the labs. Initial privileged role assignments require the authorized identity/app
owner and a verified native identity mapping; users must not choose or elevate
their own role in the application.

### Enforcement and state requirements

1. Authenticate each request using the approved Entra tenant and application.
   Validate identity/session or token signature, issuer, audience, tenant, and
   lifetime at the trusted host/backend. Resolve the workshop role from protected
   server-held membership linked to the validated identity subject, never browser
   storage, URL parameters, or untrusted headers.
   Deny anonymous users and authenticated users with no recognized workshop role.
   The implementation stores exactly one role per subject; duplicate/missing
   identity rows fail closed. Document session expiry and role-revocation delay.
2. Enforce role plus release state **before returning content**, including direct
   page URLs, fragments' parent documents, download/raw-source routes, APIs,
   alternate paths, search, and static assets containing lesson text. Do not leave
   a parallel public static directory, source repository/site, bulk download, or
   storage origin that bypasses these checks. All lesson bodies must remain on a
   protected origin; an authenticated shell around public lesson files is insufficient.
3. Generate participant navigation/search/previous-next links from authorized pages
   only. Never preload, embed, cache in a service worker, or send an unreleased body
   to a participant browser. The current review HTML includes all lesson labels;
   the future host must replace its navigation, not simply serve it unchanged.
   An unavailable linked lesson must fail closed even if its URL is guessed or copied.
   Return a consistent unavailable response without leaking the body or a raw error.
4. Persist release state centrally per workshop and stable page ID, not per browser.
   The initial policy is **all pages unreleased**, including setup and references,
   until an Admin releases them. Release is workshop-wide for participants, not
   individualized or cohort-specific. An Admin can release or withdraw any page
   independently; no prerequisite is an automatic unlock. Pedagogical and lab-table
   dependencies still apply. Review this initial policy before live configuration.
5. Bind release decisions to a reviewed content revision/hash. Newly added pages and
   changed revisions default to unreleased until approved. Store page ID, revision,
   release state, version, actor ID, and change time. Persist across restarts and
   multiple app instances; never fall back to released when state/storage is missing.
   Use versioned conditional writes to reject conflicting Admin updates.
6. Authorize every mutation on the server as Admin; hiding/disabled controls is only
   a UX aid. Reject Coach/Participant/unknown-role requests even when manually
   constructed. Validate page IDs and requested state; prevent path traversal and
   mass assignment. Use the approved host's CSRF/session protections for cookie
   authentication. Record successful changes and denied mutations in protected
   audit logs without tokens, secrets, or lesson/business-row payloads.
7. Support explicit withdrawal and refresh navigation on the next authorized request.
   Protected content responses must use appropriate private/no-store caching and
   must not enter shared/CDN caches. Recheck access after session/role changes.
   Withdrawal prevents subsequent retrieval; it **cannot erase content already
   read, photographed, printed, or downloaded**. Fail closed if policy cannot be read.

### Native pilot priorities and dependencies

| Priority | Task | Dependency / exit condition |
|---|---|---|
| P0 | Verify native Fabric Apps prerequisites and reviewed deployment target | Local project exists; enabled workload, supported region/capacity and approved workspace still require verification |
| P0 | Pilot implemented Fabric SSO and workshop authorization | Verified native subject mapping and owner-provisioned roles; direct URLs and origin cannot bypass enforcement |
| P0 | Initialize and validate implemented SQL release storage/audit | Reviewed app-control schema and app-identity access; deny on missing/unavailable state |
| P1 | Validate protected bodies and role-filtered navigation natively | Local preview passes; native transport, caching and no public-copy/preload checks remain |
| P1 | Validate Admin controls and Coach read-only views natively | Local policy/browser checks pass; native SQL concurrency, CSRF and audit remain to be tested |
| P1 | Run the acceptance matrix below with separate identities | Protected runtime and all controls complete; not satisfied by static packaging tests |
| P2 | Deploy native Fabric App and run restricted pilot | Acceptance passes; reviewed `rayfin up --dry-run` and separate live deployment/sharing approval |

### Required runtime acceptance checks

| Scenario | Expected result |
|---|---|
| Admin opens a never-released page | Full page; controls can release/withdraw it |
| Coach opens the same page | Full page and read-only control state; every mutation API denies |
| Participant opens a released page directly | Page allowed without visiting the index first |
| Participant opens an unreleased page by guessed URL, raw route, or download | No body returned; no bypass via public origin or source copy |
| Anonymous, wrong-tenant, expired-session, or unassigned user requests content | Denied; no lesson body or control access |
| Participant alters browser state, claims headers, or calls the Admin API | No privilege elevation or release-state change |
| Admin releases just one page, then the service restarts | Only that reviewed revision remains released; state survives restart |
| Admin withdraws a page or publishes a new revision | Subsequent participant requests deny until explicitly released; no shared-cache copy |
| Two Admins update the same version; storage becomes unavailable | Conflicting update rejected; unavailable policy never grants access |
| Participants navigate/search or inspect network traffic | Only released content delivered; no hidden unreleased bodies/prefetch |

These are native runtime requirements, **not claims of passing Fabric security
tests**. Local hub tests cover the release/role engine and simulated browser
flow; the separate static-package tests cover links, escaping, and provenance.
Neither establishes native SSO, GraphQL subject filtering, SQL authorization,
or deployed Functions behavior.

## Access: keep consumption separate from authoring

| Person | Least-privilege intent | Important boundary |
|---|---|---|
| Guidance reader | Fabric App **Run and interact** (Read and execute), plus a recognized workshop role | Item access alone does not release a lesson or grant workshop Admin [1] |
| Lab participant | Explicit author rights, normally **Contributor in the assigned team workspace**, for building lab artifacts | App access grants no source, notebook execution, or report/model authoring rights [6] |
| App maintainer | **Edit (Write)** on the Fabric App for code/schema/settings deployment | Workshop Admin controls releases, not necessarily deployment or tenant administration [1, 4] |
| Sharing owner | Authorized workspace admin with appropriate reshare permission | Do not grant reshare or workspace Admin to all learners [1] |
| Reviewer | Separate Admin, Coach, Participant, and denied test identities | A maintainer's successful preview is not evidence of participant isolation |

No roles are granted by these deliverables. Fabric Apps documentation distinguishes
item permissions from workspace roles; review actual item access and the default
Run and interact access for workspace members [1]. Do not make participants members
of the shared platform workspace merely to open the app. A team workspace author
role does not justify author access to the shared source or app.

Model/data security remains mandatory: evaluate model RLS/OLS, source permissions, exports,
and report dependencies independently. App links do not share their targets. Data Agent source
queries use the requesting user's permissions; model Read can suffice for agent queries,
whereas model/report authoring and Build permissions are separate concerns [9].

## License and AI readiness gates

These are documentation-based checks, **not claims about the target workspace**.

| Check | Review decision |
|---|---|
| Fabric Apps workload | Tenant admin must enable the preview workload for the approved users/groups; confirm supported region, assigned active capacity, and current availability [1, 3]. Do not change tenant settings automatically. |
| Historical **F8** | Confirm current capacity assignment, active state, region, license mode, and utilization. App hosting/backend/SQL child services consume capacity; an earlier F8 assignment is not a readiness or sizing result [1, 7]. |
| Native app readers | Verify Fabric App entitlement and item Run and interact permissions. Do not apply Org app/Power BI audience licensing assumptions to the native app [1]. |
| Free-only lab path | Lakehouse, notebook, analytical tables/charts and direct lakehouse Data Agent; no Power BI authoring or reference-report viewing dependency. Confirm the assigned workspace's active Fabric capacity, non-Power-BI authoring access and source permissions [7, 9]. |
| Copilot | Paid F2+ or P1+ and supported region; check tenant settings, allowed groups, and relevant workspace/capacity arrangements. A trial capacity is not the paid-capacity prerequisite [8]. |
| Data Agent | Paid F2+ or P1+ with Fabric enabled, applicable AI policy, and authorized data sources. App availability does not establish agent readiness [9]. |
| Foundry stretch | Separate optional service, access, resource, and spend review; not provisioned or bundled by this hub. |

Current F8, if confirmed paid and enabled, may meet the documented AI capacity floor;
that does **not** prove sufficient headroom for concurrent notebooks, table writes,
SQL queries, and AI traffic. Before any capacity recommendation, review current
utilization/throttling and a regional cost estimate. Do not silently resize, start a
trial, change tenant AI/data-residency policy, or enable cross-geo processing. If an AI
gate is not approved, use the curriculum's manual path or defer the affected lab.

## Data and artifact review

Before any hosted copy or workspace item is shared:

- The core course uses dynamic OMOP people/visit checks and two learner-owned
  analytical summaries. Keep **optional FIT: 10 fictional people: 3 up to date,
  2 potential gaps, 3 unknown, 2 not eligible**. Only 5 are assessable:
  **2 / 5 = 40%**, not 2 / 10. Keep this clearly separate from the **read-only
  Synthea OMOP candidate register of 26 track/candidate pairs**. Its population,
  person/event/concept counts and evidence readiness come from the actual
  current register, not fabricated fixed disease counts. Neither the fixture
  reference nor the register's expected shape proves live deployment or current data.
- Preserve `cdm`, `vocab`, `workshop`, `fixture`, and `ops` roles and the course's
  provenance/denominator distinctions. Never represent a synthetic result as a clinical
  conclusion or CMS rating.
- Publish instructions/definitions only. Exclude patient/business rows, notebook
  execution outputs, secrets, connection strings, Athena files, and licensed vocabulary
  exports. Even an instructional code fence must be reviewed before sharing.
- Learners build their own lakehouse, notebook, summaries/charts, and Data Agent. They are **not**
  automatically present because local course pages or engineering items exist.
  Existing baseline models/ontology are context, not deployed OMOP-course deliverables.
- Review every `manifest.json` reference. This build reads only the twelve explicit
  Markdown files—not the data library, workspace definitions, organizer secrets, or
  notebook outputs. That scope is not a content-classification engine.

## Manual publication runbook — do not execute before approval

### Gate A — approve the content and target

1. Finish all course edits, run the three local commands above, and retain the reviewed
   manifest/hash with the release record. Confirm no stale-source or strict-link failures.
2. Review desktop/mobile layout, keyboard focus/skip/navigation, code escaping, tables,
   admonitions, lesson order, and facilitator checkpoints in both themes. Unit tests
   are not a substitute for a human accessibility/content review.
3. Record the intended workspace's **name, ID, description, owner, capacity assignment,
   region, and license mode** from approved metadata during the later authorized review.
   No workspace discovery was performed for this package, and no physical IDs are guessed.
4. Record the release approver, intended groups, included items/dependencies, authoring
   workspaces, license/AI readiness, and data/security review outcome.

### Gate B — review and pilot the native Rayfin application

1. Use the existing `learning_hub` project and its pinned SDK/CLI.
   Do not rerun an initializer with overwrite there or in the shared
   `fabric_workspace` directory. Review its README and local test commands.
2. Review generated `rayfin/rayfin.yml`, frontend/build files, data models,
   Functions, dependency manifests, and ignore rules before running commands.
   Keep tokens, local credential/deployment files, and physical tenant bindings
   out of tracked source. Do not blindly commit CLI-generated environment files.
3. Configure native Fabric SSO, protected static asset access, and required child
   services using the installed CLI's actual schema. Deployed apps support
   Fabric-brokered Entra SSO; local email/password examples are not a production
   authentication alternative [1, 4].
4. Validate the implemented role/release contract with native server-side policies,
   persistent state, and owner-provisioned roles. Store only guidance/control/audit
   records in the app backend, not patient rows or Athena vocabulary exports.
   No live OMOP connector is necessary merely to teach the lessons.
5. Connect independent frontend routes to authorized content retrieval. Preserve
   the menu, inline diagrams, theme, and learning contracts. Do not bundle the
   unrestricted review pages or source text into publicly retrievable assets.
6. Pass isolated model/policy/frontend tests and the acceptance matrix. Test
   deployed Fabric SSO and item permissions in the restricted pilot as well.

**Cloud-side-effect warning:** the current CLI walkthrough says `rayfin dev`
starts the local frontend **and deploys a backend to Fabric** [3]. It is not an
offline-only test command. Obtain deployment approval before running it or
`rayfin up`, `up db apply`, or targeted deploy subcommands. The overview's general
local-development description is not a guarantee of no cloud side effects.

### Gate C — preflight, then explicitly approve deployment

1. Verify the target workspace, supported region, active capacity, enabled Fabric
   Apps workload, app owner, initial readers, and writer/reshare permissions.
   These conditions have not been checked live by this guide.
2. From `learning_hub`, inspect the installed help and run the
   documented dry-run against the **explicit approved target**, never an implicit
   My Workspace default [2, 4]:

   ```powershell
   npx rayfin up --workspace "AMC-HDAA-DE" --dry-run --verbose
   ```

3. Review the resolved workspace and all planned app/SQL/auth/static/Functions
   changes, resource/capacity impact, and generated environment/config changes.
   Do not use destructive `--force` or plaintext credential fallback.
4. **Stop for explicit live deployment and sharing approval.** The product
   selection and preparation work do not authorize tenant/IAM/network changes,
   resource creation, schema changes, deployment, or participant sharing.
5. After approval, use the verified CLI to deploy the same reviewed project and
   explicit target. The CLI creates/updates the native Fabric App and enabled
   child services, builds the frontend, and applies its model schema [4].
   Do not substitute Org app portal steps or fabricate REST/Git payloads.
6. Check `npx rayfin up status --json` and retain only approved technical metadata.
   Verify the actual app URL, backend availability, SSO, protected assets, initial
   release state, and role assignment bootstrap. Do not infer success from a URL alone.
7. Share with the approved restricted pilot using Fabric App item permissions.
   Verify linked notebook/report/agent/source permissions separately.

### Gate D — accept the release and preserve rollback

- Test a reader with no workspace-author rights and a participant in the assigned
  team workspace. Verify app viewing does not grant authoring; verify the participant
  can perform only the approved lab work.
- Test unauthorized users, hidden content with direct links, host authorization,
  notebook execution restrictions, agent/source access, and report/model dependencies.
- Pass the Entra role/release acceptance matrix above. Until a protected runtime
  exists and passes, this package is local review only, not a released participant app.
- Confirm actual app navigation matches all twelve lessons, no link resolves to a
  placeholder, and baseline models are not mislabeled as course artifacts.
- Record the hosted artifact hash, actual URLs, approver, role/release settings, item/model
  permission review, pilot results, and date in the approved release record.
- Keep the prior reviewed project/content revision, native schema compatibility
  record, and release-state backup. Review redeployment/rollback with the app owner;
  do not assume reverting frontend assets reverses SQL schema/data changes.
  Removing an app share does not revoke independent item/source shares. Do not
  delete the workspace, app, its SQL child service, or capacity as a rollback shortcut.

## Sources verified 26 October 2026

Primary Microsoft Learn pages were read for this guide; recheck them at the live release
because product behavior, preview availability, UI wording, and licensing can change.

1. **What is Fabric Apps (Preview)?** — Rayfin runtime, SSO, static hosting,
   child services, tenant/region/capacity prerequisites, and app item permissions.  
   https://learn.microsoft.com/en-us/fabric/apps/overview
2. **Rayfin CLI reference** — initialization, deployment commands, explicit
   workspace selection, dry-run, and cloud-affecting subcommands.  
   https://learn.microsoft.com/en-us/fabric/apps/cli-reference
3. **Create and deploy your first Fabric app with the Rayfin CLI** — official
   scaffolding workflow and the backend deployment performed by `rayfin dev`.  
   https://learn.microsoft.com/en-us/fabric/apps/create-app-with-cli
4. **Deploy a Fabric App to Fabric** — native SSO, schema/static deployment,
   status, generated bindings, item Edit permission, and rollback cautions.  
   https://learn.microsoft.com/en-us/fabric/apps/deploy-app
5. **Rayfin SDK overview** — TypeScript entities, GraphQL, type-safe clients,
   and model-level role/policy authorization.  
   https://learn.microsoft.com/en-us/javascript/api/fabric-apps-sdk-javascript/rayfin-overview
6. **Roles in workspaces in Microsoft Fabric** — independent lab authoring
   and source permissions; separate from workshop application roles.  
   https://learn.microsoft.com/en-us/fabric/fundamentals/roles-workspaces
7. **Understand Microsoft Fabric licenses and capacity** — separate workload,
   Power BI author/consumer, and capacity requirements.  
   https://learn.microsoft.com/en-us/fabric/enterprise/licenses
8. **Enable and configure Copilot in Microsoft Fabric** — independent lab AI,
   region, tenant, group, and capacity requirements.  
   https://learn.microsoft.com/en-us/fabric/fundamentals/copilot-enable-fabric
9. **Fabric data agent creation** — independent source access, AI prerequisites,
   and semantic model Read versus authoring/Build.  
   https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent
