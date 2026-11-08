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
  dataflow: "dataflow_gen2_64_item.svg",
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
    ["dataflow", "Prepare", "Power Query summaries.\nClear definitions.\nMatching refresh metadata.", C.teal, C.tealLt],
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
  note(s, "Explain the rationale before product details: a conversational answer needs clear sources, definitions and checks. Lab 1 uses Notebook Copilot and inspectable Spark SQL. Dataflow Gen2 prepares and refreshes the two local Power Query summaries; independent notebook SQL readback checks them. Lab 3 checks and charts saved tables and saves human-readable Checked findings. A Data Agent generates read-only source queries that learners compare against that unchanged answer key, not notebook memory. This is analytical Q&A, not model training, source repair or causal inference. Source selection/instructions are not security boundaries; user permissions still apply. Open Hack teams may choose an analysis or quality tool without an agent when that best serves their idea.",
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
      ["graph", "Graph sources", "A separate traversal path", false],
      ["dataflow", "Dataflow Gen2", "Prepare with Power Query", true],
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
    note(s, "Separate product education from the solution architecture on the following slides. OneLake is the storage foundation; lakehouses organize data. Learners create Dataflow Gen2 in Lab 2; organizers own shared preparation pipelines. Fabric also includes warehouses, real-time intelligence, mirroring, machine learning and event-driven capabilities; this is a representative landscape, not an exhaustive catalog. Ontology context is introduced separately at kickoff. A Graph/GQL source is a separate traversal capability, not the execution path of ontology context.",
      ["Choose capabilities for the question.", "Today's core is a small part of Fabric."], "09_architecture");
  }
  {
    const s = slide("Each item has one clear job.", "The core building blocks", "09_architecture");
    node(s, 0.6, 2.25, 2.6, 3.2, "Lakehouse", "Tables and files\n\nWhere data is accessed.", "lakehouse", C.teal);
    const list = [
      ["notebook", "Notebook", "Spark SQL exploration + checks", C.blue],
      ["dataflow", "Dataflow Gen2", "Power Query preparation + refresh", C.teal],
      ["lakehouse", "Summary tables", "Reusable analytical evidence", C.teal],
      ["notebook", "Notebook charts", "Visual explanation + checks", C.green],
      ["agent", "Data Agent", "Conversational questions", C.purple],
    ];
    list.forEach(([key, title, body, color], i) => {
      const y = 1.94 + i * 0.8;
      image(s, key, 4.0, y, 0.55);
      text(s, title, 4.95, y + 0.02, 3.2, 0.35, 22, color, { bold: true });
      text(s, body, 8.3, y + 0.05, 4.1, 0.4, 18, C.gray);
    });
    statement(s, "Dataflow prepares the summaries. The notebook checks and charts them. The agent queries them.");
    note(s, "Distinguish responsibilities: the lakehouse organizes approved shortcuts and learner-owned Delta summaries. One notebook explores sources in Spark SQL and later checks and charts saved evidence. OMOP Learning Dataflow uses Power Query to prepare and refresh exactly two local summaries. The Data Agent queries those saved tables through the lakehouse SQL analytics endpoint; it does not read notebook memory, charts or Markdown. Summary definitions, independent grains and matching run metadata make the result reproducible.",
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
    node(s, 0.6, 2.03, 2.6, 1.55, "Shared OMOP", "People + visits", "lakehouse", C.teal);
    node(s, 3.7, 2.03, 2.6, 1.55, "Your lakehouse", "Read-only shortcuts", "lakehouse", C.teal);
    node(s, 6.8, 2.03, 2.5, 1.55, "Notebook", "Spark SQL checks", "notebook", C.blue);
    node(s, 9.8, 2.03, 2.93, 1.55, "Dataflow Gen2", "Power Query preparation", "dataflow", C.teal);
    text(s, "checked reference", 8.6, 1.7, 1.9, 0.28, 11, C.blue, { align: "center" });
    node(s, 9.3, 4.63, 3.43, 1.55, "Saved summaries", "Local lab Delta tables", "lakehouse", C.teal);
    node(s, 4.95, 4.63, 3.3, 1.55, "Notebook charts", "Read + explain saved results", "notebook", C.green);
    node(s, 0.6, 4.63, 3.3, 1.55, "Data Agent", "Query selected summaries", "agent", C.purple);
    arrow(s, 3.23, 2.8, 3.67, 2.8);
    arrow(s, 6.33, 2.8, 6.77, 2.8);
    arrow(s, 9.33, 2.8, 9.77, 2.8, "", C.blue, true);
    arrow(s, 11.26, 3.61, 11.26, 4.6, "", C.teal);
    text(s, "refresh + readback", 9.42, 3.98, 2.9, 0.32, 12, C.teal);
    arrow(s, 9.27, 5.4, 8.28, 5.4, "read", C.green);
    arrow(s, 11.01, 6.21, 11.01, 6.55, "", C.purple, false, false);
    arrow(s, 11.01, 6.55, 2.25, 6.55, "", C.purple, false, false);
    arrow(s, 2.25, 6.55, 2.25, 6.21, "", C.purple);
    text(s, "Lakehouse SQL query path to the same saved evidence", 3.7, 6.67, 6.9, 0.26, 12, C.purple, { align: "center" });
    note(s, "Show this end-to-end architecture before demos. Shared OMOP supplies approved cdm shortcuts in OMOP_Learning_Lakehouse. OMOP Learning Notebook checks sources with Spark SQL. The dashed notebook-to-Dataflow arrow is the checked-reference handoff, not a transfer of Python variables: Dataflow independently reads the same person/visit shortcuts through the Lakehouse connector. OMOP Learning Dataflow prepares and refreshes exactly lab.population_summary and lab.visits_by_type in the local lab schema; the notebook independently reads them back with SQL. Bottom row: Lab 3 reads saved summaries for checked charts. The purple route means the Data Agent queries the same saved tables through the SQL analytics endpoint, not notebook memory, chart pixels or Markdown. The human Lab 3 Checked findings note is the answer key, not an agent data source. Tables share refresh metadata but have independent grains and must not be joined. Spark success does not establish SQL synchronization or participant access. Arrows show logical data/evidence access, never credential transfer.",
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
      ["pipeline", "Prepare sources", "Variable Library + pipeline\nPreparation notebooks\nBronze / Silver / Gold / OMOP", C.blue, C.blueLt],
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
    statement(s, "Your notebook, Dataflow, saved summaries and agent turn prepared sources into checked analysis.");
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
    note(s, "Before delivery, verify Fabric Free activation, assigned workspace capacity, source reads, Notebook Copilot and Data Agent surfaces under the actual participant identity. Lab 2 refresh requires Member-or-higher workspace access plus access to its connections. Copilot requires eligible paid F2+ capacity and enabled AI settings; F2 is a feature minimum, not a concurrency recommendation. Match account/workspace seat numbers. No trial, tenant change or shared permission repair is a learner step. Lab 4 queries the two summary tables directly. Never share credentials or redirect learners to a personal workspace as a workaround.",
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
    text(s, "%%sql\nDESCRIBE TABLE cdm.person;", 0.94, 3.35, 5.35, 1.1, 17, C.green, { fontFace: F.code });
    rect(s, 0.94, 4.68, 5.35, 0.64, C.greenLt);
    text(s, "Keys -> links -> aggregate counts", 1.1, 4.78, 5.03, 0.4, 17, C.green, { bold: true });
    steps(s, ["Explore people and visit schemas.", "Check keys and person-to-visit links.", "Record aggregate counts to reconcile."], 7.3, 2.17, 5.4, 1.1);
    statement(s, "You build: OMOP Learning Notebook. Check: explain the grain and reproduce the aggregates.");
    note(s, "DEMO PLAN (show the live notebook, not this schematic):\n1. Create OMOP Learning Notebook in the assigned participant workspace; attach schema-enabled OMOP_Learning_Lakehouse as default. Use only cdm.person and cdm.visit_occurrence.\n2. Follow Lab 1's three Notebook Copilot prompts for Spark SQL: explore schemas, calculate/check aggregates, and explain the evidence. Inspect SQL before applying it. Part B has two complete %%sql DESCRIBE fallbacks; Part C has four complete SQL fallback cells.\n3. Run all four Part C cells in order. Require PASS for six key checks: null/duplicate person key, null/duplicate visit key, null visit person key and unmatched visit person. Require reconciliation and the 100-category check to pass; stop for coach help on failure, without repairing sources.\n4. Save total people, recorded visits, distinct people with visits, visits / all people and raw visit-type counts in Markdown. Preserve null and empty types separately. An empty population has a null ratio; people without visits remain in the denominator.\n5. Ask the coach for the source publication/version and record it or not supplied. Lab 1 creates no Python variables/functions; Lab 2 reruns its four Part C SQL cells and uses saved notes. No source rows are displayed or exported.",
      ["The notebook creates reproducible checks.", "Counts come from your source, not a slide."], "03_lab1_omop_notebook");
  }
  {
    const s = slide("Lab 2  /  Prepare reusable evidence with Dataflow.", "Dataflow Gen2 demonstration", "04_lab2_omop_semantic_model");
    node(s, 0.6, 1.95, 5.85, 2.3, "Population summary", "lab.population_summary\nOne row: people, visits, ratio and denominator", "lakehouse", C.teal, C.tealLt);
    node(s, 6.85, 1.95, 5.88, 2.3, "Visits by type", "lab.visits_by_type\nOne row per raw type, including unknowns", "lakehouse", C.blue, C.blueLt);
    const flow = [["Label refresh", C.blue], ["Power Query", C.teal], ["Save and run", C.green], ["SQL readback", C.purple]];
    flow.forEach(([label, color], i) => {
      const x = 0.6 + i * 3.13;
      rect(s, x, 4.8, 2.74, 0.75, color);
      text(s, label, x, 4.91, 2.74, 0.5, 22, C.white, { bold: true, align: "center" });
      if (i < 3) arrow(s, x + 2.77, 5.17, x + 3.09, 5.17);
    });
    statement(s, "Two independent grains. Shared run ID identifies the refresh. Saved counts reconcile.");
    note(s, "DEMO PLAN:\n1. Confirm participant Member-or-higher workspace access and connection access. Reopen the notebook, run all four Lab 1 Part C SQL cells, require PASS and save checked totals/raw types. Generate one UUID and UTC timestamp with Lab 2's Python metadata cell; save both printed values in Markdown. This labels a summary refresh, not the source publication.\n2. Create OMOP Learning Dataflow in the assigned workspace. Use the Lakehouse connector with Navigate using full hierarchy; select the two cdm shortcuts in OMOP_Learning_Lakehouse. Keep PersonSource(person_id) and VisitsSource(visit_occurrence_id, person_id, visit_source_value) without destinations or staging. Do not filter/deduplicate source rows.\n3. Add required Text parameters AnalysisRunId and GeneratedAtUtc from the saved values. In Dataflow Copilot, use each of Part C's two selected-query prompts: population_summary and visits_by_type. Review exact columns/types, one global row, independent grains, all-people denominator and distinct null/empty categories. The two collapsed Power Query fallbacks are complete alternatives in Advanced editor, not notebook cells.\n4. Set only the summary query destinations to the two local lab tables: Replace, Fixed schema and SQL metadata synchronization. Use Save and run; wait for a successful Recent runs entry. Source/helper queries have no destinations.\n5. Paste saved run/timestamp literals into Part E and run its three independent SQL readback cells. Check structure, fresh source aggregates, exact bidirectional type comparison, matching metadata and reconciliation; compare against saved Lab 1 notes. No earlier Python variables/functions are needed.\n6. Separate replacements are not atomic. Failed/interrupted/mixed refresh requires a new label, full successful refresh and readback before proceeding. Retain source version notes or not supplied. Do not modify shared sources or permissions.",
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
    steps(s, ["Check saved evidence with SQL.", "Draw two Python charts.", "Save your checked explanation."], 8.2, 2.22, 4.5, 1.12, C.green);
    statement(s, "Your notebook combines reproducible calculations, charts, and the explanation an AI answer needs.");
    note(s, "DEMO PLAN:\n1. Reopen OMOP Learning Notebook. Use Part A's Notebook Copilot prompt and independent Python fallback: spark.sql reads only lab.population_summary and lab.visits_by_type; Python assertions stop bad counts, ratio, denominator, metadata, duplicate/raw groups and reconciliation. Check the 100-group limit before collecting types. This cell defines its own p and type_rows; no Lab 1/2 Python state is required.\n2. Use Part B's Copilot prompt to draw two matplotlib charts from the checked saved data: all people versus distinct people with visits, and visits by raw source type. Use its complete Python fallback if needed. Unknown null and empty strings get distinct labels. The slide is schematic, not measured workshop data.\n3. Explain empty population, no visits and the null/zero ratio distinction. Visits / all people is not a percentage or clinical outcome.\n4. Use Part C's Copilot prompt to draft an explanation, then verify every statement against the checked outputs. Save a Markdown cell headed Lab 3 — Checked findings with counts, ratio, raw types, denominator, units, run ID, UTC time, supplied source version or not supplied, and limitations.\n5. Lab 4 uses that unchanged note as its human answer key. The agent cannot read the note, notebook variables or charts.",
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
    steps(s, ["Select the two lakehouse summaries.", "Test against Lab 3's saved answer key.", "Improve one instruction and retest."], 8.2, 2.22, 4.5, 1.12, C.purple);
    statement(s, "Everyday questions become read-only queries over evidence you have already checked.");
    note(s, "DEMO PLAN:\n1. Rerun Lab 3 Part A, compare with Lab 2 notes and retain Lab 3 — Checked findings as the unchanged answer key. Verify synchronized lab tables through the SQL analytics endpoint under the participant identity. Do not refresh the Dataflow during evaluation.\n2. Manually create draft OMOP Learning Agent in the assigned workspace. Add OMOP_Learning_Lakehouse; select only lab.population_summary and lab.visits_by_type, deselecting cdm/workshop shortcuts. Notebook Copilot drafts instructions, not the agent UI.\n3. Review/apply Lab 4's instruction prompt or complete fallback. Define independent grains, no join, all-people denominator, null/empty/empty-data semantics, metadata and count checks. Source version is not in these tables: the agent must not invent it or equate it with analysis_run_id.\n4. Save Lab 4 — Agent checks with asked/expected/observed/pass-or-fail entries. Compare counts, ratio, raw types and refresh metadata with the saved answer key. Inspect generated source-native T-SQL where available; notebook %%sql Spark SQL is not endpoint T-SQL. Test unsupported time/facility/clinical questions.\n5. Improve one instruction without changing data or expected answers; start fresh conversations and rerun affected and regression questions. Record actual behavior, not promised accuracy.\n6. Keep the participant agent draft. The separate organizer ontology-context demonstration uses Gold, not these local summaries; ontology context is not a Graph/GQL execution source. Instructions and table selection are task scoping, not security enforcement.",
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
    const s = slide("Ontology context connects business terms to evidence.", "Meet the ontology", "07_open_hack_kickoff");
    const groups = [
      [null, "Ontology context", "Entities, relationships,\ndefinitions and bindings.", C.purple, C.purpleLt],
      ["agent", "Data Agent", "Interpret the question.\nChoose a relevant source.", C.teal, C.tealLt],
      ["notebook", "Source check", "Inspect the native query.\nVerify its aggregate answer.", C.blue, C.blueLt],
    ];
    groups.forEach(([key, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 1.98, 3.77, 3.7, fill);
      if (key) {
        image(s, key, x + 0.28, 2.28, 0.8);
      } else {
        pill(s, "Entity", x + 0.28, 2.48, 1.1, C.white, color);
        pill(s, "Source", x + 2.18, 2.48, 1.1, C.white, color);
        arrow(s, x + 1.42, 2.68, x + 2.12, 2.68, "", color);
      }
      text(s, title, x + 0.28, 3.5, 3.2, 0.6, 26, color, { bold: true });
      text(s, body, x + 0.28, 4.47, 3.2, 0.92, 18, C.ink);
    });
    statement(s, "Domain context helps shape a question. Source-backed analysis checks the answer.");
    note(s, "Use this key-points slide before the optional organizer demonstration. Ontology context gives a Data Agent governed entity/property/relationship definitions, synonyms, mappings and bindings to interpret business terms and choose sources. The underlying source executes SQL/KQL/DAX with requesting-user permissions; the ontology is not the execution endpoint. Graph/GQL is a separate source capability, not the automatic execution path of ontology context. Integration is preview; confirm availability and preview runtime before delivery. This is a separate Gold-backed organizer agent, not the participants' two-summary agent. No participant ontology authoring is required.",
      ["Context gives relationships meaning.", "The backing data determines what an answer can claim."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Trace an everyday question through governed context.", "Ontology-context demonstration", "07_open_hack_kickoff");
    const entities = [
      ["Organization", "conformed.\ndim_organization", C.purple, C.purpleLt],
      ["Facility", "conformed.\ndim_facility", C.teal, C.tealLt],
      ["Measure Result", "benchmark.\nfact_cms_measure_result", C.blue, C.blueLt],
    ];
    entities.forEach(([title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      node(s, x, 2.05, 3.77, 2.45, title, body, "lakehouse", color, fill);
      if (i < 2) arrow(s, x + 3.79, 3.25, x + 4.15, 3.25, "", color);
    });
    text(s, "contains", 3.55, 1.7, 2.1, 0.28, 13, C.purple, { align: "center" });
    text(s, "has measure results", 7.5, 1.7, 2.4, 0.28, 13, C.teal, { align: "center" });
    text(s, "How many facilities in this organization have measure results?", 0.6, 4.88, 12.13, 0.75, 25, C.navy, { bold: true });
    statement(s, "Business terms -> ontology bindings -> source-native query -> independently checked answer.");
    note(s, "DEMO PLAN (5-10 minutes; prepare and rehearse before kickoff):\n1. Confirm ontology-context preview availability, preview runtime, the deployed Gold bindings and organizer source permissions. Create/use a separate organizer demo Data Agent, never broaden the participant Lab 4 agent or mutate AMC_Shared_Ontology.\n2. Show Sources -> Add sources -> Add an ontology. Inspect AMC_Shared_Ontology: Organization contains Facility and Facility has Measure Result. The shown bindings come from current repository declarations; verify the deployed definitions before live delivery.\n3. Ask the displayed aggregate question with a coach-approved organization scope. Inspect the selected backing source and generated source-native query. Count distinct facilities having measure results, not measure-result rows; apply the same organization filters in an independently checked query. Do not present the teaching diagram as a measured answer.\n4. Explain definitions/synonyms/mappings and source selection. Ontology supplies context; Gold executes the query under the requesting user's permissions. Graph/GQL is separate. Source periods and public/synthetic provenance remain distinct; no patient rows or cross-population joins.\n5. The preview does not allow individual entity selection within an ontology, so selection is not an aggregate-only security boundary. Sharing an agent does not grant source access. Confirm refreshed context before delivery.\n6. If preview, access or query execution is unavailable, explain verified metadata and label execution not run verbally; do not invent counts. Live delivery requires a separate organizer rehearsal. Keep the participant two-summary agent unchanged.",
      ["Ontology connects business vocabulary to governed sources.", "The native query and independent check establish the answer."], "07_open_hack_kickoff", [
        "organizer/tools/generate_shared_platform.py",
        "https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources",
      ]);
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
    note(s, "This is an optional, unprovisioned interface design exercise, not a deployed Foundry-to-Fabric connection. Complete the core solution first. Start from the current checked summaries and notebook findings; design one allowlisted aggregate request and clearly fabricated response. A notebook Markdown contract is a complete stretch result. Direct Foundry project/model access is separately coach-approved and not implied by Fabric workspace access or resource-group Reader. Do not deploy models, connect tools to Fabric, send source data or create credentials. Future integration needs separate authorization, classification, service-coverage, residency, logging, egress and cost review; regional resource names do not establish processing residency.",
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
