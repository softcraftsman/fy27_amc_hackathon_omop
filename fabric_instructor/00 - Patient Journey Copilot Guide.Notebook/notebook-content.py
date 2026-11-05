# Fabric notebook source

# METADATA ********************
# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   }
# META }

# MARKDOWN ********************
# # Patient journey and imaging: build with GitHub Copilot
#
# **Your question:** What recorded care can we show for one synthetic patient,
# and how can we access an associated teaching image?
#
# **Your deliverable:** One Fabric notebook with a short patient summary, a
# bounded clinical timeline, and one displayed DICOM frame. GitHub Copilot
# writes the code; you review, run, validate, and explain it.
#
# **Target:** Two hours of core work, leaving a third hour for troubleshooting
# and presenting. This is a target to rehearse, not a guaranteed completion time.
#
# This guide is instructions only. You do not need to start Spark or use
# **Run all** to read it. Open the notebook outline to navigate the sections.
# Copy one prompt at a time into GitHub Copilot in your repository/Codespace.
# This is GitHub Copilot, not the Copilot pane inside Fabric.
#
# | Stage | Target | Result |
# |---|---|---|
# | 1. Brief Copilot | 10 min | Agreed scope and safety boundaries |
# | 2. Connect and check | 20 min | Read-only access and verified schemas |
# | 3. Build the journey | 35 min | One patient, summary, timeline |
# | 4. Show one image | 25 min | One labeled teaching frame |
# | 5. Validate and explain | 30 min | Checks and a short demonstration |
#
# No report, semantic model, agent, ontology, new ingestion, or custom web
# application is required. Do not extend the scope until the core works.

# MARKDOWN ********************
# ## Before you begin
#
# You need an assigned Fabric workspace with active capacity, authoring rights
# there, and facilitator-granted read access to the shared OMOP and imaging
# sources, including OneLake files. A shortcut does not grant source permission.
# Use your GitHub account for Copilot and the workshop tenant identity for Fabric.
# Never paste credentials into chat.
#
# For this instructor rehearsal, the assigned workspace is
# **AMC-HDAA-Instructor** and its local artifact folder is **fabric_instructor**.
# Later participants substitute their own assigned workspace and folder.
# Treat this workspace as a participant workspace: no administrator shortcuts,
# source repair, access grants, or shared build/reset runs.
#
# The shared source workspace is **AMC-HDAA-DE**:
#
# | Lakehouse | Read-only inputs | Purpose |
# |---|---|---|
# | OMOPLakehouse | `ops.publication_state` | Require the latest publication to be COMPLETE |
# | OMOPLakehouse | `cdm.person`, `cdm.visit_occurrence`, `cdm.condition_occurrence`, `cdm.procedure_occurrence` | Recorded patient journey |
# | AMC_Imaging_Sample | `imaging.sync_state`, `imaging.linkage`, `imaging.study`, `imaging.series`, `imaging.instance` | Published teaching-image metadata |
# | AMC_Imaging_Sample | Original file referenced by `imaging.instance.object_uri` | Display one frame inside Fabric |
#
# These are source names, not permission guarantees. Verify schemas and access;
# do not assume columns or invent data when a source is unavailable.
# CMS and the fictional FIT fixture are deliberately outside this exercise.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong> Understand the storage and execution model:
# <a href="https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview">Lakehouse overview</a>,
# <a href="https://learn.microsoft.com/fabric/data-engineering/how-to-use-notebook">Fabric notebooks</a>,
# and <a href="https://learn.microsoft.com/fabric/onelake/onelake-shortcuts">OneLake shortcuts</a>.
# Direct cross-workspace reads are enough for this pilot; shortcuts are optional.
# </div>

# MARKDOWN ********************
# ## 1. Give Copilot the brief
#
# Paste this first. Keep its guardrails in force throughout the session.
#
# ```text
# Help me build a minimal Fabric patient-journey notebook using GitHub Copilot.
# Write code and notebook Markdown for me; do not make this a manual coding lab.
#
# My authoring workspace is AMC-HDAA-Instructor.
# My local artifact root is fabric_instructor.
# Create 01 - Patient Journey.Notebook in that folder, using Fabric native
# notebook-content.py and .platform files. Edit these files directly, without
# a notebook generator. Keep explanatory Markdown sections for the outline.
# Do not modify this prompt guide.
#
# Shared inputs are in AMC-HDAA-DE, in OMOPLakehouse and AMC_Imaging_Sample.
# Source access is read-only. Do not change fabric_workspace, shared items,
# permissions, source files/tables, notebook 09, or shared publication state.
# Do not regenerate data, download another sample, or create infrastructure
# in the source workspace. Do not create a report, model, agent, or app.
#
# Keep patient rows, identifiers, event dates, DICOM headers, image pixels,
# raw logs, credentials, and row-bearing notebook outputs out of GitHub
# Copilot context, terminal output, Git, screenshots, and chat attachments.
# Work from schemas, technical metadata, and redacted aggregate checks.
# Code may read and display data inside Fabric to authorized participants.
# Do not fetch a row-bearing notebook execution snapshot into Copilot.
# Keep local notebook sources output-free.
#
# First outline the smallest solution. Then implement one stage at a time:
# access checks, one patient journey, one image, and validation.
# Use normal participant permissions. Stop and report a missing prerequisite
# rather than using elevated privileges or inventing replacement data.
# ```
#
# **Why:** Copilot needs the task and boundaries together. Asking it to "explore
# everything" expands the work and can expose rows unnecessarily.

# MARKDOWN ********************
# ## 2. Ask Copilot to connect and check
#
# ```text
# Implement the configuration and access-check cells in 01 - Patient Journey.
# Keep workspace and lakehouse names in one readable configuration cell.
# Discover IDs by listing and exact-name filtering; reject missing/ambiguous
# matches. Never hardcode tenant IDs or print tokens.
#
# Prefer direct read-only cross-workspace Delta reads for this pilot; no
# shortcuts or data copies are required. If a default lakehouse is needed,
# use a schema-enabled one in MY assigned workspace, never a shared source.
# Obtain approval before creating any additional item.
#
# Inspect these schemas, without collecting or displaying patient rows:
# OMOPLakehouse: ops.publication_state; cdm.person; cdm.visit_occurrence;
# cdm.condition_occurrence; cdm.procedure_occurrence.
# AMC_Imaging_Sample: imaging.sync_state; imaging.linkage; imaging.study;
# imaging.series; imaging.instance.
# Use the existing mapping code/reference documentation only for technical
# contracts; inspect actual schemas before choosing columns.
#
# Require the latest OMOP publication to be COMPLETE; reject ambiguous latest
# state. Require one published imaging snapshot. Pin the source Delta versions
# used for this run, and filter ALL imaging tables to that snapshot_id.
# Keep the snapshot and technical paths in runtime memory, not row diagnostics.
# Resolve joins through existing person_id and visit_occurrence_id columns;
# do not match by names or dates.
#
# Check access to ONE published image URI without downloading it locally to
# the Codespace or displaying its headers. Source reads must work under my
# participant identity. Return only technical readiness status, schemas, and
# bounded aggregate validation counts to GitHub Copilot.
# ```
#
# Run the generated access cells **inside Fabric**. If using a connected tool
# to run them, allow only its row-safe check summary back into Copilot.
# If tools cannot safely separate outputs, run the cells in Fabric yourself.
# An access denial is a facilitator prerequisite issue, not permission to repair
# the shared environment.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/notebook-utilities">NotebookUtils</a>
# provides notebook file and runtime utilities.
# <a href="https://learn.microsoft.com/fabric/onelake/onelake-access-api">OneLake access APIs</a>
# explains storage access. Access must succeed with your own assigned identity.
# </div>

# MARKDOWN ********************
# ## 3. Ask Copilot to build one patient journey
#
# ```text
# Extend the same notebook with a single-patient journey.
# Choose deterministically from the CURRENT published imaging linkages whose
# person and visit resolve in the pinned OMOP tables. Verify that the linked
# visit belongs to that person. Keep selected identifiers in Fabric runtime
# variables; do not put their values in code, prompts, filenames, or logs.
# If no valid linkage exists, stop with an aggregate readiness message.
#
# Show a compact synthetic-patient summary inside Fabric. Do not show name,
# address, exact birth date, or source identifiers. Label the selection
# "Selected synthetic patient"; any age must have an explicit as-of date.
# An age calculation is optional, not needed to finish this exercise.
#
# Build one bounded timeline with visits, recorded conditions, and procedures.
# Use distinct domain event keys and a common event-type/date/visit shape.
# Do not multiply events by directly joining independent fact tables.
# Cap chart events at 100, sort deterministically, and clearly label truncation.
# Keep the full eligible counts separately so the displayed subset is honest.
# Use readable source labels where available; concept_id 0 means unknown.
# A mapped row is not necessarily a distinct original clinical event.
#
# Use a simple Matplotlib chart plus a small in-Fabric detail table, not a web
# application. Explain recorded evidence versus missing/unknown information.
# No diagnosis, causal inference, or complete-history claims.
# Keep code sections readable and explain why each join and bound is used.
# Show rows and dates only in Fabric, never in tool output sent to Copilot.
# ```
#
# **Why:** One selected case is enough to demonstrate the data relationships.
# Independent event tables have different grains; a unioned timeline avoids
# a conditions-times-procedures join explosion.
# If time is short, use visits and procedures only and label the reduced scope.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/notebook-visualization">Notebook visualization</a>
# covers presenting results inside Fabric. Keep patient-level displays there.
# </div>

# MARKDOWN ********************
# ## 4. Ask Copilot to show one teaching image
#
# The prepared package contains three DICOM files with 256 frames each.
# The initial sample modality is **OT (Other)**, not CT or MR. These are sample
# instances, not a promise of complete studies or clinically meaningful findings.
#
# ```text
# Add one DICOM display section to the same notebook.
# Follow the selected patient's published linkage to a study and choose one
# published imaging.instance deterministically, all in the same snapshot.
# Use its object_uri; never construct a path from patient names or source IDs.
# Verify the URI is under the configured shared imaging lakehouse package
# folder before reading. Never write back to the original.
#
# Use pydicom==3.0.1 and Matplotlib inside Fabric. Install dependencies before
# runtime selection variables are initialized in case installation restarts
# Python. Do not install a DICOM server or use Azure Health Data Services.
# Copy only the selected object into temporary driver-local storage if required
# by pydicom, check its published size and SHA-256, decode under a 256 MiB
# estimated pixel-memory bound, and clean up temporary files in finally.
# Default to the middle frame (number_of_frames // 2, or 0 for a single frame)
# with explicit bounds checking. Peripheral frames can be mostly background
# noise; choosing the middle is not clinical image-quality validation.
# Handle grayscale versus
# color correctly; unsupported formats must fail clearly, not fabricate pixels.
#
# Display only one frame. Do not print the DICOM dataset, headers, patient tags,
# full file URI, or save the image into Git/local development artifacts.
# Keep image output exclusively in Fabric.
# Above the image display this exact prominent notice:
# "Teaching image - demonstration association, not this patient's clinical image."
# Repeat that the image is from a different synthetic population, the link is
# nonclinical, and this is not a diagnostic viewer or an image interpretation.
# Do not claim that the image explains a condition in the timeline.
# No slider, segmentation, diagnosis, or image AI is required.
# ```
#
# **Why:** The storage/linkage pattern is the lesson. The images were associated
# for teaching; they were not matched to the generated OMOP patients clinically.
# A frame selector can wait until the core demonstration works.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/library-management">Library management</a>
# explains notebook dependencies. The display reads the existing OneLake file;
# it does not require another public download or imaging service.
# </div>

# MARKDOWN ********************
# ## 5. Ask Copilot to validate and prepare the demonstration
#
# ```text
# Add a compact validation section to the same notebook.
# Return PASS/FAIL and aggregate counts only, without selected keys or rows.
# Check that:
# - OMOP publication was COMPLETE and imaging had one published snapshot.
# - Every imaging row used belongs to that snapshot.
# - The selected person exists and the linked visit belongs to that person.
# - Selected linkage is demonstration_association with clinical_match false.
# - Timeline joins did not multiply domain event keys.
# - Plotted counts reconcile to the explicit cap and omitted-event count.
# - The chosen file passed size/checksum and bounded pixel decoding checks.
# - The displayed frame index is within the actual frame count.
# - Source Delta versions and the imaging pointer have not changed during
#   execution; stop and rerun consistently if they changed.
# - No code path writes to shared sources, changes permissions, or runs a
#   shared setup/build. Review the code for this; version checks alone cannot
#   prove that no writes occurred.
#
# Add Markdown for a three-minute presentation: the question, source/grain,
# recorded journey, image access, and evidence limitations.
# Do not generate findings until the notebook has run successfully in Fabric.
# Keep saved source notebooks free of row-bearing outputs and embedded pixels.
# Validate notebook structure and Python syntax before deploying.
# Deploy only to my assigned workspace after checking the exact target.
# Do not execute a second run while another run is active.
# ```
#
# Your demonstration is complete when you can show **one summary, one timeline,
# one frame, and passing checks**, and explain why the image is not clinical
# evidence for the selected patient. A missing source permission or unsupported
# decode is an explicit incomplete result, not a successful imaging demo.

# MARKDOWN ********************
# ## Troubleshooting with Copilot, without sharing rows
#
# ```text
# Help diagnose the failing stage using only exception class, sanitized code
# location, schemas, and aggregate check status. Do not retrieve raw logs,
# traceback messages containing values, notebook execution outputs, patient
# samples, DICOM tags, image pixels, or screenshots. Keep detailed diagnostics
# inside Fabric for authorized inspection.
# Make the smallest fix to my notebook only. If the problem is source access,
# missing publication, capacity, or missing inputs, stop and identify that
# prerequisite. Do not repair or rebuild AMC-HDAA-DE.
# ```
#
# At 90 minutes, prioritize the existing journey and one image; do not add more
# sources or presentation surfaces. Leave time to rerun checks and explain the
# limitations. Fabric startup and permissions can dominate the schedule.
#
# ## Maintaining these notebooks
#
# These are directly authored Fabric Git notebooks, not generator output.
# Edit Markdown/code cells in VS Code or Fabric. The `.platform` file preserves
# item identity; do not replace its logical ID during routine edits.
# No regeneration is needed. Deployment serializes the edited source; it does
# not recreate it from a template.
#
# Choose one editing location at a time. If you edit in Fabric, reconcile those
# changes into the repository before publishing local edits over them.
# Keep the instructor workspace's Git folder scoped to `/fabric_instructor`;
# do not change the shared workspace's `/fabric_workspace` connection.
# Sharing this guide later does not grant participants source access.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration">Fabric Git integration</a>
# describes workspace/source-control synchronization. A local file edit alone
# does not publish to Fabric; use the reviewed deployment or Git update flow.
# </div>
