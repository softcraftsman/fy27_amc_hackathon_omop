# Style and Content Guide for Hackathon Guidance

Use this guide when writing or revising the participant learning hub pages.
Keep workshop-specific choices here so they can be reviewed and changed before
the lessons are revised. Coach instructions belong in separate organizer material.

## Style
- Use blue to highlight copilot commands
- Use green to highlight code within the instructions.
- Use yellow for informational areas
- Use red for caution
- Put a link at the top to the learning material at the end 
#so people can easily find help
- Put a divider between steps to make it easy to find the next section
- Each Lab should have a section at the begging that describes why this is important to a participant.  Why will they need this skill?





Teach participants how to use Microsoft Fabric while learning about the sample
dataset. The goal is understanding the technology through a small working
solution, not implementing a complete healthcare platform.

- Keep it simple. Include only what learners need for the current task.
- Use in-product Fabric Copilot as the primary learning tool.
- Use Fabric's browser tools throughout; do not introduce separate coding
  environments or assistant subscriptions.
- Provide copy/paste code or explicit manual steps when Copilot is unavailable.
- In the guided labs, connect four skills: **notebook exploration, reusable
  analytical tables, notebook visualization, and a lakehouse-backed Data Agent**.
  Reuse one notebook across Labs 1-3 to connect analysis, visual evidence, and
  checked answers for the Data Agent.
- Explain what each piece does, why it is useful, and how it relates to the others.
- Reuse one understandable question across the four labs so each lab builds
  on the previous work.
- Prepare learners to explore the broader datasets during the Open Hack,
  rather than limiting their understanding to a small isolated fixture.
- Make the Open Hack open-ended. Do not prescribe a topic, disease track,
  formula, technology, or number of artifacts. Offer optional ideas based on
  the available data and tools supported by the workshop account and capacity.

## Communication

Write directly to participants using "you" and action-oriented instructions.
Assume they are learning Fabric; do not assume familiarity with its item types,
data schemas, terminology, or navigation.

- Use plain language, short paragraphs, and short numbered procedures.
- Explain a new term when it first becomes necessary.
- Introduce the task and its purpose before the technical details.
- Give exact item, schema, table, and field names when a step needs them.
- Distinguish what participants must do from what they may explore optionally.
- Encourage notebook analysis, Data Agents, and other supported Fabric solutions
  by explaining what participants can accomplish. Keep licensing prerequisites
  in Setup rather than repeating which products are not required.
- Keep detailed schemas, implementation internals, and extended explanations
  in linked reference pages rather than the required lab path.
- Avoid repeated cautions, administrative caveats, and lengthy prerequisites
  that obscure the next action. Put essential safety guidance beside the
  relevant action and link to shared guidance for detail.
- Do not include process commentary about how the content was generated,
  revised, tested, or deployed.

## Audience boundaries

Participant pages must focus entirely on what participants need to understand
and do.

**Include:** the assigned sign-in/workspace pattern, where to find instructions
and shared sources, learner actions, completion checks, safe working boundaries,
and how to ask a coach for help.

**Keep separate in coach/organizer material:**

- Instructor testing, rehearsal-seat ranges, provisioning updates, and pending seats.
- Instructor identities, elevated roles, and demo-workspace administration.
- Capacity sizing/scale-up plans, licensing propagation, and tenant configuration.
- Deployment scripts, publication acceptance checks, release administration,
  evaluation failures, and internal validation status.
- Instructions to instructors about rehearsing or delivering a demonstration.

Do not turn participant lessons into an infrastructure-status report.
Use the participant's assigned seat number, not a rehearsal-only account range.
If a prerequisite fails, tell the learner what to check and when to ask for help;
do not ask them to repair the shared platform.

## Lesson structure and pacing

Use this simple structure for guided labs:

1. **Goal:** one sentence describing the skill and result.
2. **Time:** a short planning estimate.
3. **You build / You need:** the named output and immediate dependencies.
4. **Guided steps:** small tasks, with Copilot prompts and usable fallbacks.
5. **Check:** a visible result and how to verify it.
6. **If you get stuck:** a few common symptoms and safe recovery actions.
7. **Next:** a link to the next lesson; references only where useful.

The current target is **30-40 minutes per lab**, with setup separate.
Keep optional work outside the core timebox. Do not promise that a timing
estimate or a feature's availability has been validated for every participant.

## Copilot-first teaching

For each substantial task:

1. Explain the desired result in plain language.
2. Provide a short, copyable prompt naming the relevant tables or model items.
3. Tell the learner how to review, insert/apply, and run the suggestion.
4. Provide a copy/paste or manual fallback that reaches the same result.
5. Check the result against evidence from the notebook or earlier lab.

Do not assume Copilot automatically creates every artifact or exposes the same
commands in every Fabric experience. Identify the surface being used:
notebook Copilot or another explicitly available feature.
When the interface requires manual creation, state that action directly.
Participants should inspect generated code, queries, joins, and explanations,
not treat fluent output as proof.

