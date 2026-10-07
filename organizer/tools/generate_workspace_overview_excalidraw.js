const fs = require("fs");
const path = require("path");

const elements = [];
let seed = 1000;

const colors = {
  ink: "#183153",
  gray: "#5B677A",
  line: "#93A4B8",
  paper: "#F8FAFC",
  white: "#FFFFFF",
  bronze: "#C97A40",
  bronzeLight: "#FFF0E5",
  silver: "#7A8797",
  silverLight: "#EEF2F6",
  gold: "#D6A51D",
  goldLight: "#FFF7D6",
  purple: "#7656A8",
  purpleLight: "#F2ECFA",
  teal: "#168C84",
  tealLight: "#E4F7F4",
  blue: "#2878B5",
  blueLight: "#E8F3FB",
  green: "#3C8A5B",
  greenLight: "#EAF6EE",
  red: "#B84343",
  redLight: "#FDEDED",
};

function base(id, type, x, y, width, height, strokeColor, backgroundColor) {
  return {
    id,
    type,
    x,
    y,
    width,
    height,
    angle: 0,
    strokeColor,
    backgroundColor,
    fillStyle: "solid",
    strokeWidth: 2,
    strokeStyle: "solid",
    roughness: 1,
    opacity: 100,
    groupIds: [],
    frameId: null,
    index: `a${String(elements.length).padStart(3, "0")}`,
    roundness: type === "rectangle" ? { type: 3 } : null,
    seed: seed++,
    version: 1,
    versionNonce: seed * 17,
    isDeleted: false,
    boundElements: [],
    updated: 1,
    link: null,
    locked: false,
  };
}

function rect(id, x, y, width, height, fill, stroke, strokeWidth = 2) {
  const element = base(id, "rectangle", x, y, width, height, stroke, fill);
  element.strokeWidth = strokeWidth;
  elements.push(element);
  return element;
}

function ellipse(id, x, y, width, height, fill, stroke) {
  const element = base(id, "ellipse", x, y, width, height, stroke, fill);
  elements.push(element);
  return element;
}

function text(id, value, x, y, width, height, size = 24, color = colors.ink, align = "left", weight = "normal") {
  const element = base(id, "text", x, y, width, height, color, "transparent");
  element.strokeWidth = 1;
  element.fontSize = size;
  element.fontFamily = 5;
  element.text = value;
  element.originalText = value;
  element.textAlign = align;
  element.verticalAlign = "middle";
  element.containerId = null;
  element.autoResize = false;
  element.lineHeight = 1.25;
  element.fontWeight = weight;
  elements.push(element);
  return element;
}

function arrow(id, x1, y1, x2, y2, color = colors.line, label = null, dashed = false) {
  const element = base(id, "arrow", x1, y1, Math.abs(x2 - x1), Math.abs(y2 - y1), color, "transparent");
  element.points = [[0, 0], [x2 - x1, y2 - y1]];
  element.lastCommittedPoint = null;
  element.startBinding = null;
  element.endBinding = null;
  element.startArrowhead = null;
  element.endArrowhead = "arrow";
  element.elbowed = false;
  element.strokeStyle = dashed ? "dashed" : "solid";
  element.strokeWidth = 3;
  elements.push(element);
  if (label) {
    const midX = (x1 + x2) / 2 - 85;
    const midY = (y1 + y2) / 2 - 30;
    rect(`${id}-label-bg`, midX, midY, 170, 34, colors.white, colors.white, 1);
    text(`${id}-label`, label, midX + 5, midY + 4, 160, 26, 17, color, "center");
  }
  return element;
}

function pill(id, value, x, y, width, fill, stroke = fill, color = colors.white) {
  rect(`${id}-shape`, x, y, width, 38, fill, stroke, 1);
  text(`${id}-text`, value, x + 8, y + 5, width - 16, 28, 17, color, "center");
}

function itemCard(id, title, subtitle, x, y, width, height, fill, stroke, iconText) {
  rect(`${id}-card`, x, y, width, height, fill, stroke, 2);
  ellipse(`${id}-icon`, x + 18, y + 18, 42, 42, stroke, stroke);
  text(`${id}-icon-text`, iconText, x + 18, y + 24, 42, 26, 17, colors.white, "center");
  text(`${id}-title`, title, x + 74, y + 14, width - 90, 32, 21, colors.ink);
  text(`${id}-subtitle`, subtitle, x + 74, y + 48, width - 90, height - 58, 16, colors.gray);
}

function workspaceFrame(id, number, title, subtitle, x, y, width, height, fill, stroke) {
  rect(`${id}-frame`, x, y, width, height, fill, stroke, 4);
  ellipse(`${id}-number`, x + 24, y + 22, 50, 50, stroke, stroke);
  text(`${id}-number-text`, String(number), x + 24, y + 31, 50, 28, 20, colors.white, "center");
  text(`${id}-title`, title, x + 92, y + 18, width - 116, 36, 27, colors.ink);
  text(`${id}-subtitle`, subtitle, x + 92, y + 55, width - 116, 30, 17, colors.gray);
}

// Canvas title and premise.
text("title", "AMC Data Engineeringathon — Workspace Architecture", 80, 45, 1660, 54, 38, colors.ink);
text(
  "subtitle",
  "Governed shared platform → team-owned innovation → Day 2 executive integration",
  80,
  105,
  1500,
  34,
  21,
  colors.gray
);
pill("legend-governed", "GOVERNED / READ-ONLY TO TEAMS", 1385, 55, 335, colors.purple);
pill("legend-team", "TEAM-OWNED / WRITABLE", 1385, 103, 335, colors.teal);

// Inputs.
text("sources-title", "SOURCE DATA", 55, 230, 245, 34, 20, colors.gray, "center");
itemCard("source-synthea", "Synthea", "Synthetic clinical and patient events", 45, 285, 265, 105, colors.blueLight, colors.blue, "S");
itemCard("source-cms", "CMS", "Public hospital quality and Stars context", 45, 410, 265, 105, colors.goldLight, colors.gold, "C");
itemCard("source-reference", "Reference", "Provider, organization, FHIR, supplemental", 45, 535, 265, 105, colors.silverLight, colors.silver, "R");

// Workspace 1.
workspaceFrame(
  "data-workspace",
  1,
  "AMC Data Engineering",
  "Shared Data Engineering Workspace",
  370,
  195,
  520,
  790,
  "#FBF7F2",
  colors.bronze
);
pill("data-role", "Platform owners write • Teams read approved Gold", 448, 292, 370, colors.bronze);
itemCard("variable-library", "MultiAMC_Config", "Variable Library • FauxUni + Established Corp", 420, 355, 420, 88, colors.white, colors.bronze, "V");
itemCard("bronze-lakehouse", "BronzeLakehouse", "Raw Synthea, CMS, reference, FHIR, supplemental files", 420, 465, 420, 100, colors.bronzeLight, colors.bronze, "B");
itemCard("silver-lakehouse", "SilverLakehouse", "Schema lakehouse • synthea • cms • reference • synthetic", 420, 590, 420, 100, colors.silverLight, colors.silver, "S");
itemCard("gold-lakehouse", "GoldLakehouse", "Schema lakehouse • conformed • quality • benchmark • scorecard", 420, 715, 420, 112, colors.goldLight, colors.gold, "G");
rect("notebooks-box", 420, 850, 420, 92, colors.white, colors.bronze, 2);
text("notebooks-title", "Notebooks 01–05", 440, 862, 180, 28, 20, colors.ink);
text("notebooks-text", "Generate • ingest • transform • build dimensional model • validate", 440, 895, 375, 36, 16, colors.gray);

// Internal medallion arrows.
arrow("bronze-to-silver", 630, 565, 630, 590, colors.silver);
arrow("silver-to-gold", 630, 690, 630, 715, colors.gold);

// Workspace 2.
workspaceFrame(
  "modeling-workspace",
  2,
  "AMC Modeling",
  "Shared Modeling + Fabric IQ Workspace",
  970,
  195,
  510,
  790,
  colors.purpleLight,
  colors.purple
);
pill("modeling-role", "Platform owners write • Teams receive Build / Read", 1042, 292, 365, colors.purple);
itemCard(
  "foundation-model",
  "Multi-AMC Shared Foundation",
  "Direct Lake • conformed dimensions • six domain facts • foundational measures",
  1020,
  370,
  410,
  120,
  colors.white,
  colors.purple,
  "M"
);
itemCard(
  "cms-model",
  "Multi-AMC CMS Stars Reference",
  "CMS catalog • results • benchmarks • published ratings • demo scores",
  1020,
  520,
  410,
  120,
  colors.white,
  colors.gold,
  "★"
);
itemCard(
  "shared-ontology",
  "MultiAMC_Shared_Ontology",
  "16 entities • 33 relationships • one connected healthcare quality graph",
  1020,
  670,
  410,
  120,
  colors.white,
  colors.teal,
  "O"
);
rect("model-contract", 1020, 820, 410, 122, colors.white, colors.purple, 2);
text("model-contract-title", "Shared contract", 1040, 832, 180, 28, 20, colors.ink);
text(
  "model-contract-text",
  "Keys • grains • provenance • CMS terminology • synthetic-data disclosures",
  1040,
  870,
  365,
  52,
  16,
  colors.gray
);

// Workspace 3.
workspaceFrame(
  "team-workspace",
  3,
  "Team Workspace",
  "One per domain • Readmissions • Mortality • PX • Safety • Prevention • Access",
  1560,
  195,
  590,
  790,
  colors.tealLight,
  colors.teal
);
pill("team-role", "Team members: Contributor", 1732, 292, 245, colors.teal);
itemCard("team-notebook", "Notebooks + ML", "Domain analysis • features • experiments • evaluation", 1608, 370, 235, 120, colors.white, colors.blue, "N");
itemCard("team-model", "Semantic Model", "Team-owned Direct Lake model or extension • DAX • TMDL", 1865, 370, 235, 120, colors.white, colors.purple, "M");
itemCard("team-report", "Reports", "Thin reports • domain insights • drill-through evidence", 1608, 520, 235, 120, colors.white, colors.gold, "R");
itemCard("team-ontology", "Ontology Extension", "Domain concepts and meaningful event relationships", 1865, 520, 235, 120, colors.white, colors.teal, "O");
itemCard("team-agent", "Agents + AI", "Data agents • investigation copilots • reusable capability", 1608, 670, 235, 120, colors.white, colors.green, "A");
itemCard("team-other", "Other Fabric Items", "Pipelines • Activator • functions • workflows as needed", 1865, 670, 235, 120, colors.white, colors.silver, "+");
rect("handoff-box", 1608, 820, 492, 122, colors.white, colors.teal, 2);
text("handoff-title", "Day 2 handoff contract", 1628, 832, 240, 28, 20, colors.ink);
text(
  "handoff-text",
  "User + problem • reusable artifact • reviewed findings • provenance • limitations • integration instructions",
  1628,
  870,
  445,
  52,
  16,
  colors.gray
);

// Cross-workspace flows.
arrow("sources-to-data", 310, 465, 370, 465, colors.blue, "INGEST");
arrow("gold-to-models", 890, 760, 970, 515, colors.gold, "DIRECT LAKE");
arrow("gold-to-team", 890, 805, 1560, 755, colors.gold, "READ APPROVED GOLD", true);
arrow("models-to-team", 1480, 500, 1560, 500, colors.purple, "BUILD / READ");
arrow("ontology-to-team", 1480, 730, 1560, 640, colors.teal, "READ + EXTEND");

// Authoring cockpit callout.
rect("cockpit", 1580, 1050, 550, 135, colors.blueLight, colors.blue, 3);
text("cockpit-title", "Optional Codespaces / VS Code Cockpit", 1605, 1065, 500, 32, 23, colors.ink);
text(
  "cockpit-text",
  "GitHub Copilot • Fabric Explorer • Fabric MCP • TMDL • Power BI Modeling MCP\nAuthors supported definitions; Fabric remains the runtime and visual editor.",
  1605,
  1104,
  500,
  62,
  16,
  colors.gray
);
arrow("cockpit-to-team", 1855, 1050, 1855, 985, colors.blue, "AUTHOR", true);

// Day 2 integration callout.
rect("command-center", 970, 1050, 510, 135, colors.goldLight, colors.gold, 3);
text("command-center-title", "Day 2: Star Rating Command Center", 995, 1065, 460, 32, 23, colors.ink);
text(
  "command-center-text",
  "Integrates reviewed team capabilities with shared models and ontology.\nDecision support only — not an official CMS rating calculator.",
  995,
  1104,
  460,
  62,
  16,
  colors.gray
);
arrow("team-to-command-center", 1725, 985, 1450, 1050, colors.teal, "PUBLISH REVIEWED OUTPUTS");
arrow("models-to-command-center", 1230, 985, 1230, 1050, colors.purple, "SHARED CONTEXT");

// Guardrails.
rect("guardrails", 370, 1050, 520, 135, colors.redLight, colors.red, 3);
text("guardrails-title", "Non-negotiable guardrails", 395, 1065, 470, 32, 23, colors.red);
text(
  "guardrails-text",
  "RBAC is the security boundary • teams do not modify shared workspaces\nSynthetic patient events ≠ real CMS facility performance",
  395,
  1104,
  470,
  62,
  16,
  colors.gray
);

// Footer.
text(
  "footer",
  "Three primary workspace roles: shared data engineering • shared modeling • team innovation",
  530,
  1230,
  1440,
  36,
  20,
  colors.ink,
  "center"
);

const diagram = {
  type: "excalidraw",
  version: 2,
  source: "https://excalidraw.com",
  elements,
  appState: {
    gridSize: 20,
    gridStep: 5,
    gridModeEnabled: false,
    viewBackgroundColor: colors.paper,
    currentItemFontFamily: 5,
    currentItemStrokeColor: colors.ink,
    currentItemBackgroundColor: "transparent",
  },
  files: {},
};

const output = path.resolve(__dirname, "..", "Multi-AMC_Workspace_Overview.excalidraw");
fs.writeFileSync(output, `${JSON.stringify(diagram, null, 2)}\n`, "utf8");
console.log(`Wrote ${output} with ${elements.length} elements.`);
