// Visual successor to build_workshop_day_deck.js; preserves the existing decks.
const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");

const OPEN_HACK_ONLY = process.argv.includes("--open-hack");
const OUT = path.resolve(__dirname, "..", OPEN_HACK_ONLY
  ? "HDAA26_Open_Hack.pptx" : "HDAA26_Fabric_Workshop.pptx");
const ASSETS = path.join(__dirname, "assets");
const HUB = "https://early-dune-a910f3684d-eastus2.webapp.fabricapps.net";
const F = { head: "Segoe UI Semibold", body: "Segoe UI", code: "Consolas" };
const C = {
  ink: "201F1E", gray: "605E5C", line: "D7DFE6", bg: "F5F7FA",
  white: "FFFFFF", navy: "0B2A4A", blue: "0F6CBD", blueLt: "DCEBF7",
  teal: "0E7C86", tealLt: "D7EFF1", green: "107C41", greenLt: "DFF3E7",
  orange: "A74109", orangeLt: "FBE5D8", purple: "5C2E91",
  purpleLt: "E9E0F4", gold: "876500", goldLt: "FFF4CE", red: "A4262C",
};
const icons = {
  fabric: "fabric_48_color.svg", copilot: "copilot_48_color.svg",
  lakehouse: "lakehouse_64_item.svg", notebook: "notebook_64_item.svg",
  model: "semantic_model_64_item.svg", report: "report_64_item.svg",
  agent: "data_agent_64_item.svg", pipeline: "pipeline_64_item.svg",
  variables: "variable_library_64_item.svg", graph: "graph_model_instance_64_item.svg",
  app: "apps_64_item.svg",
};
const pptx = new PptxGenJS();
pptx.defineLayout({ name: "HDAA_WIDE", width: 13.333333, height: 7.5 });
pptx.layout = "HDAA_WIDE";
pptx.title = OPEN_HACK_ONLY ? "HDAA26 | Build useful AI with evidence" : "HDAA26 | From data to trustworthy AI";
pptx.subject = "AI-supported analysis with Fabric notebooks, lakehouse evidence, and Data Agents";
pptx.author = "Workshop organizers";
pptx.company = "HDAA26";
pptx.lang = "en-US";
pptx.theme = { headFontFace: F.head, bodyFontFace: F.body, lang: "en-US" };
let count = 0;
let section = "";
const titles = [];

function text(s, value, x, y, w, h, size = 18, color = C.ink, extra = {}) {
  s.addText(value, {
    x, y, w, h, fontFace: F.body, fontSize: size, color, margin: 0,
    valign: "mid", breakLine: false, ...extra,
  });
}
function rect(s, x, y, w, h, fill = C.white, line = fill, extra = {}) {
  s.addShape(pptx.ShapeType.rect, {
    x, y, w, h, fill: { color: fill }, line: { color: line, width: 1 }, ...extra,
  });
}
function image(s, key, x, y, d = 0.6) {
  const file = path.join(ASSETS, "fabric", icons[key]);
  if (!fs.existsSync(file)) throw new Error(`Missing official icon: ${file}`);
  s.addImage({ path: file, x, y, w: d, h: d, altText: `Microsoft Fabric ${key} icon` });
}
function arrow(s, x1, y1, x2, y2, label = "", color = C.gray, dashed = false, head = true) {
  if (x1 !== x2 && y1 !== y2) throw new Error("Use orthogonal diagram connectors");
  s.addShape(pptx.ShapeType.line, {
    x: Math.min(x1, x2), y: Math.min(y1, y2),
    w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color, width: 1.8, endArrowType: head ? "triangle" : "none", dashType: dashed ? "dash" : "solid" },
  });
  if (label) text(s, label, (x1 + x2) / 2 - 0.85, Math.min(y1, y2) - 0.34, 1.7, 0.28, 12, color, { align: "center" });
}
function node(s, x, y, w, h, title, body, key, color = C.blue, fill = C.white) {
  rect(s, x, y, w, h, fill, C.line);
  image(s, key, x + 0.2, y + 0.2, 0.52);
  text(s, title, x + 0.87, y + 0.13, w - 1.05, 0.65, 18, color, { bold: true });
  if (body) text(s, body, x + 0.22, y + 0.87, w - 0.44, h - 0.98, h <= 1.6 ? 14 : 16, C.gray, { valign: "top" });
}
function pill(s, label, x, y, w, fill = C.blueLt, color = C.navy) {
  rect(s, x, y, w, 0.4, fill);
  text(s, label, x + 0.1, y + 0.03, w - 0.2, 0.32, 13, color, { bold: true, align: "center" });
}
function statement(s, message, y = 6.12, fill = C.blueLt, color = C.navy) {
  rect(s, 0.6, y, 12.13, 0.64, fill);
  text(s, message, 0.83, y + 0.08, 11.67, 0.48, 17, color, { bold: true });
}
function note(s, body, takeaways, lesson, sources = []) {
  const refs = ["organizer/coach-participant-day-briefing.md"];
  const source = {
    "04_lab2_omop_semantic_model": "04_lab2_omop_analytical_tables",
    "05_lab3_omop_report": "05_lab3_omop_notebook_charts",
  }[lesson] || lesson;
  if (lesson) refs.push(`hackathon_guidance/${source}.md`, `${HUB}/?lesson=${lesson}`);
  refs.push(...sources);
  s.addNotes([
    body, "", "AUDIENCE TAKEAWAYS:",
    ...takeaways.map((v) => `- ${v}`), "", "REFERENCES:", ...refs,
  ].join("\n"));
}
function start(name) {
  section = name;
  pptx.addSection({ title: name });
}
function slide(title, kicker, lesson = "", dark = false, customTitle = false) {
  count++;
  titles.push(title);
  const s = pptx.addSlide({ sectionTitle: section });
  s.background = { color: dark ? C.navy : C.white };
  text(s, kicker.toUpperCase(), 0.6, 0.32, 11.8, 0.28, 12, dark ? "B8DFEE" : C.blue, { bold: true, charSpacing: 2 });
  if (!customTitle) text(s, title, 0.6, 0.8, 12.13, 0.8, 34, dark ? C.white : C.ink, { fontFace: F.head, valign: "top" });
  const link = lesson ? `${HUB}/?lesson=${lesson}` : HUB;
  text(s, lesson ? `Learning hub  /  ${kicker}` : "HDAA26  /  Microsoft Fabric workshop", 0.6, 7.02, 10.9, 0.22, 10,
    dark ? "B8DFEE" : C.gray, { hyperlink: { url: link, tooltip: "Open the protected learning hub" } });
  text(s, String(count).padStart(2, "0"), 12.15, 7.02, 0.58, 0.22, 10, dark ? "B8DFEE" : C.gray, { align: "right" });
  return s;
}
function steps(s, items, x, y, w, gap = 0.92, color = C.blue) {
  items.forEach((v, i) => {
    s.addShape(pptx.ShapeType.ellipse, { x, y: y + i * gap, w: 0.44, h: 0.44, fill: { color }, line: { color } });
    text(s, String(i + 1), x, y + i * gap, 0.44, 0.44, 16, C.white, { align: "center", bold: true });
    text(s, v, x + 0.65, y - 0.02 + i * gap, w - 0.65, 0.73, 18, C.ink, { valign: "top" });
  });
}
function browser(s, x, y, w, h, title) {
  rect(s, x, y, w, h, C.bg, C.line);
  rect(s, x, y, w, 0.42, C.blueLt);
  [0, 1, 2].forEach((i) => s.addShape(pptx.ShapeType.ellipse, {
    x: x + 0.18 + i * 0.17, y: y + 0.16, w: 0.07, h: 0.07,
    fill: { color: C.blue }, line: { color: C.blue },
  }));
  text(s, title, x + 0.85, y + 0.06, w - 1, 0.3, 12, C.navy);
}
function measure(s, label, definition, x, y, w = 5.85) {
  rect(s, x, y, w, 0.83, C.bg);
  text(s, label, x + 0.2, y + 0.08, w - 0.4, 0.3, 17, C.blue, { bold: true });
  text(s, definition, x + 0.2, y + 0.45, w - 0.4, 0.27, 14, C.gray);
}

function aiFoundation() {
  const s = slide("Useful AI starts with evidence you can check.", "Why this workshop focuses on AI", "01_intro");
  const stages = [
    ["notebook", "Understand", "Inspect grain and keys.\nReproduce the calculation.", C.blue, C.blueLt],
    ["lakehouse", "Prepare", "Save focused summaries.\nKeep definitions and run metadata.", C.teal, C.tealLt],
    ["agent", "Converse", "Ask everyday questions.\nCheck answers against evidence.", C.purple, C.purpleLt],
  ];
  stages.forEach(([key, title, body, color, fill], i) => {
    const x = 0.6 + i * 4.18;
    rect(s, x, 2.03, 3.77, 3.62, fill);
    image(s, key, x + 0.28, 2.3, 0.8);
    text(s, title, x + 0.28, 3.45, 3.2, 0.5, 26, color, { bold: true });
    text(s, body, x + 0.28, 4.25, 3.2, 1.05, 18, C.ink);
  });
  statement(s, "Our focus: make data understandable, reusable, and useful for checked AI-supported answers.");
  note(s, "Explain the rationale before the product details: a conversational answer is only useful if its sources, definitions and checks are clear. Notebooks provide inspectable exploration and calculations. Lakehouse summaries give a focused, reusable source. A Data Agent generates read-only queries and presents answers that the learner can compare with the notebook. This is analytical Q&A, not model training, autonomous source repair, or causal inference. Source selection and instructions are not security boundaries; actual user permissions still apply. In Open Hack, teams may build an analysis or quality tool without an agent when that best serves their idea.",
    ["AI needs useful evidence, not just a chat interface.", "The notebook check makes an answer testable."], "01_intro");
}

async function build() {
  if (!OPEN_HACK_ONLY) {
  start("Welcome and the Fabric landscape");
  {
    const s = slide("From data to\ntrustworthy AI", "HDAA26  |  Data + AI Workshop", "", true, true);
    text(s, "From data to\ntrustworthy AI", 0.6, 2.0, 7.3, 1.9, 48, C.white, { fontFace: F.head, valign: "top" });
    rect(s, 0.6, 0.82, 2.32, 0.62, C.white);
    s.addImage({ path: path.join(ASSETS, "ms.png"), x: 0.75, y: 0.93, w: 2.02, h: 0.43, altText: "Microsoft logo" });
    text(s, "Explore with Copilot. Build reusable evidence.\nTurn checked analysis into useful conversation.", 0.6, 4.38, 7.5, 1.05, 23, "DCEBF7", { valign: "top" });
    const visual = [["notebook", 8.6, 2.0], ["lakehouse", 11.0, 2.0], ["copilot", 8.6, 4.3], ["agent", 11.0, 4.3]];
    visual.forEach(([key, x, y]) => {
      rect(s, x - 0.15, y - 0.15, 1.75, 1.75, C.white);
      image(s, key, x + 0.1, y + 0.03, 1.25);
    });
    note(s, "Welcome participants and introduce the coaches and help channel verbally. Explain why we focus on AI support: make evidence inspectable, prepare reusable analytical results, and evaluate conversational answers against those results. The icons represent notebook, lakehouse, Copilot and Data Agent capabilities. No institution-specific logo was supplied; do not invent an event or customer logo.",
      ["Build useful analysis grounded in evidence.", "Learn how to check AI-supported answers."], "01_intro");
  }
  aiFoundation();
  {
    const s = slide("Four skills. One connected solution.", "What you will learn", "01_intro");
    const data = [
      ["notebook", "Explore", "Check the data\nbefore using it.", C.blue],
      ["lakehouse", "Prepare", "Save focused,\nchecked summaries.", C.teal],
      ["notebook", "Visualize", "Explain the result\nwith checked charts.", C.green],
      ["agent", "Ask", "Test answers in\nplain language.", C.purple],
    ];
    data.forEach(([key, title, body, color], i) => {
      const x = 0.6 + i * 3.13;
      rect(s, x, 2.05, 2.74, 3.5, C.bg);
      image(s, key, x + 0.82, 2.35, 1.05);
      text(s, title, x + 0.2, 3.67, 2.34, 0.5, 25, color, { bold: true, align: "center" });
      text(s, body, x + 0.22, 4.42, 2.3, 0.85, 18, C.gray, { align: "center" });
    });
    statement(s, "Success: the same question, the same definition, and evidence you can trace.");
    note(s, "Describe each learning skill before naming product details. Labs 1-3 reuse OMOP Learning Notebook attached to schema-enabled OMOP_Learning_Lakehouse in the assigned participant workspace. Lab 2 writes only lab.population_summary and lab.visits_by_type; Lab 3 charts those saved tables; Lab 4 selects them directly in a draft agent. Do not imply each stage creates a separate notebook or that every AI suggestion is correct.",
      ["One notebook connects exploration, summaries and charts.", "The agent's answers must agree with the checked evidence."], "01_intro");
  }
  {
    const s = slide("Learn together, then build freely.", "Your route through the day", "01_intro");
    const blocks = [
      ["Set up", "Account + workspace\nLakehouse shortcuts", C.blue],
      ["Build", "Four guided labs\nOne people/visits question", C.teal],
      ["Explore", "Ontology tour\nBroader evidence", C.purple],
      ["Create", "One team question\nA small working solution", C.green],
      ["Show", "Working artifacts\nOne check + one limitation", C.orange],
    ];
    blocks.forEach(([title, body, color], i) => {
      const x = 0.6 + i * 2.47;
      rect(s, x, 2.55, 2.22, 0.75, color);
      text(s, title, x + 0.1, 2.64, 2.02, 0.5, 23, C.white, { bold: true, align: "center" });
      text(s, body, x + 0.02, 3.7, 2.18, 1.3, 17, C.gray, { align: "center" });
      if (i < 4) arrow(s, x + 2.23, 2.92, x + 2.44, 2.92);
    });
    statement(s, "The learning hub holds the steps. Your coach sets the pace.");
    note(s, "Use the confirmed event agenda rather than quoting unconfirmed clock times. Labs target about 30-40 minutes each; adjust verbally for the event. Breaks and team demonstration duration are operational details, not fixed promises in this deck.",
      ["Start with the guided path.", "Use the Open Hack to apply and extend it."], "01_intro");
  }
  {
    const s = slide("Fabric is broader than today's labs.", "Product landscape", "09_architecture");
    const cells = [
      ["lakehouse", "Lakehouses + OneLake", "Store and access tables", true],
      ["notebook", "Notebooks", "Explore and transform", true],
      ["model", "Semantic models", "Measures + relationships", false],
      ["report", "Power BI reports", "Interactive visual analytics", false],
      ["agent", "Data Agents", "Ask questions over data", true],
      ["graph", "Ontology + graph", "Describe and explore links", true],
      ["pipeline", "Data integration", "Schedule and orchestrate", false],
      ["variables", "Also in Fabric", "Warehouse, real-time, ML", false],
    ];
    cells.forEach(([key, title, body, active], i) => {
      const x = 0.6 + (i % 4) * 3.13, y = 1.95 + Math.floor(i / 4) * 2.0;
      rect(s, x, y, 2.74, 1.72, active ? C.blueLt : C.bg);
      if (title !== "Also in Fabric") image(s, key, x + 0.18, y + 0.16, 0.5);
      text(s, title, x + 0.18, y + 0.73, 2.38, 0.6, 16, C.navy, { bold: true });
      text(s, body, x + 0.18, y + 1.34, 2.38, 0.29, 13, C.gray);
    });
    statement(s, "Blue: today's focus. Gray: broader capabilities to choose when they fit your solution.");
    note(s, "Separate product education from the solution architecture on the following slides. OneLake is the storage foundation; lakehouses are one way to organize and use its data. Fabric also includes warehouses, real-time intelligence, mirroring, machine learning and event-driven capabilities; this is a representative landscape, not an exhaustive catalog. Integration is prepared by organizers, not a required learner build.",
      ["Choose capabilities for the question.", "Today's core is a small part of Fabric."], "09_architecture");
  }
  {
    const s = slide("Each item has one clear job.", "The core building blocks", "09_architecture");
    node(s, 0.6, 2.25, 2.6, 3.2, "Lakehouse", "Tables and files\n\nWhere data is accessed.", "lakehouse", C.teal);
    const list = [
      ["notebook", "Notebook", "Code + checks", C.blue],
      ["lakehouse", "Summary tables", "Reusable analytical evidence", C.teal],
      ["notebook", "Notebook charts", "Visual explanation + checks", C.green],
      ["agent", "Data Agent", "Conversational questions", C.purple],
    ];
    list.forEach(([key, title, body, color], i) => {
      const y = 1.94 + i * 1.01;
      image(s, key, 4.0, y, 0.65);
      text(s, title, 4.95, y + 0.02, 3.2, 0.35, 22, color, { bold: true });
      text(s, body, 8.3, y + 0.05, 4.1, 0.4, 18, C.gray);
    });
    statement(s, "The notebook prepares and charts the summaries. The Data Agent queries their saved evidence.");
    note(s, "Distinguish responsibilities: the lakehouse organizes approved shortcuts and learner-owned Delta summaries; one notebook explores, prepares, checks and charts; the Data Agent queries the selected saved summaries through its lakehouse source. Summary definitions, grain and run metadata make the result reproducible. The agent does not inherit measures or relationships from an unrelated model.",
      ["Data, calculations, visual explanation and conversation have different jobs."], "09_architecture");
  }

  start("Data architecture and boundaries");
  {
    const s = slide("One preparation flow. Two teaching paths.", "Shared data architecture", "09_architecture");
    pill(s, "HDAA-DataEngineering  /  shared sources stay read-only", 0.6, 1.83, 12.13);
    node(s, 0.6, 2.63, 2.45, 1.45, "Bronze", "Raw source files", "lakehouse", C.orange);
    node(s, 3.63, 2.63, 2.7, 1.45, "Silver", "Typed; source-separated", "lakehouse", C.gray);
    node(s, 7.05, 2.63, 2.65, 1.45, "Gold", "Curated analytics", "lakehouse", C.gold);
    node(s, 7.05, 4.72, 2.65, 1.45, "OMOP", "Standardized clinical data", "lakehouse", C.teal);
    arrow(s, 3.06, 3.35, 3.6, 3.35);
    arrow(s, 6.34, 3.35, 7.02, 3.35);
    arrow(s, 4.98, 4.1, 4.98, 5.43, "", C.gray, false, false);
    arrow(s, 4.98, 5.43, 7.02, 5.43, "Synthea only", C.teal);
    text(s, "Synthea synthetic\nCMS public aggregates\nSeparate reference inputs", 0.6, 4.64, 3.5, 1.2, 18, C.gray);
    text(s, "Analytics examples,\nontology + graph", 10.05, 2.86, 2.65, 1.0, 18, C.gold);
    text(s, "Core lab shortcuts\nPeople + visits", 10.05, 4.98, 2.65, 1.0, 18, C.teal);
    arrow(s, 9.72, 3.35, 10.0, 3.35, "", C.gold);
    arrow(s, 9.72, 5.43, 10.0, 5.43, "", C.teal);
    text(s, "Athena vocabulary supports OMOP standardization; it is not a patient crosswalk.", 0.6, 6.45, 12.13, 0.35, 15, C.gray);
    note(s, "Trace BronzeLakehouse to SilverLakehouse, then distinguish GoldLakehouse from OMOPLakehouse. Gold is curated analytics; OMOP is a separate standardized clinical layer, not a fourth medallion stage. CMS facility data stays source-separated and is not an input to patient-level OMOP. The clinical OMOP branch uses Synthea from Silver and pinned Athena vocabulary in its own vocab schema. Preparation pipelines and notebooks are organizer-owned.",
      ["Gold and OMOP serve different purposes.", "CMS is not patient-level OMOP evidence."], "09_architecture");
  }
  {
    const s = slide("Trace the evidence from source to AI answer.", "Your solution architecture", "09_architecture");
    node(s, 0.6, 2.03, 3.3, 1.55, "Shared OMOP", "People + recorded visits", "lakehouse", C.teal);
    node(s, 4.95, 2.03, 3.3, 1.55, "Your lakehouse", "Approved read-only shortcuts", "lakehouse", C.teal);
    node(s, 9.3, 2.03, 3.43, 1.55, "One notebook", "Explore + prepare + check", "notebook", C.blue);
    node(s, 9.3, 4.63, 3.43, 1.55, "Saved summaries", "Local lab Delta tables", "lakehouse", C.teal);
    node(s, 4.95, 4.63, 3.3, 1.55, "Notebook charts", "Read + explain saved results", "notebook", C.green);
    node(s, 0.6, 4.63, 3.3, 1.55, "Data Agent", "Query selected summaries", "agent", C.purple);
    arrow(s, 3.93, 2.8, 4.92, 2.8, "shortcut");
    arrow(s, 8.28, 2.8, 9.27, 2.8, "read");
    arrow(s, 11.01, 3.61, 11.01, 4.6, "", C.blue);
    text(s, "write + verify", 9.42, 3.98, 1.5, 0.32, 12, C.blue);
    arrow(s, 9.27, 5.4, 8.28, 5.4, "read", C.green);
    arrow(s, 11.01, 6.21, 11.01, 6.55, "", C.purple, false, false);
    arrow(s, 11.01, 6.55, 2.25, 6.55, "", C.purple, false, false);
    arrow(s, 2.25, 6.55, 2.25, 6.21, "", C.purple);
    text(s, "Lakehouse SQL query path to the same saved evidence", 3.7, 6.67, 6.9, 0.26, 12, C.purple, { align: "center" });
    note(s, "Show this end-to-end architecture before any demos. Top row: shared OMOP supplies approved shortcuts in OMOP_Learning_Lakehouse; OMOP Learning Notebook reads them and validates keys and aggregates. Right downward arrow: the notebook writes and verifies exactly lab.population_summary and lab.visits_by_type in its own lakehouse. Bottom row: the same notebook reads saved summaries for charts. The purple routed path means the Data Agent queries the saved tables directly through the lakehouse SQL route; it does not read chart pixels or notebook memory. Both tables share run metadata but have independent grains and must not be joined. SQL synchronization and data permissions are separate from Spark success. The learning hub is an independent instruction app. Arrows depict logical data access, not credentials being passed between items.",
      ["Charts and conversation use the same saved evidence.", "The notebook gives you an independent answer check."], "09_architecture");
  }
  {
    const s = slide("A shortcut is access, not another data copy.", "Workspace boundaries", "02_environment_check");
    rect(s, 0.6, 1.95, 5.25, 3.6, C.bg, C.line);
    rect(s, 7.15, 1.95, 5.58, 3.6, C.tealLt);
    text(s, "SHARED WORKSPACE", 0.9, 2.18, 4.6, 0.3, 13, C.gray, { bold: true });
    text(s, "YOUR ASSIGNED WORKSPACE", 7.45, 2.18, 4.9, 0.3, 13, C.teal, { bold: true });
    image(s, "lakehouse", 1.02, 2.95, 0.85);
    text(s, "OMOPLakehouse", 2.15, 2.93, 3.2, 0.5, 23, C.ink, { bold: true });
    text(s, "Approved cdm + workshop tables\nRead shared evidence only", 0.9, 4.0, 4.6, 0.9, 19, C.gray);
    image(s, "lakehouse", 7.55, 2.95, 0.85);
    text(s, "OMOP_Learning_\nLakehouse", 8.7, 2.83, 3.6, 0.9, 23, C.teal, { bold: true });
    text(s, "Schema-enabled; shortcuts preserve schemas\nCreate your own items here", 7.45, 4.0, 4.9, 0.9, 18, C.gray);
    arrow(s, 5.88, 3.4, 7.12, 3.4, "read");
    statement(s, "Read approved shared evidence. Save your checked analytical outputs in your own lab schema.");
    note(s, "Demonstrate the approved source selection from HDAA-DataEngineering and the learner-owned schema-enabled OMOP_Learning_Lakehouse. Add cdm.person, cdm.visit_occurrence, cdm.condition_occurrence and workshop.candidate_readiness; keep source schemas. Shortcuts do not pin versions, grant access or inherently prevent writes. Verify participant Spark reads and SQL synchronization/access for the saved summaries. Permission repair belongs to the organizer, not the participant demo. For approved broad read access, review base Read, ReadAll and ReadData plus enabled OneLake security roles; source-workspace Viewer alone is insufficient for ReadAll. Never expose private vocabulary packages or grant Contributor on shared sources as a workaround. Lab 2 writes only the two named learner-owned lab tables.",
      ["Shared sources stay read-only.", "Own your artifacts, not copies of the shared platform."], "02_environment_check", [
        "https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-sharing",
      ]);
  }
  {
    const s = slide("What the prepared Fabric items are for.", "Built-item map", "09_architecture");
    const groups = [
      ["pipeline", "Prepare", "Variable Library + pipeline\nPreparation notebooks\nBronze / Silver / Gold / OMOP", C.blue, C.blueLt],
      ["model", "Examples", "Optional reference assets\nModels, reports, agents + FIT\nCompare definitions + answers", C.teal, C.tealLt],
      ["graph", "Explore", "Gold ontology + graph\nJourney / imaging example\nSeparate evidence paths", C.purple, C.purpleLt],
    ];
    groups.forEach(([key, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 2.03, 3.77, 3.62, fill);
      image(s, key, x + 0.28, 2.3, 0.7);
      text(s, title, x + 0.28, 3.26, 3.2, 0.5, 26, color, { bold: true });
      text(s, body, x + 0.28, 4.02, 3.2, 1.28, 17, C.ink);
    });
    statement(s, "Your notebook, saved summaries, charts and agent turn prepared sources into checked analysis.");
    note(s, "Name AMC-OMOP Variable Library and AMC - Run Data Steps as organizer configuration and orchestration. Three reference models and matching sample reports provide comparison; Shared and Lab reference agents have designated model scopes. AMC_OMOP_Lab_Reference is optional and frozen, not the core source. AMC_Imaging_Sample plus notebook 09 supports the instructor Patient Journey; demonstration linkage is not verified clinical linkage. The hub is a native Fabric App, not a Power BI report or Org app. See the architecture page's full inventory rather than listing every preparation notebook on screen.",
      ["Prepared items have different jobs.", "References are not replacements for learner work."], "09_architecture");
  }
  {
    const s = slide("Three evidence types. Keep their meaning separate.", "Know your dataset", "11_omop_data_reference");
    const data = [
      ["SYNTHETIC", "Synthea -> OMOP", "People, visits and recorded events.\nUseful for learning analytical workflows.", "notebook", C.blueLt, C.blue],
      ["PUBLIC AGGREGATES", "CMS facility data", "Published facility-level evidence.\nKeep its source and reporting period.", "lakehouse", C.tealLt, C.teal],
      ["FICTIONAL", "Optional FIT fixture", "A small known-answer example.\nNot observed screening history.", "lakehouse", C.goldLt, C.gold],
    ];
    data.forEach(([label, title, body, key, fill, color], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 2.0, 3.77, 3.82, fill);
      image(s, key, x + 0.25, 2.27, 0.65);
      text(s, label, x + 0.25, 3.17, 3.27, 0.28, 12, color, { bold: true });
      text(s, title, x + 0.25, 3.73, 3.27, 0.7, 23, color, { bold: true });
      text(s, body, x + 0.25, 4.46, 3.27, 1.13, 16, C.ink);
    });
    statement(s, "Source and grain determine what an AI-supported answer can establish.");
    note(s, "Explain evidence provenance as a practical interpretation skill. Synthea is synthetic, fictional FIT is deliberately controlled, and public CMS describes real facilities at aggregate grain. These are not interchangeable populations. Workshop scenario calculations are illustrative, not official CMS ratings or validated clinical measures. Unknown evidence remains unknown.",
      ["Source and grain determine what a result means.", "Separate populations are not a crosswalk."], "11_omop_data_reference");
  }

  start("Participant setup and tools");
  {
    const s = slide("Your seat connects your account and workspace.", "Participant setup", "02_environment_check");
    steps(s, ["Sign in with your assigned workshop account.", "Change the privately supplied initial password at first sign-in.", "Open the workspace matching your seat number."], 0.6, 1.97, 12.0, 1.35);
    rect(s, 1.25, 2.66, 11.47, 0.55, C.blueLt);
    text(s, "amc-fabric-lab-hdaa26-<seat>@establishedcorp.com", 1.48, 2.74, 11.0, 0.36, 20, C.navy, { fontFace: F.code });
    rect(s, 1.25, 5.25, 11.47, 0.55, C.tealLt);
    text(s, "fw-amc-fabric-lab-participant-<seat>", 1.48, 5.33, 11.0, 0.36, 20, C.teal, { fontFace: F.code });
    statement(s, "Your assigned workspace is where your analytical work comes together.");
    note(s, "Use a separate browser profile or private window if the wrong tenant or personal account appears. The latest seat allocation replaces the earlier rehearsal-only 91-100 description; use assigned seat numbers without restricting participants to rehearsal seats. Never display or put the initial credential in notes. Workspace access does not prove source-data, Power BI authoring, Copilot, or Foundry permissions. Ask coaches to resolve failures without changing shared security.",
      ["Account and workspace must match your seat.", "Credentials are distributed privately."], "02_environment_check");
  }
  {
    const s = slide("Keep the learning hub beside your workspace.", "Your instructions", "02_environment_check");
    browser(s, 0.6, 1.95, 7.3, 3.75, "Learning hub  /  schematic view");
    rect(s, 0.8, 2.57, 1.9, 2.82, C.white);
    ["Welcome", "Setup", "Four labs", "Open Hack", "Architecture"].forEach((v, i) =>
      text(s, v, 0.95, 2.76 + i * 0.47, 1.6, 0.34, 13, i === 1 ? C.blue : C.gray, { bold: i === 1 }));
    text(s, "Goal -> Steps -> Check", 3.02, 2.75, 4.4, 0.5, 23, C.navy, { bold: true });
    text(s, "Blue: Copilot prompts\nGreen: code\nYellow: information\nRed: caution", 3.02, 3.53, 4.1, 1.6, 20, C.gray);
    steps(s, ["Start with Environment Check.", "Open Learning resources for help.", "Select Refresh lessons when asked."], 8.5, 2.18, 4.2, 1.12);
    rect(s, 0.6, 6.12, 12.13, 0.64, C.blueLt);
    text(s, "Open the learning hub", 0.83, 6.2, 11.67, 0.48, 17, C.blue, { bold: true, hyperlink: { url: HUB } });
    note(s, "Open the protected learning hub using the hyperlink. Keep its browser tab beside the participant workspace. Lessons appear according to facilitator release settings; do not claim all are open. Refresh is manual, not automatic. The schematic is a teaching diagram rather than a screenshot of the current UI. Hub sign-in and item access do not grant permission to linked sources.",
      ["Use the hub as the single instruction source.", "Ask early and use the documented fallback."], "02_environment_check");
  }
  {
    const s = slide("Use the tools enabled for your seat.", "Participation and access", "02_environment_check");
    const groups = [
      ["Access", "Your Fabric account", "Use your workshop sign-in.\nOpen the learning hub.\nKeep credentials private.", C.blue, C.blueLt],
      ["Copilot", "In-product assistance", "Ask in the Fabric surface.\nInspect before applying.\nUse manual steps if needed.", C.teal, C.tealLt],
      ["Sources", "Read approved data", "Check source permissions.\nKeep shared tables read-only.\nAsk a coach if blocked.", C.purple, C.purpleLt],
    ];
    groups.forEach(([seats, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 1.97, 3.77, 3.85, fill);
      text(s, seats, x + 0.25, 2.21, 3.27, 0.78, 42, color, { bold: true });
      text(s, title, x + 0.25, 3.27, 3.27, 0.65, 22, color, { bold: true });
      text(s, body, x + 0.25, 4.2, 3.27, 1.3, 17, C.ink);
    });
    text(s, "* Requires Fabric access, active capacity and permissions. Ask your coach if blocked.", 0.6, 6.0, 12.13, 0.35, 15, C.gray);
    pill(s, "Account access, source permissions and Copilot availability are separate checks.", 0.6, 6.5, 12.13, C.blueLt, C.blue);
    note(s, "Before delivery, verify Fabric Free activation, assigned participant workspace capacity, learner authoring permissions, source reads and the notebook Copilot and Data Agent surfaces under the actual participant identity. Match account and workspace seat numbers. No trial, tenant change or shared permission repair is part of the learner path. The current Lab 4 intentionally queries the two lakehouse summary tables directly. Feature availability and source access are separate checks. Never share credentials or redirect participants to a personal workspace as a workaround.",
      ["Check identity, source access and feature availability separately.", "Use the Fabric browser tools available to you."], "02_environment_check", [
        "https://learn.microsoft.com/en-us/fabric/enterprise/licenses",
        "https://learn.microsoft.com/en-us/fabric/fundamentals/copilot-enable-fabric",
        "https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent",
      ]);
  }
  {
    const s = slide("Use Copilot to propose. Use evidence to decide.", "Working with AI", "03_lab1_omop_notebook");
    image(s, "copilot", 0.65, 2.02, 0.95);
    const cycle = [["Ask", C.blue], ["Inspect", C.teal], ["Apply", C.green], ["Check", C.purple]];
    cycle.forEach(([v, color], i) => {
      const x = 2.0 + i * 2.64;
      rect(s, x, 2.12, 2.27, 0.85, color);
      text(s, v, x, 2.22, 2.27, 0.55, 24, C.white, { align: "center", bold: true });
      if (i < 3) arrow(s, x + 2.29, 2.54, x + 2.61, 2.54);
    });
    rect(s, 0.6, 3.65, 5.85, 1.9, C.blueLt);
    image(s, "fabric", 0.83, 3.9, 0.55);
    text(s, "Fabric Copilot", 1.65, 3.9, 4.4, 0.4, 23, C.blue, { bold: true });
    text(s, "Draft code in the notebook.\nExplain and refine your analysis.", 0.85, 4.63, 5.35, 0.65, 18, C.ink);
    rect(s, 6.85, 3.65, 5.88, 1.9, C.goldLt);
    text(s, "Your checks", 7.1, 3.9, 5.35, 0.4, 23, C.gold, { bold: true });
    text(s, "Inspect the source, calculation and filters.\nKeep unknowns and limitations visible.", 7.1, 4.63, 5.35, 0.65, 17, C.ink);
    statement(s, "Copilot helps you build the analysis. Your checks establish what the answer means.");
    note(s, "Name the Fabric Copilot surface before each prompt. Data-bearing exploration stays in approved Fabric surfaces. Repositories and external assistants receive only approved technical metadata, code, redacted aggregates or fabricated examples; aggregate does not automatically mean approved for external transfer. Never send credentials, row samples, detailed data errors, DICOM headers or pixels outside approved surfaces. Generated answers are proposals, not evidence.",
      ["Inspect generated work before applying it.", "A manual fallback reaches the same learning goal."], "03_lab1_omop_notebook");
  }

  start("The four connected labs");
  {
    const s = slide("One question carries through all four labs.", "Our analytical thread", "03_lab1_omop_notebook");
    text(s, "How many people and visits are recorded,\nand how are visits distributed by type?", 0.6, 1.97, 12.13, 1.25, 30, C.navy, { bold: true });
    node(s, 0.6, 3.65, 5.2, 1.9, "cdm.person", "One row per exported synthetic person", "lakehouse", C.teal);
    node(s, 7.5, 3.65, 5.23, 1.9, "cdm.visit_occurrence", "One row per recorded encounter", "lakehouse", C.blue);
    arrow(s, 5.83, 4.6, 7.47, 4.6, "person_id");
    text(s, "1", 6.0, 4.8, 0.4, 0.4, 19, C.teal, { align: "center", bold: true });
    text(s, "many", 6.58, 4.8, 0.7, 0.4, 19, C.blue, { align: "center", bold: true });
    statement(s, "One understandable question gives us a repeatable way to test each AI-supported experience.");
    note(s, "Introduce grain before calculations. person_id links one person to many visits. Lab 1 checks nonnull unique person and visit keys plus unmatched visit person IDs. The source population is measured during the lab; there are no fixed expected OMOP population counts. condition_occurrence and candidate_readiness are discovery shortcuts for later exploration. No clinical outcome or complete-history claim follows from these counts.",
      ["Know the grain before counting.", "Keep one understandable question across the labs."], "03_lab1_omop_notebook");
  }
  {
    const s = slide("Lab 1  /  Explore before you calculate.", "Notebook demonstration", "03_lab1_omop_notebook");
    browser(s, 0.6, 1.95, 6.1, 3.85, "OMOP Learning Notebook  /  workflow sketch");
    image(s, "notebook", 0.9, 2.6, 0.66);
    text(s, "Inspect schemas", 1.9, 2.64, 4.35, 0.45, 23, C.blue, { bold: true });
    text(s, "spark.table(\"cdm.person\").printSchema()\nspark.table(\"cdm.visit_occurrence\").printSchema()", 0.94, 3.45, 5.35, 0.85, 13, C.green, { fontFace: F.code });
    rect(s, 0.94, 4.68, 5.35, 0.64, C.greenLt);
    text(s, "Keys -> links -> aggregate counts", 1.1, 4.78, 5.03, 0.4, 17, C.green, { bold: true });
    steps(s, ["Explore people and visit schemas.", "Check keys and person-to-visit links.", "Record aggregate counts to reconcile."], 7.3, 2.17, 5.4, 1.1);
    statement(s, "You build: OMOP Learning Notebook. Check: explain the grain and reproduce the aggregates.");
    note(s, "DEMO PLAN (show the live notebook, not this schematic):\n1. Create OMOP Learning Notebook in the assigned participant workspace and attach schema-enabled OMOP_Learning_Lakehouse as default.\n2. Open Lab 1 and use notebook Copilot to generate schema, key and aggregate checks over cdm.person and cdm.visit_occurrence; no source-row display.\n3. Inspect the PySpark before inserting and running. Explain raw visit_source_value categories without inventing clinical labels.\n4. Check nulls, duplicate person_id and visit_occurrence_id, and orphan visit person IDs. If a check fails, ask a coach; do not repair shared sources.\n5. Record total people, recorded visits, distinct people with visits, visits / all people, and raw visit-type distribution including null and empty types.\n6. Retain Lab 1 Cell 1's check_sources function for Lab 2. Use the complete documented fallback if Copilot is unavailable. These checks are the independent evidence register for later charts and agent answers.",
      ["The notebook creates reproducible checks.", "Counts come from your source, not a slide."], "03_lab1_omop_notebook");
  }
  {
    const s = slide("Lab 2  /  Prepare evidence the agent can reuse.", "Analytical tables demonstration", "04_lab2_omop_semantic_model");
    node(s, 0.6, 1.95, 5.85, 2.3, "Population summary", "lab.population_summary\nOne row: people, visits, ratio and denominator", "lakehouse", C.teal, C.tealLt);
    node(s, 6.85, 1.95, 5.88, 2.3, "Visits by type", "lab.visits_by_type\nOne row per raw type, including unknowns", "lakehouse", C.blue, C.blueLt);
    const flow = [["Plan", C.blue], ["Prepare", C.teal], ["Write", C.green], ["Verify", C.purple]];
    flow.forEach(([label, color], i) => {
      const x = 0.6 + i * 3.13;
      rect(s, x, 4.8, 2.74, 0.75, color);
      text(s, label, x, 4.91, 2.74, 0.5, 22, C.white, { bold: true, align: "center" });
      if (i < 3) arrow(s, x + 2.77, 5.17, x + 3.09, 5.17);
    });
    statement(s, "Two independent grains. Shared run ID identifies the refresh. Saved counts reconcile.");
    note(s, "DEMO PLAN:\n1. Reopen the same notebook with OMOP_Learning_Lakehouse default; run Lab 1 Cell 1 to retain check_sources. Confirm account/workspace seat and local lab ownership.\n2. Use Part B's notebook Copilot prompt for a plan only. Explain why population and type summaries must not be joined.\n3. Use Part C's preparation-only prompt. Review exact column contracts, check_lab_target before reads, key/orphan checks, raw null/empty visit types, a null ratio for empty population, shared UUID/timestamp and materialized reconciliation before running.\n4. Use Part D's write-only prompt. Review check_lab_target first, both existing-target MANAGED/Delta checks before either write and only the two literal lab targets. Run once after ownership and preparation checks pass.\n5. Use Part E's readback-only prompt. Read storage, compare values and both-direction type rows with this refresh, verify matching run metadata and grouped visit counts, then unpersist caches.\n6. Save the aggregate register and source publication/version notes. Separate writes are not atomic: interrupted or mixed refresh means rerun preparation/write/readback as a complete new refresh. Use all three collapsed reference cells in order if taking the fallback; do not mix differently named Copilot variables. No source writes, trials or shared repairs.",
      ["Focused summaries make evidence reusable for AI.", "A write message is not proof: read back and reconcile."], "04_lab2_omop_semantic_model");
  }
  {
    const s = slide("Lab 3  /  Make the evidence understandable.", "Notebook charts demonstration", "05_lab3_omop_report");
    browser(s, 0.6, 1.95, 7.0, 3.95, "OMOP Learning Notebook  /  illustrative layout");
    [["Total People", 0.9], ["Recorded Visits", 3.1], ["Visits per Person", 5.3]].forEach(([v, x]) => {
      rect(s, x, 2.65, 1.98, 0.92, C.white, C.line);
      text(s, v, x + 0.1, 2.8, 1.78, 0.5, 15, C.blue, { bold: true, align: "center" });
    });
    text(s, "Visits by type / illustrative layout", 0.9, 3.85, 4.1, 0.35, 17, C.ink, { bold: true });
    [2.85, 1.85, 1.2].forEach((w, i) => {
      text(s, ["Type A", "Type B", "Unknown"][i], 0.93, 4.32 + i * 0.33, 1.1, 0.28, 11, C.gray);
      rect(s, 2.15, 4.38 + i * 0.33, w, 0.18, [C.blue, C.teal, C.purple][i]);
    });
    rect(s, 5.28, 3.98, 1.98, 1.43, C.blueLt);
    text(s, "Run ID\nDenominator\nLimitations", 5.45, 4.18, 1.64, 1.0, 15, C.navy, { align: "center" });
    steps(s, ["Read and verify saved summaries.", "Chart counts and raw visit types.", "Explain the denominator and unknowns."], 8.2, 2.22, 4.5, 1.12, C.green);
    statement(s, "Your notebook combines reproducible calculations, charts, and the explanation an AI answer needs.");
    note(s, "DEMO PLAN:\n1. Reuse OMOP Learning Notebook. Read the saved lab summaries in Lab 3 Part A; do not depend on hidden prior DataFrames. Check one population row, valid counts, run metadata, denominator and type reconciliation.\n2. Use the documented notebook Copilot prompts and inspect generated chart code. Fall back to the supplied Matplotlib cells when needed.\n3. Chart the saved counts and raw visit types. Null and empty strings remain distinct in the data; give both clear display labels. The slide's schematic bars have no numeric values and are not workshop findings.\n4. Explain empty results and a null ratio for empty population. Recorded visits / all people is not the percentage of people with visits or a clinical outcome.\n5. Record source publication/version, analysis run ID, denominator and limitations beside the charts. These are human-inspectable evidence for Lab 4, not inputs passed to the agent as chart images.",
      ["Visual explanation helps people challenge an AI answer.", "Charts reconcile to saved evidence, not memory."], "05_lab3_omop_report");
  }
  {
    const s = slide("Lab 4  /  Ask, verify, then improve.", "Data Agent demonstration", "06_lab4_omop_data_agent");
    browser(s, 0.6, 1.95, 7.0, 3.95, "OMOP Learning Agent  /  conversation sketch");
    image(s, "agent", 0.92, 2.65, 0.65);
    rect(s, 1.95, 2.61, 5.27, 0.86, C.blueLt);
    text(s, "How many visits are recorded?", 2.16, 2.77, 4.85, 0.5, 20, C.blue, { bold: true });
    rect(s, 0.94, 3.9, 6.28, 1.44, C.white, C.line);
    text(s, "Compare with the saved visit count.\nInspect the query and explanation.\nCheck scope, denominator and run ID.", 1.16, 4.12, 5.84, 0.98, 18, C.ink);
    steps(s, ["Select the two lakehouse summaries.", "Compare answers with notebook checks.", "Improve one instruction and recheck."], 8.2, 2.22, 4.5, 1.12, C.purple);
    statement(s, "Everyday questions become read-only queries over evidence you have already checked.");
    note(s, "DEMO PLAN:\n1. Confirm saved summaries pass Lab 3 Part A and the lakehouse SQL endpoint can query synchronized lab tables as the participant. Do not refresh during evaluation.\n2. Create draft OMOP Learning Agent in the assigned workspace. Add OMOP_Learning_Lakehouse as a Lakehouse source; select only lab.population_summary and lab.visits_by_type, deselecting cdm/workshop shortcuts.\n3. Use notebook Copilot to draft instructions when available, then manually review/apply them in the agent UI. Define independent grains, all-people denominator, units, unknowns and matching run metadata.\n4. Use Lab 4's expected/observed log to compare the checked questions with saved notebook values. Expand query steps where available. Test an unsupported date/facility/clinical question: these summaries lack those dimensions and outcomes.\n5. Revise one instruction and rerun the affected question plus the relevant earlier checks. Record observed behavior rather than assume prompt text guarantees accuracy or security.\n6. Keep the agent unpublished as a draft. The ontology tour is separate; it does not connect this agent to a graph. AI instructions do not fix incorrect saved evidence.",
      ["Conversational access is useful when the evidence is clear.", "Evaluate and improve the answer, not just the prompt."], "06_lab4_omop_data_agent");
  }
  {
    const s = slide("One definition must survive every AI answer.", "Reconciliation", "04_lab2_omop_semantic_model");
    measure(s, "Visits per Person", "Recorded Visits / Total People", 0.6, 2.03, 12.13);
    const cells = [
      ["notebook", "Calculate it", C.blue], ["lakehouse", "Save it", C.teal],
      ["notebook", "Visualize it", C.green], ["agent", "Explain it", C.purple],
    ];
    cells.forEach(([key, title, color], i) => {
      const x = 0.6 + i * 3.13;
      image(s, key, x + 0.8, 3.5, 1.0);
      text(s, title, x, 4.86, 2.74, 0.5, 22, color, { bold: true, align: "center" });
    });
    statement(s, "Same source, denominator, units and analysis run: a reproducible check for the conversation.");
    note(s, "Pause for a verbal check: Why does the denominator include people with no recorded visits? How is visits per person different from the fraction of people with visits? The ratio is not a percentage or readmission rate. Empty population gives null; a nonempty population with no visits gives a valid zero ratio. Raw null/empty visit types stay distinct. The two summaries have independent grains and cannot be joined to sum population totals. Matching run metadata guards against mixing refreshed tables; interrupted writes require a complete refresh. Source publication/version is separate notebook metadata.",
      ["A matching number with the wrong denominator is still wrong."], "04_lab2_omop_semantic_model");
  }

  }
  start("Open Hack and ontology");
  if (OPEN_HACK_ONLY) {
    const s = slide("Build useful AI\nwith evidence", "HDAA26  |  Open Hack", "07_open_hack_kickoff", true, true);
    rect(s, 0.6, 0.82, 2.32, 0.62, C.white);
    s.addImage({ path: path.join(ASSETS, "ms.png"), x: 0.75, y: 0.93, w: 2.02, h: 0.43, altText: "Microsoft logo" });
    text(s, "Build useful AI\nwith evidence", 0.6, 2.0, 7.3, 1.9, 48, C.white, { fontFace: F.head, valign: "top" });
    text(s, "Your question. The tools that serve it.\nChecked analysis and conversational insight.", 0.6, 4.38, 7.5, 1.05, 23, "DCEBF7", { valign: "top" });
    ["notebook", "lakehouse", "agent"].forEach((key, i) => {
      rect(s, 9.0, 1.8 + i * 1.62, 2.1, 1.4, C.white);
      image(s, key, 9.55, 1.98 + i * 1.62, 1.0);
    });
    note(s, "Introduce the Open Hack as a free-choice build, not a prescribed clinical challenge. Explain the AI-support focus: useful data, inspectable calculations and checked answers matter more than adding a chat interface. The icons represent optional tools; a notebook analysis, quality explainer, conversational helper or available automated workflow can each serve a team idea. Rehearse features and sources with the intended identity in its assigned workspace. Do not promise source/model access based on catalog visibility.",
      ["Choose your own question and tools.", "Support AI with evidence people can inspect."], "07_open_hack_kickoff");
    aiFoundation();
  }
  {
    const s = slide("Entities, relationships and analysis add context.", "Meet the ontology", "07_open_hack_kickoff");
    const groups = [
      [null, "Ontology", "What kinds of entities exist?\nHow are they related?", C.purple, C.purpleLt],
      ["graph", "Graph", "Which connections can I follow?\nWhat does a path mean?", C.teal, C.tealLt],
      ["notebook", "Analysis", "What can I calculate and check?\nWhat evidence is missing?", C.blue, C.blueLt],
    ];
    groups.forEach(([key, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 1.98, 3.77, 3.7, fill);
      if (key) {
        image(s, key, x + 0.28, 2.28, 0.8);
      } else {
        pill(s, "Person", x + 0.28, 2.48, 1.1, C.white, color);
        pill(s, "Event", x + 2.18, 2.48, 1.1, C.white, color);
        arrow(s, x + 1.42, 2.68, x + 2.12, 2.68, "", color);
      }
      text(s, title, x + 0.28, 3.5, 3.2, 0.6, 26, color, { bold: true });
      text(s, body, x + 0.28, 4.47, 3.2, 0.92, 18, C.ink);
    });
    statement(s, "Domain context helps shape a question. Source-backed analysis checks the answer.");
    note(s, "Use this bridge before the optional ontology tour. Ontology defines entities and relationships; a materialized graph supports traversal; notebook/SQL analysis checks an analytical answer using the backing data. The shared ontology binds directly to Gold and is not a complete OMOP map. This tour does not connect the Lab 4 lakehouse agent to a graph. Rehearse one actual relationship and use coach screen-sharing if participant graph access is unavailable. Ontology authoring is optional, not a fifth required lab.",
      ["Context gives relationships meaning.", "The backing data determines what an answer can claim."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Follow one relationship back to its source.", "Optional ontology example", "07_open_hack_kickoff");
    node(s, 0.6, 2.35, 4.5, 2.45, "Patient", "Gold: conformed.dim_patient\nSynthetic domain entity", "graph", C.purple, C.purpleLt);
    node(s, 8.23, 2.35, 4.5, 2.45, "ReadmissionEvent", "Gold: quality.fact_readmission\nIllustrative quality event", "graph", C.teal, C.tealLt);
    arrow(s, 5.13, 3.57, 8.2, 3.57, "", C.purple);
    text(s, "Patient experienced\nReadmission Event", 5.35, 2.48, 2.6, 0.9, 18, C.purple, { bold: true, align: "center" });
    text(s, "Illustrative synthetic Gold relationship. Backing tables explain what the connection means.", 0.6, 5.21, 12.13, 0.52, 17, C.gray);
    statement(s, "A relationship can inspire an AI-supported question. Its source makes the answer checkable.");
    note(s, "DEMO PLAN (5-10 minutes):\n1. Before the event, rehearse this generated relationship and confirm graph materialization under the intended participant identity. Definition deployment is not proof of traversable live data.\n2. Open AMC_Shared_Ontology in HDAA-DataEngineering. Inspect Patient properties and its Gold table binding.\n3. In graph exploration, follow the coach-verified Patient experienced Readmission Event relationship to ReadmissionEvent. Confirm the label and backing quality.fact_readmission table in the deployed artifact; if this path is unavailable, choose another verified path or screen-share.\n4. Ask what question this connection could help explore and which measure/table would establish an analytical answer.\n5. Keep everything read-only. Do not refresh the shared graph, change bindings or security, or claim the graph is a complete OMOP disease map. This event is illustrative synthetic Gold evidence, not a validated real-world readmission outcome.",
      ["Relationships have a source and a meaning.", "Graph traversal is not automatic clinical validation."], "07_open_hack_kickoff", ["organizer/tools/generate_shared_platform.py"]);
  }
  {
    const s = slide("Your idea can start anywhere in the data.", "Optional inspiration, not assignments", "08_open_hack_challenges");
    const tracks = [
      ["Recorded activity", "OMOP people, visits and dates", C.blue],
      ["Data quality + meaning", "Missing evidence, mappings and units", C.teal],
      ["Synthetic experience", "Gold survey and communication scores", C.purple],
      ["Synthetic access", "Gold appointment waits and no-show flags", C.blue],
      ["Public facility measures", "CMS results, periods and releases", C.teal],
      ["Conversational tools", "A lakehouse-backed Data Agent", C.purple],
    ];
    tracks.forEach(([title, body, color], i) => {
      const x = 0.6 + (i % 2) * 6.25, y = 1.95 + Math.floor(i / 2) * 1.27;
      rect(s, x, y, 5.88, 1.03, C.bg);
      image(s, i === 5 ? "agent" : "lakehouse", x + 0.16, y + 0.23, 0.48);
      text(s, title, x + 0.87, y + 0.1, 4.8, 0.39, 21, color, { bold: true });
      text(s, body, x + 0.87, y + 0.58, 4.8, 0.3, 15, C.gray);
    });
    statement(s, "Use an idea, combine ideas, or bring your own. No topic, formula or artifact count is assigned.", 6.08);
    note(s, "These ideas are grounded in source schemas, not promises of live access or findings. OMOP people/visit tables support recorded activity; workshop evidence and terminology tables support coverage and mapping exploration. Gold quality.fact_hcahps contains synthetic experience scores; quality.fact_access_effectiveness contains synthetic scheduling fields. Public CMS uses benchmark.fact_cms_measure_result and conformed.dim_cms_measure, with measure/unit/period/release context. Connect each idea to AI support: make evidence more understandable, prepare useful features or summaries, or test a conversational answer. Keep public, synthetic and fictional evidence separate. The 26 diagnosis-readiness pairs are an optional overlapping catalog. Ask coaches for unfamiliar source semantics or access.",
      ["Choose your own direction.", "Check available evidence before claiming a finding."], "08_open_hack_challenges");
  }
  {
    const s = slide("Start with a useful question, not a required formula.", "Shape your idea", "08_open_hack_challenges");
    rect(s, 0.6, 2.02, 5.35, 3.67, C.blueLt);
    text(s, "Your question", 0.88, 2.36, 4.79, 0.55, 29, C.blue, { bold: true });
    text(s, "Who would it help?\nWhat would be useful?\nWhat could you build first?", 0.88, 3.35, 4.79, 1.35, 23, C.navy);
    text(s, "Refine the idea as you learn.", 0.88, 4.99, 4.79, 0.4, 18, C.blue, { bold: true });
    text(s, "Possible prompts", 6.65, 2.02, 6.08, 0.32, 18, C.gray, { bold: true });
    const labels = ["Sources and tools that fit", "A source-backed check", "What remains unknown"];
    labels.forEach((v, i) => {
      rect(s, 6.65, 2.48 + i * 1.1, 6.08, 0.85, i % 2 ? C.tealLt : C.bg);
      text(s, v, 6.9, 2.63 + i * 1.1, 5.58, 0.55, 22, i % 2 ? C.teal : C.ink, { bold: true });
    });
    statement(s, "A chart, a notebook exploration or a conversational helper can be a complete result.");
    note(s, "Do not turn this into another prescribed analytics lab. There is no mandatory clinical question, calculation or denominator. If a team chooses a metric, ask them to define its grain, units, filters and any numerator/denominator. If the idea is a data explainer or quality tool, choose an appropriate source-backed test instead. Reusing the guided labs is optional, not an expectation that all four artifacts must appear.",
      ["The question determines the tools.", "A useful small result is enough."], "08_open_hack_challenges");
  }
  {
    const s = slide("Choose tools that make your evidence useful.", "A toolkit for AI-supported analysis", "08_open_hack_challenges");
    text(s, "Explore, prepare, visualize, ask, and verify with the capabilities that fit your idea.", 0.6, 1.64, 12.13, 0.27, 14, C.gray);
    const tools = [
      ["notebook", "Explore + visualize", "Notebook code and charts\nReproducible calculations\nClear explanations", C.blue, C.blueLt],
      ["lakehouse", "Organize + query", "Approved shortcuts\nYour own derived tables\nSQL aggregate checks", C.teal, C.tealLt],
      ["agent", "Ask + verify", "A lakehouse-backed agent\nSelected source tables\nChecked answers", C.purple, C.purpleLt],
    ];
    tools.forEach(([key, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 2.0, 3.77, 3.82, fill);
      image(s, key, x + 0.27, 2.3, 0.85);
      text(s, title, x + 0.27, 3.6, 3.23, 0.55, 24, color, { bold: true });
      text(s, body, x + 0.27, 4.48, 3.23, 1.02, 17, C.ink);
    });
    statement(s, "A notebook investigation, a conversational helper, or an automated analysis can be a useful solution.");
    note(s, "Recommend notebook charts, schema-enabled lakehouses, SQL checks and lakehouse-backed Data Agents based on the team question. An available Fabric pipeline can automate approved analytical steps; it is optional and must not reset shared sources. Verify assigned-workspace capacity, source access and authoring permissions before delivery. Copilot/Data Agents require supported paid capacity and AI settings; F2 is a feature minimum, not a concurrency recommendation. Keep model-backed agents an optional separately verified scenario: model-level Read is sufficient for Data Agent interactions, not Build, but Read does not waive capacity/licensing requirements. Do not promise Free access to models on a smaller F SKU or PPU workspace. Keep licensing and setup guidance in presenter notes rather than framing the participant solution around exclusions.",
      ["The question determines the toolset.", "Use AI where it helps people understand or use evidence."], "08_open_hack_challenges", [
        "https://learn.microsoft.com/en-us/fabric/enterprise/licenses",
        "https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent",
      ]);
  }
  {
    const s = slide("A Data Agent can use lakehouse tables directly.", "An optional conversational build", "08_open_hack_challenges");
    node(s, 0.6, 2.3, 3.4, 2.65, "Selected tables", "Approved lakehouse data\nKnown grain and fields", "lakehouse", C.teal, C.tealLt);
    node(s, 4.95, 2.3, 3.4, 2.65, "Data Agent", "Ask in plain language\nInspect the source query", "agent", C.purple, C.purpleLt);
    node(s, 9.3, 2.3, 3.43, 2.65, "Source check", "Reproduce an answer\nwith notebook or SQL", "notebook", C.blue, C.blueLt);
    arrow(s, 4.03, 3.62, 4.92, 3.62, "reads", C.teal);
    arrow(s, 8.38, 3.62, 9.27, 3.62, "verify", C.blue, true);
    text(s, "Try supported and unsupported questions. Explain the evidence boundary.", 0.6, 5.37, 12.13, 0.55, 21, C.navy, { bold: true });
    statement(s, "Useful conversation connects the question, a governed data source, and a reproducible check.");
    note(s, "Extend the Lab 4 pattern to an Open Hack question when a conversational interface is useful. A lakehouse source uses selected tables and generated SQL. Add only approved sources and necessary tables; explain grain, date filters, unknowns and evidence limits. Inspect generated queries and verify aggregate results through notebook or SQL. Model-backed agents are another source option only when model licensing/access is separately confirmed; do not imply this lakehouse route inherits DAX, relationships or Prep for AI. Rehearse the actual assigned workspace and keep the agent a draft. AI instructions are not access controls or a correction for invalid source data.",
      ["Choose the source type that fits the idea.", "An agent answer needs a source-backed check."], "08_open_hack_challenges");
  }
  {
    const s = slide("Build as a team without sharing credentials.", "Open Hack collaboration", "07_open_hack_kickoff");
    const roles = [
      ["notebook", "Explore + check", "Inspect source grain,\ncounts and unknowns.", C.blue],
      ["lakehouse", "Build + explain", "Organize your sources.\nMake the result useful.", C.teal],
      ["agent", "Question + test", "Challenge explanations;\ncheck their evidence.", C.purple],
    ];
    roles.forEach(([key, title, body, color], i) => {
      const x = 0.6 + i * 4.18;
      image(s, key, x + 1.25, 2.2, 1.12);
      text(s, title, x, 3.83, 3.77, 0.6, 25, color, { bold: true, align: "center" });
      text(s, body, x + 0.1, 4.74, 3.57, 0.95, 20, C.gray, { align: "center" });
    });
    statement(s, "Choose your roles. Keep your own sign-in. Compare and demonstrate results together.");
    note(s, "Roles are suggestions, not fixed team assignments. Work in the supplied assigned workspaces; do not promise teammates can open or edit another seat's items. Discuss, pair and use approved collaboration or screen-sharing while retaining individual sign-ins. Respect item/source permissions; no shared passwords or access changes as workarounds. A team can demonstrate one useful result with tools supported by its existing access. Everyone can help inspect, build and evaluate an AI-supported solution.",
      ["Everyone can help question, build and test.", "Use approved access, not shared accounts."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Demonstrate a small slice that you can defend.", "Your team demonstration", "07_open_hack_kickoff");
    browser(s, 0.6, 2.02, 7.2, 3.78, "Your chosen Fabric tool  /  illustration");
    text(s, "Your working result", 0.95, 3.1, 6.5, 0.7, 32, C.blue, { bold: true });
    text(s, "Use the tools that fit your idea.", 0.95, 4.26, 6.5, 0.8, 24, C.navy);
    const prompts = [
      ["Who does it help?", C.blue],
      ["How did you check it?", C.teal],
      ["What remains unknown?", C.purple],
    ];
    text(s, "Prompts for your story", 8.3, 2.02, 4.43, 0.45, 20, C.gray, { bold: true });
    prompts.forEach(([label, color], i) => {
      rect(s, 8.3, 2.88 + i * 1.02, 4.43, 0.75, C.bg);
      text(s, label, 8.5, 3.01 + i * 1.02, 4.03, 0.48, 21, color, { bold: true });
    });
    statement(s, "Show how your analysis supports a useful answer, decision, or next question.");
    note(s, "State the confirmed demonstration duration and criteria verbally; no duration or judging scheme is invented here. Ask teams to show their question or useful tool, source type, working result in whichever tools they chose, one reproducible check and a limitation. Do not require four artifacts, a clinical metric, a semantic model or a report. An AI failure and the correction can be a valuable demonstration. A prototype is not a production clinical application or evidence of improved outcomes. Keep source rows and detailed diagnostics in approved Fabric surfaces rather than export them for a presentation.",
      ["Show evidence, not only a polished screen.", "Be explicit about the boundary of the result."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Optional stretch: design an aggregate tool contract.", "Foundry exploration", "10_foundry_stretch");
    node(s, 0.6, 2.4, 3.1, 2.5, "Question", "A bounded analytical need", "agent", C.blue);
    node(s, 5.1, 2.4, 3.1, 2.5, "Tool contract", "Allowlisted request\nFabricated response", "notebook", C.teal);
    node(s, 9.6, 2.4, 3.13, 2.5, "Review", "Source, definition,\npermissions and limits", "notebook", C.purple);
    arrow(s, 3.73, 3.65, 5.07, 3.65, "design");
    arrow(s, 8.23, 3.65, 9.57, 3.65, "check");
    text(s, "A notebook Markdown contract is enough. Foundry project access is optional and separate.", 0.6, 5.41, 12.13, 0.5, 20, C.navy, { bold: true });
    statement(s, "An explicit tool contract makes the evidence, allowed requests, and answer boundaries clear.");
    note(s, "This is a proposed interface exercise, not a diagram of a deployed Foundry-to-Fabric connection. Complete the core solution first. The shared project is mfproj-amc-fabric-lab-use2 in East US 2; direct access is coach-approved and not implied by resource-group Reader. Use fabricated requests/responses only; a Markdown contract is a complete stretch result. Do not deploy a model, connect tools to Fabric, send source data or create new credentials. Any future integration requires a separate authorization, data-classification, service-coverage, residency, logging, egress and cost review. Global Standard does not imply East US 2-only processing.",
      ["Designing a safe interface is useful without deploying it.", "Optional access is not a core prerequisite."], "10_foundry_stretch");
  }
  {
    const s = slide("Useful AI. Evidence you can explain.", "Choose your next direction", "07_open_hack_kickoff", true);
    const tools = [["notebook", "Notebook"], ["lakehouse", "Lakehouse"], ["agent", "Data Agent"], ["graph", "Graph"]];
    tools.forEach(([key, label], i) => {
      const x = 0.9 + i * 3.14;
      rect(s, x, 2.3, 2.1, 1.65, C.white);
      image(s, key, x + 0.5, 2.6, 1.05);
      text(s, label, x, 4.06, 2.1, 0.35, 18, C.white, { align: "center" });
    });
    text(s, "Your question. Useful analysis.\nAn answer grounded in checked evidence.", 0.6, 4.55, 12.13, 1.18, 32, C.white, { fontFace: F.head, align: "center" });
    text(s, "From understanding data to supporting better questions", 0.9, 6.25, 11.5, 0.45, 20, "B8DFEE", { align: "center", hyperlink: { url: HUB } });
    note(s, "Close with the learning goal rather than a product pitch. Direct participants to the released Open Hack kickoff and idea/tool page. The icons represent optional capabilities, not a required artifact count. Remind them to ask coaches for approved access and keep shared sources unchanged. Do not promise operational deployment or clinical effectiveness from a workshop prototype.",
      ["A trustworthy small solution is a successful result.", "Choose your own next question and tools."], "07_open_hack_kickoff");
  }
  await pptx.writeFile({ fileName: OUT });
  console.log(`Created ${count} slides: ${OUT}`);
  titles.forEach((title, i) => console.log(`${String(i + 1).padStart(2, "0")} ${title.replace(/\n/g, " ")}`));
}
build().catch((error) => { console.error(error); process.exitCode = 1; });
