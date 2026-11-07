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
pptx.title = OPEN_HACK_ONLY ? "HDAA26 | Your question, your tools" : "HDAA26 | Build one trustworthy answer";
pptx.subject = "Microsoft Fabric workshop, setup, architecture, and Open Hack";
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
  if (lesson) refs.push(`hackathon_guidance/${lesson}.md`, `${HUB}/?lesson=${lesson}`);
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

async function build() {
  if (!OPEN_HACK_ONLY) {
  start("Welcome and the Fabric landscape");
  {
    const s = slide("Build one\ntrustworthy answer", "HDAA26  |  Data + AI Open Hack", "", true, true);
    text(s, "Build one\ntrustworthy answer", 0.6, 2.0, 7.3, 1.9, 48, C.white, { fontFace: F.head, valign: "top" });
    rect(s, 0.6, 0.82, 2.32, 0.62, C.white);
    s.addImage({ path: path.join(ASSETS, "ms.png"), x: 0.75, y: 0.93, w: 2.02, h: 0.43, altText: "Microsoft logo" });
    text(s, "Learn Fabric with Copilot.\nThen build something your team can explain.", 0.6, 4.38, 7.5, 1.05, 23, "DCEBF7", { valign: "top" });
    const visual = [["notebook", 8.6, 2.0], ["model", 11.0, 2.0], ["report", 8.6, 4.3], ["agent", 11.0, 4.3]];
    visual.forEach(([key, x, y]) => {
      rect(s, x - 0.15, y - 0.15, 1.75, 1.75, C.white);
      image(s, key, x + 0.1, y + 0.03, 1.25);
    });
    note(s, "Welcome participants. Introduce the coaches and help channel verbally. The four artifacts represent the learning goals, not a promise that every account has individual authoring rights. Use mixed-license collaboration as described in setup. No institution-specific logo was supplied; the deck does not invent an event or customer logo.",
      ["Build an answer, not an entire healthcare platform.", "Understand the four pieces and how they connect."], "01_intro");
  }
  {
    const s = slide("Four skills. One connected solution.", "What you will learn", "01_intro");
    const data = [
      ["notebook", "Explore", "Check the data\nbefore using it.", C.blue],
      ["model", "Define", "Give measures a\nconsistent meaning.", C.teal],
      ["report", "Explain", "Make the result\nvisible and usable.", C.green],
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
    note(s, "Describe each learning skill before naming product details. Participants without paid Power BI authoring licenses contribute their own data work and pair with a licensed author for the model and report. Do not equate opening an artifact with authoring it.",
      ["The artifacts serve different purposes.", "Their answers must agree."], "01_intro");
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
      ["model", "Semantic models", "Define analytical meaning", true],
      ["report", "Power BI reports", "Explain results visually", true],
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
    statement(s, "Blue: the tools you will build with or explore today. Gray: supporting or wider capabilities.");
    note(s, "Separate product education from the solution architecture on the following slides. OneLake is the storage foundation; lakehouses are one way to organize and use its data. Fabric also includes warehouses, real-time intelligence, mirroring, machine learning and event-driven capabilities; this is a representative landscape, not an exhaustive catalog. Integration is prepared by organizers, not a required learner build.",
      ["Choose capabilities for the question.", "Today's core is a small part of Fabric."], "09_architecture");
  }
  {
    const s = slide("Each item has one clear job.", "The core building blocks", "09_architecture");
    node(s, 0.6, 2.25, 2.6, 3.2, "Lakehouse", "Tables and files\n\nWhere data is accessed.", "lakehouse", C.teal);
    const list = [
      ["notebook", "Notebook", "Code + checks", C.blue],
      ["model", "Semantic model", "Relationships + measures", C.teal],
      ["report", "Report", "Visual explanation", C.green],
      ["agent", "Data Agent", "Conversational questions", C.purple],
    ];
    list.forEach(([key, title, body, color], i) => {
      const y = 1.94 + i * 1.01;
      image(s, key, 4.0, y, 0.65);
      text(s, title, 4.95, y + 0.02, 3.2, 0.35, 22, color, { bold: true });
      text(s, body, 8.3, y + 0.05, 4.1, 0.4, 18, C.gray);
    });
    statement(s, "A report and an agent use the model; neither prepares the source data.");
    note(s, "Point out that a notebook is not a report, and a semantic model is not a lakehouse. A semantic model provides relationships and measures that downstream experiences can reuse. A Data Agent can support multiple source types, but our Lab 4 intentionally uses the learner semantic model.",
      ["Data, code, meaning, visuals and conversation are separate responsibilities."], "09_architecture");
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
    text(s, "Models, reports,\nontology + graph", 10.05, 2.86, 2.65, 1.0, 18, C.gold);
    text(s, "Core lab shortcuts\nPeople + visits", 10.05, 4.98, 2.65, 1.0, 18, C.teal);
    arrow(s, 9.72, 3.35, 10.0, 3.35, "", C.gold);
    arrow(s, 9.72, 5.43, 10.0, 5.43, "", C.teal);
    text(s, "Athena vocabulary supports OMOP standardization; it is not a patient crosswalk.", 0.6, 6.45, 12.13, 0.35, 15, C.gray);
    note(s, "Trace BronzeLakehouse to SilverLakehouse, then distinguish GoldLakehouse from OMOPLakehouse. Gold is curated analytics; OMOP is a separate standardized clinical layer, not a fourth medallion stage. CMS facility data stays source-separated and is not an input to patient-level OMOP. The clinical OMOP branch uses Synthea from Silver and pinned Athena vocabulary in its own vocab schema. Preparation pipelines and notebooks are organizer-owned.",
      ["Gold and OMOP serve different purposes.", "CMS is not patient-level OMOP evidence."], "09_architecture");
  }
  {
    const s = slide("Trace the answer from source to experience.", "Your solution architecture", "09_architecture");
    node(s, 0.6, 2.2, 2.6, 3.45, "Shared OMOP", "cdm.person\ncdm.visit_occurrence", "lakehouse", C.teal);
    node(s, 3.8, 2.2, 2.65, 3.45, "Your lakehouse", "Approved shortcuts\nSame shared tables", "lakehouse", C.teal);
    node(s, 7.05, 1.95, 2.45, 1.45, "Notebook", "Check grain + counts", "notebook", C.blue);
    node(s, 7.05, 4.2, 2.45, 1.45, "Model", "Define relationships", "model", C.teal);
    node(s, 10.12, 3.92, 2.6, 1.45, "Report", "Show the measures", "report", C.green);
    node(s, 10.12, 5.52, 2.6, 1.16, "Data Agent", "", "agent", C.purple);
    arrow(s, 3.22, 3.52, 3.77, 3.52);
    arrow(s, 6.47, 2.68, 7.02, 2.68);
    arrow(s, 6.47, 4.92, 7.02, 4.92);
    arrow(s, 8.27, 3.43, 8.27, 4.17, "", C.blue, true);
    text(s, "reconcile", 8.54, 3.58, 1.3, 0.33, 13, C.blue);
    arrow(s, 9.52, 4.64, 10.09, 4.64);
    arrow(s, 9.52, 5.38, 9.83, 5.38, "", C.gray, false, false);
    arrow(s, 9.83, 5.38, 9.83, 6.1, "", C.gray, false, false);
    arrow(s, 9.83, 6.1, 10.09, 6.1);
    text(s, "Solid arrows: access/query path. Dashed: compare notebook results with model measures.", 0.6, 6.47, 8.5, 0.35, 14, C.gray);
    note(s, "This is the end-to-end learner architecture to show before the lab demonstrations. Both notebook and semantic model read the shortcut-backed tables. The notebook does not have to create a new table for Lab 2: it checks the same source. Report and Data Agent use the model, so filter context and measure definitions must agree. The learning hub is a separate instruction app and is not part of this analytical data path.",
      ["The model reads the same tables the notebook checks.", "Report and agent reuse the model."], "09_architecture");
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
    text(s, "OMOP Learning\nLakehouse", 8.7, 2.83, 3.6, 0.9, 23, C.teal, { bold: true });
    text(s, "Schema-enabled; shortcuts preserve schemas\nCreate your own items here", 7.45, 4.0, 4.9, 0.9, 18, C.gray);
    arrow(s, 5.88, 3.4, 7.12, 3.4, "read");
    statement(s, "Shortcuts do not grant permissions or make shared tables safe to edit.", 6.12, C.goldLt, C.gold);
    note(s, "Demonstrate the approved source selection from HDAA-DataEngineering and the learner-owned schema-enabled lakehouse. Add cdm.person, cdm.visit_occurrence, cdm.condition_occurrence and workshop.candidate_readiness. Keep source schemas. Shortcuts do not pin a source version and do not inherently prevent writes. Verify source read access through both Spark and SQL/model entry points using participant identities. For broad read-only access on approved lakehouses, grant the participant group base Read plus ReadAll (Read all with Apache Spark) and ReadData (Read all with SQL analytics endpoint); source-workspace Viewer alone does not grant ReadAll. Check enabled OneLake security roles and approved table/folder scope. Shared semantic models separately need Read + Build for report creation. Do not grant source-workspace Contributor as a read-access workaround or expose private vocabulary packages. Derived tables, if needed later, belong in a separate learner-owned lab schema.",
      ["Shared sources stay read-only.", "Own your artifacts, not copies of the shared platform."], "02_environment_check", [
        "https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-sharing",
      ]);
  }
  {
    const s = slide("What the prepared Fabric items are for.", "Built-item map", "09_architecture");
    const groups = [
      ["pipeline", "Prepare", "Variable Library + pipeline\nPreparation notebooks\nBronze / Silver / Gold / OMOP", C.blue, C.blueLt],
      ["model", "Compare", "Reference models + reports\nShared / Lab reference agents\nOptional fictional FIT reference", C.teal, C.tealLt],
      ["graph", "Explore", "Gold ontology + graph\nJourney / imaging example\nSeparate evidence paths", C.purple, C.purpleLt],
    ];
    groups.forEach(([key, title, body, color, fill], i) => {
      const x = 0.6 + i * 4.18;
      rect(s, x, 2.03, 3.77, 3.62, fill);
      image(s, key, x + 0.28, 2.3, 0.7);
      text(s, title, x + 0.28, 3.26, 3.2, 0.5, 26, color, { bold: true });
      text(s, body, x + 0.28, 4.02, 3.2, 1.28, 17, C.ink);
    });
    statement(s, "The learning hub explains the steps. You build your notebook, model, report and agent.");
    note(s, "Name AMC-OMOP Variable Library and AMC - Run Data Steps as organizer configuration and orchestration. Three reference models and matching sample reports provide comparison; Shared and Lab reference agents have designated model scopes. AMC_OMOP_Lab_Reference is optional and frozen, not the core source. AMC_Imaging_Sample plus notebook 09 supports the instructor Patient Journey; demonstration linkage is not verified clinical linkage. The hub is a native Fabric App, not a Power BI report or Org app. See the architecture page's full inventory rather than listing every preparation notebook on screen.",
      ["Prepared items have different jobs.", "References are not replacements for learner work."], "09_architecture");
  }
  {
    const s = slide("Three evidence types. Keep their meaning separate.", "Know your dataset", "11_omop_data_reference");
    const data = [
      ["SYNTHETIC", "Synthea -> OMOP", "People, visits and recorded events.\nUseful for learning analytical workflows.", "notebook", C.blueLt, C.blue],
      ["PUBLIC AGGREGATES", "CMS facility data", "Published facility-level evidence.\nKeep its source and reporting period.", "report", C.tealLt, C.teal],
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
    statement(s, "Do not infer real clinical outcomes, join fictional people to OMOP, or explain CMS with synthetic events.", 6.15, C.goldLt, C.gold);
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
    statement(s, "Keep credentials private. Build in your assigned workspace; read shared sources only.");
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
    note(s, "Confirm Fabric Free activation, actual personal-workspace capacity assignment, source access and each Copilot surface under a Free-only identity before releasing revised guided-lab destinations. No paid license SKU assigned to an account is not proof of completed activation or authoring. Non-Power BI tools have capacity-based requirements; personal model/report authoring and collaborative Power BI authoring have different licensing rules. Do not silently substitute a lakehouse agent for the model-backed guided Lab 4. In the Open Hack, lakehouse-backed agents are an independent optional route. Never share credentials.",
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
    text(s, "Approved in-product data work.\nReview code, DAX and interpretation.", 0.85, 4.63, 5.35, 0.65, 18, C.ink);
    rect(s, 6.85, 3.65, 5.88, 1.9, C.goldLt);
    text(s, "Your checks", 7.1, 3.9, 5.35, 0.4, 23, C.gold, { bold: true });
    text(s, "Inspect the source, calculation and filters.\nKeep unknowns and limitations visible.", 7.1, 4.63, 5.35, 0.65, 17, C.ink);
    statement(s, "No Copilot? Use the copy/paste code or manual steps in the learning hub.");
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
    statement(s, "Recorded activity is not complete history, clinical eligibility or a validated outcome.");
    note(s, "Introduce grain before calculations. person_id links one person to many visits. Lab 1 checks nonnull unique person and visit keys plus unmatched visit person IDs. The source population is measured during the lab; there are no fixed expected OMOP population counts. condition_occurrence and candidate_readiness are discovery shortcuts for later exploration, not required extra tables in the core model.",
      ["Know the grain before counting.", "Keep one understandable question across the labs."], "03_lab1_omop_notebook");
  }
  {
    const s = slide("Lab 1  /  Explore before you calculate.", "Notebook demonstration", "03_lab1_omop_notebook");
    browser(s, 0.6, 1.95, 6.1, 3.85, "OMOP Learning Notebook  /  workflow sketch");
    image(s, "notebook", 0.9, 2.6, 0.66);
    text(s, "Inspect schemas", 1.9, 2.64, 4.35, 0.45, 23, C.blue, { bold: true });
    text(s, "person.printSchema()\nvisit_occurrence.printSchema()", 0.94, 3.45, 5.35, 0.85, 19, C.green, { fontFace: F.code });
    rect(s, 0.94, 4.68, 5.35, 0.64, C.greenLt);
    text(s, "Keys -> links -> aggregate counts", 1.1, 4.78, 5.03, 0.4, 17, C.green, { bold: true });
    steps(s, ["Explore people and visit schemas.", "Check keys and person-to-visit links.", "Record aggregate counts to reconcile."], 7.3, 2.17, 5.4, 1.1);
    statement(s, "You build: OMOP Learning Notebook. Check: explain the grain and reproduce the aggregates.");
    note(s, "DEMO PLAN (show the live notebook, not this schematic):\n1. Create a blank OMOP Learning Notebook in the participant workspace and attach OMOP Learning Lakehouse.\n2. Open Lab 1 and show the notebook Copilot prompt. Ask for schema, key and aggregate checks over cdm.person and cdm.visit_occurrence; no row extraction.\n3. Inspect the proposed PySpark before inserting and running it. Explain the keys and visit_concept_id/visit_type_concept_id meaning from the actual lesson rather than inventing labels.\n4. Check nulls, duplicate person_id and visit_occurrence_id, and unmatched visit person IDs. If a check fails, ask a coach; do not repair the shared source.\n5. Record Total People, Recorded Visits, People with Visits, and visit-type distribution. Unknown visit types stay visible.\n6. Use the complete copy/paste fallback in the hub if Copilot is unavailable. The two schema lines on the slide are a conceptual sketch, not the standalone lab script.",
      ["The notebook creates reproducible checks.", "Counts come from your source, not a slide."], "03_lab1_omop_notebook");
  }
  {
    const s = slide("Lab 2  /  Give the answer a shared meaning.", "Semantic model demonstration", "04_lab2_omop_semantic_model");
    node(s, 0.6, 1.95, 4.0, 1.6, "person", "person_id: unique key", "model", C.teal);
    node(s, 8.73, 1.95, 4.0, 1.6, "visit_occurrence", "person_id: many visits", "model", C.blue);
    arrow(s, 4.63, 2.73, 8.7, 2.73, "", C.teal);
    text(s, "1 -> many / single direction", 4.8, 2.03, 3.72, 0.5, 17, C.teal, { bold: true, align: "center" });
    measure(s, "Total People", "All people in the current person filter context", 0.6, 4.03);
    measure(s, "Recorded Visits", "Count of recorded visits", 6.85, 4.03, 5.88);
    measure(s, "People with Visits", "Distinct people with a recorded visit", 0.6, 5.13);
    measure(s, "Visits per Person", "Recorded Visits / Total People", 6.85, 5.13, 5.88);
    statement(s, "You build: OMOP Learning Model. Check: four measures agree with your notebook.", 6.27);
    note(s, "DEMO PLAN:\n1. Use a PPU/Pro-enabled identity. Create OMOP Learning Model over person and visit_occurrence through the approved SQL/model route; follow the hub's current creation steps.\n2. Keep the model to these two tables. Configure one active, single-direction relationship person[person_id] (1) -> visit_occurrence[person_id] (*).\n3. Add the four DAX measures from Lab 2. Explain COALESCE for zero visits and DIVIDE for a missing/zero denominator. Add descriptions; do not rely on an undocumented Copilot inference.\n4. Reconcile all measures against the notebook. Visits per Person includes people without visits and is neither a percentage nor an annual/readmission rate.\n5. Show that visit-type filters do not filter the person table backward. Do not use bidirectional filtering merely to make Total People change.\n6. Participants without paid Power BI licenses pair with a licensed author; do not promise F64 grants authoring rights.",
      ["Measures carry reusable meaning.", "Relationship direction changes interpretation."], "04_lab2_omop_semantic_model");
  }
  {
    const s = slide("Lab 3  /  Make the checked answer visible.", "Report demonstration", "05_lab3_omop_report");
    browser(s, 0.6, 1.95, 7.0, 3.95, "OMOP Learning Report  /  illustrative layout, not measured results");
    [["Total People", 0.9], ["Recorded Visits", 3.1], ["Visits per Person", 5.3]].forEach(([v, x]) => {
      rect(s, x, 2.65, 1.98, 0.92, C.white, C.line);
      text(s, v, x + 0.1, 2.8, 1.78, 0.5, 15, C.blue, { bold: true, align: "center" });
    });
    text(s, "Recorded visits by type", 0.9, 3.85, 4.1, 0.35, 17, C.ink, { bold: true });
    [2.85, 1.85, 1.2].forEach((w, i) => rect(s, 0.93, 4.38 + i * 0.33, w, 0.18, [C.blue, C.teal, C.purple][i]));
    rect(s, 5.28, 3.98, 1.98, 1.43, C.blueLt);
    text(s, "Year of birth\nslicer", 5.45, 4.25, 1.64, 0.75, 17, C.navy, { align: "center" });
    steps(s, ["Use your checked model measures.", "Build cards, a chart and one slicer.", "Test totals and filter behavior."], 8.2, 2.22, 4.5, 1.12, C.green);
    statement(s, "You build: OMOP Learning Report. Check: labels, totals and filters tell the same story.");
    note(s, "DEMO PLAN:\n1. Create a blank one-page report from OMOP Learning Model using a licensed author.\n2. Ask report Copilot for a simple page using the existing measures; inspect the result. If the surface cannot create an element, follow the explicit manual steps.\n3. Add the required cards, visit-type chart and year-of-birth slicer. Keep unknown visit types visible. This slide is only a layout sketch; its bar lengths are not workshop findings.\n4. Compare unfiltered totals with the notebook. Apply the year-of-birth slicer and check the same filter context.\n5. Apply a visit-type selection. Explain why Total People can remain unchanged with the single-direction relationship.\n6. Keep titles clear: Visits per Person is not a percentage, annual rate or clinical outcome. For free-license participants, use an approved viewing route or coach screen-share rather than assume their Admin workspace role permits viewing.",
      ["Visual polish does not replace reconciliation.", "A filter can change visits without changing all people."], "05_lab3_omop_report");
  }
  {
    const s = slide("Lab 4  /  Ask, verify, then improve.", "Data Agent demonstration", "06_lab4_omop_data_agent");
    browser(s, 0.6, 1.95, 7.0, 3.95, "OMOP Learning Agent  /  conversation sketch");
    image(s, "agent", 0.92, 2.65, 0.65);
    rect(s, 1.95, 2.61, 5.27, 0.86, C.blueLt);
    text(s, "How many visits are recorded?", 2.16, 2.77, 4.85, 0.5, 20, C.blue, { bold: true });
    rect(s, 0.94, 3.9, 6.28, 1.44, C.white, C.line);
    text(s, "Check the answer against Recorded Visits.\nInspect the measure, filters and explanation.\nKeep unsupported conclusions out.", 1.16, 4.12, 5.84, 0.98, 18, C.ink);
    steps(s, ["Add the same semantic model.", "Check five questions against evidence.", "Improve one unclear or wrong answer."], 8.2, 2.22, 4.5, 1.12, C.purple);
    statement(s, "You build: OMOP Learning Agent (draft). Check: answers agree with the model.");
    note(s, "DEMO PLAN:\n1. Create a draft Data Agent in the learner workspace and attach OMOP Learning Model. This is a semantic-model-backed exercise, not a lakehouse/ontology agent substitution.\n2. Use the five checked questions in Lab 4 and compare with the notebook/model in the same context. Prefer the defined measures rather than an invented calculation.\n3. Inspect answer scope and explanation. Include an unsupported clinical question and show that available recorded evidence does not establish a clinical conclusion.\n4. Revise one instruction to improve clarity or correct an error, then rerun the affected question.\n5. Save as a draft. Do not publish, add external tools, or alter shared source permissions.\n6. Bridge to the ontology tour: the Gold-backed graph is a different representation; this agent does not automatically query it. Verify model access and licensing for the participant identity.",
      ["Fluent answers still require checks.", "Improve the agent using evidence, not confidence."], "06_lab4_omop_data_agent");
  }
  {
    const s = slide("One definition must survive every interface.", "Reconciliation", "04_lab2_omop_semantic_model");
    measure(s, "Visits per Person", "Recorded Visits / Total People", 0.6, 2.03, 12.13);
    const cells = [
      ["notebook", "Reproduce it", C.blue], ["model", "Define it", C.teal],
      ["report", "Label it", C.green], ["agent", "Explain it", C.purple],
    ];
    cells.forEach(([key, title, color], i) => {
      const x = 0.6 + i * 3.13;
      image(s, key, x + 0.8, 3.5, 1.0);
      text(s, title, x, 4.86, 2.74, 0.5, 22, color, { bold: true, align: "center" });
    });
    statement(s, "The denominator includes people with no recorded visits. This is not a percentage or readmission rate.");
    note(s, "Pause for a fast verbal check: What is the denominator? Which filters are active? Why can a person with no visit still belong in Total People? An unknown value is not a negative result. Missing denominators must not be forced into a 0% result. Reconciliation includes meaning and filter context, not only visually matching numbers.",
      ["A matching number with the wrong denominator is still wrong."], "04_lab2_omop_semantic_model");
  }

  }
  start("Open Hack and ontology");
  if (OPEN_HACK_ONLY) {
    const s = slide("Your question.\nYour tools.", "HDAA26  |  Open Hack", "07_open_hack_kickoff", true, true);
    rect(s, 0.6, 0.82, 2.32, 0.62, C.white);
    s.addImage({ path: path.join(ASSETS, "ms.png"), x: 0.75, y: 0.93, w: 2.02, h: 0.43, altText: "Microsoft logo" });
    text(s, "Your question.\nYour tools.", 0.6, 2.0, 7.3, 1.9, 48, C.white, { fontFace: F.head, valign: "top" });
    text(s, "Bring your idea. Explore what is possible.\nCreate something useful with Fabric.", 0.6, 4.38, 7.5, 1.05, 23, "DCEBF7", { valign: "top" });
    ["notebook", "lakehouse", "agent"].forEach((key, i) => {
      rect(s, 9.0, 1.8 + i * 1.62, 2.1, 1.4, C.white);
      image(s, key, 9.55, 1.98 + i * 1.62, 1.0);
    });
    note(s, "Introduce the Open Hack as a free-choice build, not a prescribed clinical challenge. The icons are optional tools, not required outputs. Rehearse available features with the intended participant identity. Personal-workspace guided labs must pass the separate Free-only validation before delivery.",
      ["Choose your own question and tools.", "A checked, useful result is enough."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Ontology, graph and model answer different needs.", "Meet the ontology", "07_open_hack_kickoff");
    const groups = [
      [null, "Ontology", "What kinds of entities exist?\nHow are they related?", C.purple, C.purpleLt],
      ["graph", "Graph", "Which connections can I follow?\nWhat does a path mean?", C.teal, C.tealLt],
      ["model", "Semantic model", "Which measures do I calculate?\nHow do filters behave?", C.blue, C.blueLt],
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
    statement(s, "The shared ontology is Gold-backed. It is not automatically connected to your Lab 4 agent.");
    note(s, "Use this bridge after Lab 4 and before the Open Hack tour. Ontology defines domain entities and relationships; materialized graph supports traversal; semantic model supports analytical relationships, measures and filter behavior. The shared ontology binds directly to Gold, not the OMOP model. Materialization is separate from report/model refresh. Do not present ontology authoring as a fifth required lab.",
      ["Related concepts are not interchangeable products.", "The lab agent still reads its model."], "07_open_hack_kickoff");
  }
  {
    const s = slide("Follow one relationship back to its source.", "Optional ontology example", "07_open_hack_kickoff");
    node(s, 0.6, 2.35, 4.5, 2.45, "Patient", "Gold: conformed.dim_patient\nSynthetic domain entity", "graph", C.purple, C.purpleLt);
    node(s, 8.23, 2.35, 4.5, 2.45, "ReadmissionEvent", "Gold: quality.fact_readmission\nIllustrative quality event", "graph", C.teal, C.tealLt);
    arrow(s, 5.13, 3.57, 8.2, 3.57, "", C.purple);
    text(s, "Patient experienced\nReadmission Event", 5.35, 2.48, 2.6, 0.9, 18, C.purple, { bold: true, align: "center" });
    text(s, "Illustrative synthetic Gold relationship. Backing tables explain what the connection means.", 0.6, 5.21, 12.13, 0.52, 17, C.gray);
    statement(s, "A connection suggests a question. Its source tells you what you can claim.");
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
    note(s, "These ideas are grounded in the existing model contracts, not promises of live access or findings. OMOP cdm.person and cdm.visit_occurrence support recorded activity; workshop evidence and terminology tables support coverage and mapping exploration. Gold quality.fact_hcahps contains synthetic experience scores; quality.fact_access_effectiveness contains synthetic scheduling fields. Public CMS uses benchmark.fact_cms_measure_result and conformed.dim_cms_measure, with measure/unit/period/release context. Teams can read approved lakehouse tables without consuming a reference Power BI model. Keep public, synthetic and fictional evidence separate. The 26 diagnosis-readiness pairs remain an optional source catalog, not assigned challenges. Ask coaches for unfamiliar source semantics or permissions.",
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
    const s = slide("A Fabric toolkit without Pro or PPU.", "Choose only what you need", "08_open_hack_challenges");
    text(s, "Requires eligible capacity, Fabric access and applicable permissions.", 0.6, 1.64, 12.13, 0.27, 14, C.gray);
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
    statement(s, "Fabric access, eligible capacity and permissions still apply. A Power BI report is not required.");
    note(s, "These are capacity-backed non-Power BI capabilities, not a promise that every personal-workspace creation surface has been validated. Verify the actual destination and intended participant identity before delivery. Notebook authoring/charts, lakehouses/shortcuts, SQL endpoint reads and Data Agents do not inherently require Pro or PPU. Notebook Copilot and Data Agents need supported paid capacity, enabled AI settings and applicable source access. F2 is a feature minimum, not a 175-person concurrency recommendation. Model/report authoring is optional for Open Hack and has separate personal-versus-collaborative licensing rules. Do not require a report, model or paid trial to finish a challenge.",
      ["Use the smallest available toolset.", "No paid Power BI authoring is required for these choices."], "08_open_hack_challenges", [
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
    text(s, "For example: try a question it can answer and one its sources cannot support.", 0.6, 5.37, 12.13, 0.55, 21, C.navy, { bold: true });
    statement(s, "No semantic model is required for this option. Check calculations instead of trusting fluent answers.");
    note(s, "This is an Open Hack option, not a silent replacement for the model-backed guided Lab 4. A lakehouse source uses selected tables and generated SQL, not DAX measures inherited from a separate model. Add only approved sources; select the necessary tables and give instructions about grain, date filters, unknowns and evidence limits. Use source-backed aggregate checks and inspect generated queries when available. Model-backed agents are also possible when model access is verified, but are not mandatory. Paid supported capacity and AI/source permissions remain required. Do not claim personal-workspace authoring has passed until the Free-only test completes. Keep the agent as a draft.",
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
    note(s, "Roles are suggestions, not fixed team assignments. Personal workspaces are not shared team workspaces; do not promise teammates can open or edit another participant's items. Discuss, pair and use approved screen-sharing while each person retains their own sign-in. Respect source and item permissions; do not share passwords or broaden shared-source roles as a collaboration workaround. A team can demonstrate one useful result without four artifacts or a licensed Power BI author.",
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
    statement(s, "Separate what works now from what you propose next.");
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
    statement(s, "No deployment, live Fabric connection, or source-data transfer is required or authorized by this exercise.", 6.15, C.goldLt, C.gold);
    note(s, "This is a proposed interface exercise, not a diagram of a deployed Foundry-to-Fabric connection. Complete the core solution first. The shared project is mfproj-amc-fabric-lab-use2 in East US 2; direct access is coach-approved and not implied by resource-group Reader. Use fabricated requests/responses only; a Markdown contract is a complete stretch result. Do not deploy a model, connect tools to Fabric, send source data or create new credentials. Any future integration requires a separate authorization, data-classification, service-coverage, residency, logging, egress and cost review. Global Standard does not imply East US 2-only processing.",
      ["Designing a safe interface is useful without deploying it.", "Optional access is not a core prerequisite."], "10_foundry_stretch");
  }
  {
    const s = slide("Build something you can explain.", "Choose your next direction", "07_open_hack_kickoff", true);
    const tools = [["notebook", "Notebook"], ["lakehouse", "Lakehouse"], ["agent", "Data Agent"], ["graph", "Graph"]];
    tools.forEach(([key, label], i) => {
      const x = 0.9 + i * 3.14;
      rect(s, x, 2.3, 2.1, 1.65, C.white);
      image(s, key, x + 0.5, 2.6, 1.05);
      text(s, label, x, 4.06, 2.1, 0.35, 18, C.white, { align: "center" });
    });
    text(s, "Your idea. The tools you need.\nA result and an honest limitation.", 0.6, 4.55, 12.13, 1.18, 32, C.white, { fontFace: F.head, align: "center" });
    text(s, "Open the learning hub and choose your next step", 0.9, 6.25, 11.5, 0.45, 20, "B8DFEE", { align: "center", hyperlink: { url: HUB } });
    note(s, "Close with the learning goal rather than a product pitch. Direct participants to the released Open Hack kickoff and idea/tool page. The icons represent optional capabilities, not a required artifact count. Remind them to ask coaches for approved access and keep shared sources unchanged. Do not promise operational deployment or clinical effectiveness from a workshop prototype.",
      ["A trustworthy small solution is a successful result.", "Choose your own next question and tools."], "07_open_hack_kickoff");
  }
  await pptx.writeFile({ fileName: OUT });
  console.log(`Created ${count} slides: ${OUT}`);
  titles.forEach((title, i) => console.log(`${String(i + 1).padStart(2, "0")} ${title.replace(/\n/g, " ")}`));
}
build().catch((error) => { console.error(error); process.exitCode = 1; });
