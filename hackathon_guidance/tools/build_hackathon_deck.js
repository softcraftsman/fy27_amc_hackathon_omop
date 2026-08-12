const pptxgen = require("pptxgenjs");
const path = require("path");

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "Multi-AMC Hackathon";
pptx.company = "Multi-AMC";
pptx.subject = "Shared Microsoft Fabric environment and healthcare quality challenges";
pptx.title = "Multi-AMC Data & AI Hackathon";
pptx.lang = "en-US";
pptx.theme = {
  headFontFace: "Trebuchet MS",
  bodyFontFace: "Aptos",
  lang: "en-US",
};
pptx.defineLayout({ name: "WIDE", width: 13.333, height: 7.5 });
pptx.layout = "WIDE";

const OUT = path.resolve(
  __dirname,
  "..",
  "Multi-AMC_Data_AI_Hackathon_Environment_and_Challenges.pptx"
);

const C = {
  ink: "102A43",
  navy: "16324F",
  teal: "00A6A6",
  aqua: "73D2DE",
  mint: "B8E3D5",
  coral: "F26B5B",
  gold: "F2C14E",
  green: "55A868",
  violet: "7B61A8",
  blue: "3A7CA5",
  cream: "F7F4ED",
  paper: "FCFBF8",
  white: "FFFFFF",
  mist: "E8EFF4",
  slate: "627D98",
  gray: "D9E2EC",
  darkGray: "334E68",
  red: "C53D3D",
};

const domainColors = {
  "Readmissions": C.coral,
  "Mortality": C.violet,
  "Patient Experience": C.teal,
  "Safety": C.red,
  "Preventive Care": C.green,
  "Access & Effectiveness": C.blue,
};

const makeShadow = () => ({
  type: "outer",
  color: "102A43",
  blur: 5,
  offset: 2,
  angle: 135,
  opacity: 0.13,
});

function addSlideNumber(slide, number, dark = false) {
  slide.addText(String(number).padStart(2, "0"), {
    x: 12.48, y: 7.08, w: 0.38, h: 0.18,
    margin: 0, fontFace: "Aptos", fontSize: 9,
    color: dark ? C.mint : C.slate, align: "right",
  });
}

function addFooter(slide, number, source = "Multi-AMC hackathon guidance", dark = false) {
  slide.addText(source, {
    x: 0.55, y: 7.08, w: 5.6, h: 0.18,
    margin: 0, fontFace: "Aptos", fontSize: 9,
    color: dark ? C.mint : C.slate,
  });
  addSlideNumber(slide, number, dark);
}

function addPulse(slide, dark = false) {
  const colors = dark ? [C.aqua, C.teal, C.gold] : [C.teal, C.coral, C.gold];
  [0, 1, 2].forEach((i) => {
    slide.addShape(pptx.ShapeType.ellipse, {
      x: 11.78 + i * 0.28,
      y: 0.38 + (i % 2) * 0.09,
      w: 0.15 + i * 0.035,
      h: 0.15 + i * 0.035,
      fill: { color: colors[i], transparency: i === 1 ? 12 : 0 },
      line: { color: colors[i], transparency: 100 },
    });
  });
}

function addTitle(slide, title, kicker, number, dark = false) {
  if (kicker) {
    slide.addText(kicker.toUpperCase(), {
      x: 0.6, y: 0.34, w: 7.4, h: 0.22,
      margin: 0, fontFace: "Aptos", fontSize: 11, bold: true,
      charSpacing: 1.8, color: dark ? C.aqua : C.teal,
    });
  }
  slide.addText(title, {
    x: 0.6, y: 0.67, w: 11.7, h: 0.64,
    margin: 0, fontFace: "Trebuchet MS", fontSize: 29, bold: true,
    color: dark ? C.white : C.ink, fit: "shrink",
  });
  addPulse(slide, dark);
  addFooter(slide, number, "Multi-AMC hackathon guidance", dark);
}

function addCard(slide, x, y, w, h, title, body, accent, options = {}) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x, y, w, h,
    rectRadius: 0.08,
    fill: { color: options.fill || C.white },
    line: { color: options.line || C.gray, width: 0.8 },
    shadow: options.shadow === false ? undefined : makeShadow(),
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: x + 0.25, y: y + 0.25, w: 0.38, h: 0.38,
    fill: { color: accent }, line: { color: accent, transparency: 100 },
  });
  slide.addText(options.icon || "", {
    x: x + 0.25, y: y + 0.25, w: 0.38, h: 0.38,
    margin: 0, align: "center", valign: "mid",
    fontFace: "Trebuchet MS", fontSize: 14, bold: true, color: C.white,
  });
  slide.addText(title, {
    x: x + 0.77, y: y + 0.22, w: w - 1.02, h: 0.42,
    margin: 0, fontFace: "Trebuchet MS", fontSize: options.titleSize || 16,
    bold: true, color: options.titleColor || C.ink, fit: "shrink",
  });
  slide.addText(body, {
    x: x + 0.25, y: y + 0.78, w: w - 0.5, h: h - 1.02,
    margin: 0, fontFace: "Aptos", fontSize: options.bodySize || 12.5,
    color: options.bodyColor || C.darkGray, breakLine: false,
    valign: "top", fit: "shrink",
  });
}

function addStat(slide, x, y, w, value, label, color) {
  slide.addText(value, {
    x, y, w, h: 0.65, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 31, bold: true,
    color, align: "center", fit: "shrink",
  });
  slide.addText(label, {
    x, y: y + 0.7, w, h: 0.45, margin: 0,
    fontFace: "Aptos", fontSize: 11.5, color: C.darkGray,
    align: "center", fit: "shrink",
  });
}

function addPill(slide, x, y, w, text, fill, color = C.white) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x, y, w, h: 0.34, rectRadius: 0.08,
    fill: { color: fill }, line: { color: fill, transparency: 100 },
  });
  slide.addText(text, {
    x: x + 0.08, y: y + 0.055, w: w - 0.16, h: 0.19,
    margin: 0, fontFace: "Aptos", fontSize: 9.5, bold: true,
    color, align: "center", fit: "shrink",
  });
}

function addArrow(slide, x1, y1, x2, y2, color = C.slate, width = 2) {
  const leftToRight = x2 >= x1;
  slide.addShape(pptx.ShapeType.line, {
    x: Math.min(x1, x2), y: Math.min(y1, y2),
    w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipV: (x2 - x1) * (y2 - y1) < 0,
    line: {
      color, width,
      beginArrowType: leftToRight ? "none" : "triangle",
      endArrowType: leftToRight ? "triangle" : "none",
    },
  });
}

function addNotes(slide, text) {
  slide.addNotes(text);
}

// 1 — Title
{
  const slide = pptx.addSlide();
  slide.background = { color: C.ink };
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 8.4, y: -1.3, w: 6.2, h: 6.2,
    rotate: 15, fill: { color: C.teal, transparency: 62 },
    line: { color: C.teal, transparency: 100 },
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 9.42, y: 1.0, w: 2.55, h: 2.55,
    fill: { color: C.coral }, line: { color: C.coral, transparency: 100 },
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 10.0, y: 1.58, w: 1.4, h: 1.4,
    fill: { color: C.gold }, line: { color: C.gold, transparency: 100 },
  });
  slide.addText("MULTI-AMC", {
    x: 0.7, y: 0.66, w: 4.5, h: 0.3, margin: 0,
    fontFace: "Aptos", fontSize: 15, bold: true, charSpacing: 3.2, color: C.aqua,
  });
  slide.addText("Data & AI\nHackathon", {
    x: 0.7, y: 1.35, w: 7.4, h: 2.0, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 43, bold: true,
    color: C.white, breakLine: false, fit: "shrink",
  });
  slide.addText("A shared Fabric foundation. Six healthcare quality challenges. One executive story.", {
    x: 0.72, y: 3.62, w: 7.2, h: 0.72, margin: 0,
    fontFace: "Aptos", fontSize: 19, color: C.mint, fit: "shrink",
  });
  addPill(slide, 0.72, 4.73, 1.75, "TRUSTED DATA", C.teal);
  addPill(slide, 2.67, 4.73, 1.75, "FABRIC IQ", C.violet);
  addPill(slide, 4.62, 4.73, 1.75, "TEAM INNOVATION", C.coral);
  slide.addText("Environment & challenge introduction", {
    x: 0.72, y: 6.52, w: 5.5, h: 0.26, margin: 0,
    fontFace: "Aptos", fontSize: 12, color: C.aqua,
  });
  addSlideNumber(slide, 1, true);
  addNotes(slide, "Welcome participants. Frame the event as a progression from governed data to team innovation to an integrated executive experience.");
}

// 2 — Promise
{
  const slide = pptx.addSlide();
  slide.background = { color: C.paper };
  addTitle(slide, "The platform is ready. The innovation is yours.", "Hackathon promise", 2);
  addCard(slide, 0.72, 1.68, 3.75, 3.7, "Start from trust", "A populated medallion architecture, common dimensions, six domain facts, authoritative CMS benchmarks, and working Direct Lake models.", C.teal, { icon: "1", titleSize: 19, bodySize: 15 });
  addCard(slide, 4.8, 1.68, 3.75, 3.7, "Learn by building", "Create Fabric items in your team workspace: models, reports, notebooks, ontology extensions, agents, workflows, or real-time experiences.", C.coral, { icon: "2", titleSize: 19, bodySize: 15 });
  addCard(slide, 8.88, 1.68, 3.75, 3.7, "Integrate the story", "Publish reusable outputs so Day 2 can connect every domain into a Star Rating Command Center and executive agent.", C.violet, { icon: "3", titleSize: 19, bodySize: 15 });
  slide.addText("Common definitions create consistency. Team-owned experiences create the learning.", {
    x: 1.1, y: 5.88, w: 11.15, h: 0.5, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 18, bold: true, color: C.ink, align: "center", fit: "shrink",
  });
  addNotes(slide, "Set expectations: teams are not being handed finished domain solutions. They are receiving a reliable platform that lets them spend time learning and innovating.");
}

// 3 — Environment
{
  const slide = pptx.addSlide();
  slide.background = { color: C.cream };
  addTitle(slide, "Four workspace roles, one connected environment", "Environment", 3);
  const boxes = [
    { x: 0.72, title: "Data Engineering", sub: "Multi-AMC Hack", color: C.teal, body: "Bronze · Silver · Gold\nNotebooks · validation" },
    { x: 3.82, title: "Shared Modeling", sub: "Multi-AMC Hack Modeling", color: C.violet, body: "2 semantic models\nFabric IQ ontology" },
    { x: 6.92, title: "Domain Teams", sub: "Six team workspaces", color: C.coral, body: "Team-owned Fabric items\nExperiments · experiences" },
    { x: 10.02, title: "Executive Integration", sub: "Day 2 workspace", color: C.gold, body: "Command center\nCross-domain agent" },
  ];
  boxes.forEach((b, i) => {
    slide.addShape(pptx.ShapeType.roundRect, {
      x: b.x, y: 2.05, w: 2.55, h: 2.75, rectRadius: 0.08,
      fill: { color: C.white }, line: { color: b.color, width: 2 }, shadow: makeShadow(),
    });
    slide.addShape(pptx.ShapeType.ellipse, {
      x: b.x + 0.83, y: 1.52, w: 0.88, h: 0.88,
      fill: { color: b.color }, line: { color: C.white, width: 2 },
    });
    slide.addText(String(i + 1), {
      x: b.x + 0.83, y: 1.69, w: 0.88, h: 0.32, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 20, bold: true, color: C.white, align: "center",
    });
    slide.addText(b.title, {
      x: b.x + 0.2, y: 2.45, w: 2.15, h: 0.43, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 17, bold: true, color: C.ink, align: "center",
    });
    slide.addText(b.sub, {
      x: b.x + 0.2, y: 3.0, w: 2.15, h: 0.4, margin: 0,
      fontFace: "Aptos", fontSize: 11.5, bold: true, color: b.color, align: "center", fit: "shrink",
    });
    slide.addText(b.body, {
      x: b.x + 0.25, y: 3.58, w: 2.05, h: 0.76, margin: 0,
      fontFace: "Aptos", fontSize: 13, color: C.darkGray, align: "center", fit: "shrink",
    });
    if (i < boxes.length - 1) addArrow(slide, b.x + 2.62, 3.2, b.x + 3.03, 3.2, C.slate, 2.2);
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 1.65, y: 5.45, w: 10.05, h: 0.72, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.ink, transparency: 100 },
  });
  slide.addText("Git connects the build. OneLake connects the data. Shared semantics connect the meaning.", {
    x: 1.95, y: 5.67, w: 9.45, h: 0.25, margin: 0,
    fontFace: "Aptos", fontSize: 15, bold: true, color: C.white, align: "center",
  });
  addNotes(slide, "Explain that the workspace split is intentional: platform artifacts are governed centrally while teams have freedom in isolated workspaces.");
}

// 4 — Medallion
{
  const slide = pptx.addSlide();
  slide.background = { color: C.paper };
  addTitle(slide, "From source evidence to decision-ready context", "Architecture", 4);
  const layers = [
    { x: 0.7, w: 2.38, name: "SOURCES", color: C.slate, items: "Synthea\nCMS public data\nFHIR & references" },
    { x: 3.45, w: 2.38, name: "BRONZE", color: "A66A3F", items: "Raw source files\nRelease metadata\nReproducible landing" },
    { x: 6.2, w: 2.38, name: "SILVER", color: "7A8B99", items: "Source-separated schemas\nTyped clinical data\nReference mappings" },
    { x: 8.95, w: 2.38, name: "GOLD", color: C.gold, items: "Conformed dimensions\nDomain facts\nBenchmarks & scorecard" },
  ];
  layers.forEach((l, i) => {
    slide.addShape(pptx.ShapeType.roundRect, {
      x: l.x, y: 1.75, w: l.w, h: 3.5, rectRadius: 0.08,
      fill: { color: C.white }, line: { color: l.color, width: 2 }, shadow: makeShadow(),
    });
    slide.addShape(pptx.ShapeType.rect, {
      x: l.x, y: 1.75, w: l.w, h: 0.62,
      fill: { color: l.color }, line: { color: l.color, transparency: 100 },
    });
    slide.addText(l.name, {
      x: l.x + 0.15, y: 1.94, w: l.w - 0.3, h: 0.22, margin: 0,
      fontFace: "Aptos", fontSize: 13, bold: true, color: C.white, charSpacing: 1.4, align: "center",
    });
    slide.addText(l.items, {
      x: l.x + 0.28, y: 2.78, w: l.w - 0.56, h: 1.5, margin: 0,
      fontFace: "Aptos", fontSize: 14.5, color: C.darkGray, align: "center", breakLine: false, fit: "shrink",
    });
    slide.addText(String(i + 1), {
      x: l.x + 0.8, y: 4.45, w: 0.78, h: 0.46, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 22, bold: true, color: l.color, align: "center",
    });
    if (i < layers.length - 1) addArrow(slide, l.x + l.w + 0.08, 3.48, l.x + l.w + 0.35, 3.48, C.teal, 2.5);
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 11.48, y: 2.07, w: 1.12, h: 2.85, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.ink, transparency: 100 },
  });
  slide.addText("DIRECT\nLAKE", {
    x: 11.61, y: 2.72, w: 0.86, h: 0.86, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 12.5, bold: true, color: C.aqua, align: "center", fit: "shrink",
  });
  slide.addText("No duplicate data import", {
    x: 11.59, y: 3.92, w: 0.9, h: 0.58, margin: 0,
    fontFace: "Aptos", fontSize: 9.2, color: C.white, align: "center", fit: "shrink",
  });
  slide.addText("Schema-enabled lakehouses preserve source separation and business-ready Gold contracts.", {
    x: 1.5, y: 5.8, w: 10.3, h: 0.42, margin: 0,
    fontFace: "Aptos", fontSize: 16, bold: true, color: C.ink, align: "center",
  });
  addNotes(slide, "Walk left to right. Bronze retains evidence; Silver separates and types sources; Gold is the analysis contract; Direct Lake exposes Gold without duplicating data.");
}

// 5 — Shared platform
{
  const slide = pptx.addSlide();
  slide.background = { color: C.cream };
  addTitle(slide, "The shared platform gives every team the same truth", "Modeling foundation", 5);
  addCard(slide, 0.72, 1.62, 3.75, 3.78, "Shared Foundation", "Nine conformed dimensions\nSix domain facts\nCMS results & benchmarks\nFoundational measures\nBusiness-friendly relationships", C.teal, { icon: "F", titleSize: 20, bodySize: 15 });
  addCard(slide, 4.8, 1.62, 3.75, 3.78, "CMS Stars Reference", "Published ratings\nMeasure directionality\nNational & state benchmarks\nExplicit demo labels\nReporting-period context", C.gold, { icon: "★", titleSize: 20, bodySize: 15 });
  addCard(slide, 8.88, 1.62, 3.75, 3.78, "Fabric IQ Ontology", "16 common entities\n33 connected relationships\nSix domain event types\nShared business vocabulary\nReady for team extensions", C.violet, { icon: "IQ", titleSize: 20, bodySize: 15 });
  addStat(slide, 1.45, 5.67, 2.0, "5,612", "synthetic patients", C.teal);
  addStat(slide, 4.15, 5.67, 2.0, "540", "matched facilities", C.coral);
  addStat(slide, 6.85, 5.67, 2.0, "804K+", "CMS result rows", "A66A00");
  addStat(slide, 9.55, 5.67, 2.0, "2", "Direct Lake models", C.violet);
  addNotes(slide, "These are live working assets, not diagrams only. Mention that the model queries have been exercised against Gold.");
}

// 6 — Split
{
  const slide = pptx.addSlide();
  slide.background = { color: C.paper };
  addTitle(slide, "Govern the foundation. Leave the discovery to teams.", "Operating model", 6);
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.72, y: 1.58, w: 5.75, h: 4.75, rectRadius: 0.08,
    fill: { color: "E5F7F6" }, line: { color: C.teal, width: 1.5 },
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 6.86, y: 1.58, w: 5.75, h: 4.75, rectRadius: 0.08,
    fill: { color: "FFF0ED" }, line: { color: C.coral, width: 1.5 },
  });
  slide.addText("SHARED & GOVERNED", {
    x: 1.05, y: 1.9, w: 4.6, h: 0.35, margin: 0,
    fontFace: "Aptos", fontSize: 14, bold: true, charSpacing: 1.4, color: C.teal,
  });
  slide.addText("TEAM-OWNED & EXPERIMENTAL", {
    x: 7.18, y: 1.9, w: 4.9, h: 0.35, margin: 0,
    fontFace: "Aptos", fontSize: 14, bold: true, charSpacing: 1.4, color: C.coral,
  });
  const left = [
    "Table grains, keys, and relationships",
    "Conformed dimensions",
    "Published CMS values",
    "Provenance and required labels",
    "Shared vocabulary and promotion rules",
  ];
  const right = [
    "Domain-specific measures and KPIs",
    "Driver and root-cause analysis",
    "Predictive and scenario models",
    "Reports, agents, workflows, and UX",
    "Ontology extensions and novel Fabric items",
  ];
  slide.addText(left.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < left.length - 1 } })), {
    x: 1.1, y: 2.62, w: 4.85, h: 2.8, margin: 0,
    fontFace: "Aptos", fontSize: 16, color: C.ink, paraSpaceAfterPt: 15, breakLine: false, fit: "shrink",
  });
  slide.addText(right.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < right.length - 1 } })), {
    x: 7.23, y: 2.62, w: 4.85, h: 2.8, margin: 0,
    fontFace: "Aptos", fontSize: 16, color: C.ink, paraSpaceAfterPt: 15, breakLine: false, fit: "shrink",
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 6.28, y: 3.35, w: 0.75, h: 0.75,
    fill: { color: C.ink }, line: { color: C.white, width: 2 },
  });
  slide.addText("+", {
    x: 6.28, y: 3.47, w: 0.75, h: 0.38, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 25, bold: true, color: C.white, align: "center",
  });
  addNotes(slide, "Emphasize the boundary. Teams can move fast because they do not need to renegotiate grains, keys, or CMS provenance.");
}

// 7 — Learning paths
{
  const slide = pptx.addSlide();
  slide.background = { color: C.ink };
  addTitle(slide, "Choose your learning path", "How teams start", 7, true);
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 0.8, y: 1.62, w: 5.7, h: 4.6, rectRadius: 0.08,
    fill: { color: C.white, transparency: 3 }, line: { color: C.aqua, width: 2 },
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 6.83, y: 1.62, w: 5.7, h: 4.6, rectRadius: 0.08,
    fill: { color: C.white, transparency: 3 }, line: { color: C.coral, width: 2 },
  });
  addPill(slide, 1.15, 1.98, 1.42, "STARTER PATH", C.teal);
  addPill(slide, 7.18, 1.98, 1.52, "ADVANCED PATH", C.coral);
  slide.addText("Build on the shared model", {
    x: 1.15, y: 2.57, w: 4.7, h: 0.55, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 24, bold: true, color: C.ink,
  });
  slide.addText("Build a domain model", {
    x: 7.18, y: 2.57, w: 4.7, h: 0.55, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 24, bold: true, color: C.ink,
  });
  slide.addText([
    { text: "Connect a thin report or Data Agent", options: { bullet: true, breakLine: true } },
    { text: "Focus on visualization, agents, Fabric IQ, or workflow skills", options: { bullet: true, breakLine: true } },
    { text: "Use governed measures immediately", options: { bullet: true } },
  ], {
    x: 1.15, y: 3.45, w: 4.7, h: 1.7, margin: 0,
    fontFace: "Aptos", fontSize: 15.5, color: C.darkGray, paraSpaceAfterPt: 12, fit: "shrink",
  });
  slide.addText([
    { text: "Create Direct Lake over your fact + shared dimensions", options: { bullet: true, breakLine: true } },
    { text: "Learn relationships, measures, metadata, and model design", options: { bullet: true, breakLine: true } },
    { text: "Preserve shared grains, keys, provenance, and CMS definitions", options: { bullet: true } },
  ], {
    x: 7.18, y: 3.45, w: 4.7, h: 1.7, margin: 0,
    fontFace: "Aptos", fontSize: 15.5, color: C.darkGray, paraSpaceAfterPt: 12, fit: "shrink",
  });
  slide.addText("Both paths are valid. Choose the one that maximizes your team's learning.", {
    x: 1.3, y: 6.55, w: 10.7, h: 0.32, margin: 0,
    fontFace: "Aptos", fontSize: 16, bold: true, color: C.mint, align: "center",
  });
  addNotes(slide, "Teams should select a path based on learning goals, not perceived prestige. A high-quality thin report and agent can be as valuable as a custom semantic model.");
}

// 8 — CMS Stars
{
  const slide = pptx.addSlide();
  slide.background = { color: C.cream };
  addTitle(slide, "CMS Stars provide the common executive context", "CMS methodology", 8);
  const weights = [
    ["Mortality", 22, C.violet],
    ["Safety of Care", 22, C.red],
    ["Readmission", 22, C.coral],
    ["Patient Experience", 22, C.teal],
    ["Timely & Effective Care", 12, C.blue],
  ];
  const centerX = 3.28;
  const centerY = 3.73;
  weights.forEach((w, i) => {
    const angle = (Math.PI * 2 * i) / weights.length - Math.PI / 2;
    const x = centerX + Math.cos(angle) * 1.45 - 0.62;
    const y = centerY + Math.sin(angle) * 1.45 - 0.62;
    slide.addShape(pptx.ShapeType.ellipse, {
      x, y, w: 1.24, h: 1.24,
      fill: { color: w[2] }, line: { color: C.white, width: 2 }, shadow: makeShadow(),
    });
    slide.addText(`${w[1]}%`, {
      x, y: y + 0.37, w: 1.24, h: 0.3, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 17, bold: true, color: C.white, align: "center",
    });
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: centerX - 0.82, y: centerY - 0.82, w: 1.64, h: 1.64,
    fill: { color: C.white }, line: { color: C.ink, width: 2 },
  });
  slide.addText("5", {
    x: 2.2, y: 2.62, w: 2.15, h: 0.82, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 40, bold: true, color: C.ink, align: "center",
  });
  slide.addText("measure groups", {
    x: 2.2, y: 3.48, w: 2.15, h: 0.32, margin: 0,
    fontFace: "Aptos", fontSize: 14, color: C.darkGray, align: "center",
  });
  weights.forEach((w, i) => {
    const y = 1.55 + i * 0.74;
    slide.addShape(pptx.ShapeType.ellipse, {
      x: 6.1, y: y + 0.06, w: 0.25, h: 0.25,
      fill: { color: w[2] }, line: { color: w[2], transparency: 100 },
    });
    slide.addText(w[0], {
      x: 6.48, y, w: 3.3, h: 0.36, margin: 0,
      fontFace: "Aptos", fontSize: 15, bold: true, color: C.ink,
    });
    slide.addText(`${w[1]}%`, {
      x: 10.2, y, w: 0.8, h: 0.36, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 18, bold: true, color: w[2], align: "right",
    });
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 6.1, y: 5.45, w: 6.1, h: 0.82, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.ink, transparency: 100 },
  });
  slide.addText("Standardize → group → weight → peer group → cluster → apply release rules", {
    x: 6.38, y: 5.7, w: 5.54, h: 0.28, margin: 0,
    fontFace: "Aptos", fontSize: 14.5, bold: true, color: C.white, align: "center", fit: "shrink",
  });
  slide.addText("April 2026 methodology overview", {
    x: 0.78, y: 6.34, w: 4.8, h: 0.25, margin: 0,
    fontFace: "Aptos", fontSize: 10.5, color: C.slate, italic: true,
  });
  addNotes(slide, "Explain the five official groups and weights. Preventive Care is a hackathon domain, not a sixth CMS Overall Star group. CMS methodology is release-specific.");
}

// 9 — Labels and provenance
{
  const slide = pptx.addSlide();
  slide.background = { color: C.paper };
  addTitle(slide, "Trust depends on saying exactly what the data is", "Guardrails", 9);
  const rows = [
    { y: 1.55, label: "Published Overall Star Rating", tag: "AUTHORITATIVE", color: C.teal, desc: "A rating published by CMS for a real facility." },
    { y: 2.72, label: "Demo Calculated Star Score", tag: "DEMONSTRATION", color: C.gold, desc: "A Multi-AMC score derived from available CMS results; not a CMS replica." },
    { y: 3.89, label: "Demo Scenario Score", tag: "ILLUSTRATIVE", color: C.coral, desc: "A learning scenario; not a forecast of an official rating change." },
  ];
  rows.forEach((r) => {
    slide.addShape(pptx.ShapeType.roundRect, {
      x: 0.75, y: r.y, w: 8.2, h: 0.88, rectRadius: 0.06,
      fill: { color: C.white }, line: { color: r.color, width: 1.4 }, shadow: makeShadow(),
    });
    addPill(slide, 1.03, r.y + 0.26, 1.45, r.tag, r.color, r.tag === "DEMONSTRATION" ? C.ink : C.white);
    slide.addText(r.label, {
      x: 2.78, y: r.y + 0.18, w: 3.4, h: 0.28, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 16.5, bold: true, color: C.ink, fit: "shrink",
    });
    slide.addText(r.desc, {
      x: 6.18, y: r.y + 0.13, w: 2.5, h: 0.5, margin: 0,
      fontFace: "Aptos", fontSize: 11.5, color: C.darkGray, fit: "shrink",
    });
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 9.42, y: 1.55, w: 3.15, h: 3.22, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.ink, transparency: 100 },
  });
  slide.addText("THE LINE WE\nDO NOT CROSS", {
    x: 9.82, y: 1.95, w: 2.35, h: 0.75, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 19, bold: true, color: C.aqua, align: "center",
  });
  slide.addText("Synthetic patient events must never be presented as the cause of a real facility's CMS performance.", {
    x: 9.85, y: 3.0, w: 2.28, h: 1.15, margin: 0,
    fontFace: "Aptos", fontSize: 15, color: C.white, align: "center", fit: "shrink",
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 1.3, y: 5.45, w: 10.7, h: 0.72, rectRadius: 0.08,
    fill: { color: "FFF0ED" }, line: { color: C.coral, width: 1 },
  });
  slide.addText("CMS aggregate results = authoritative public data   |   Synthea + supplemental events = synthetic", {
    x: 1.65, y: 5.69, w: 10.0, h: 0.24, margin: 0,
    fontFace: "Aptos", fontSize: 14.5, bold: true, color: C.ink, align: "center",
  });
  addNotes(slide, "Pause here. These labels are mandatory in reports and agents. The platform intentionally combines authoritative aggregate data with synthetic patient-level data, but it preserves provenance.");
}

// 10 — Challenge map
{
  const slide = pptx.addSlide();
  slide.background = { color: C.ink };
  addTitle(slide, "Six domains. Six ways to improve care.", "The challenges", 10, true);
  const domains = [
    ["Readmissions", "R", "Why are patients returning?", "quality.fact_readmission"],
    ["Mortality", "M", "Where is observed risk exceeding expectation?", "quality.fact_mortality"],
    ["Patient Experience", "PX", "What shapes the care experience?", "quality.fact_hcahps"],
    ["Safety", "S", "Which harm signals are emerging?", "quality.fact_patient_safety"],
    ["Preventive Care", "PC", "Who has an open care gap?", "quality.fact_preventive_care"],
    ["Access & Effectiveness", "A", "Where does care access break down?", "quality.fact_access_effectiveness"],
  ];
  domains.forEach((d, i) => {
    const col = i % 3;
    const row = Math.floor(i / 3);
    const x = 0.72 + col * 4.16;
    const y = 1.55 + row * 2.52;
    const color = domainColors[d[0]];
    slide.addShape(pptx.ShapeType.roundRect, {
      x, y, w: 3.78, h: 2.08, rectRadius: 0.08,
      fill: { color: C.white }, line: { color, width: 1.8 }, shadow: makeShadow(),
    });
    slide.addShape(pptx.ShapeType.ellipse, {
      x: x + 0.28, y: y + 0.3, w: 0.67, h: 0.67,
      fill: { color }, line: { color, transparency: 100 },
    });
    slide.addText(d[1], {
      x: x + 0.28, y: y + 0.47, w: 0.67, h: 0.25, margin: 0,
      fontFace: "Trebuchet MS", fontSize: d[1].length > 1 ? 12 : 16,
      bold: true, color: C.white, align: "center",
    });
    slide.addText(d[0], {
      x: x + 1.12, y: y + 0.28, w: 2.35, h: 0.4, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 17, bold: true, color: C.ink, fit: "shrink",
    });
    slide.addText(d[2], {
      x: x + 0.28, y: y + 1.02, w: 3.2, h: 0.45, margin: 0,
      fontFace: "Aptos", fontSize: 13.2, color: C.darkGray, fit: "shrink",
    });
    slide.addText(d[3], {
      x: x + 0.28, y: y + 1.7, w: 3.2, h: 0.2, margin: 0,
      fontFace: "Consolas", fontSize: 8.8, color,
    });
  });
  slide.addText("Each challenge is a starting point—not a prescribed solution.", {
    x: 1.25, y: 6.72, w: 10.8, h: 0.28, margin: 0,
    fontFace: "Aptos", fontSize: 15, bold: true, color: C.mint, align: "center",
  });
  addNotes(slide, "Introduce all six challenges at a high level. The next slides give each team its problem frame, source fact, and possible Fabric builds.");
}

function addChallengeSlide(number, domain, table, headline, questions, builds, caution) {
  const slide = pptx.addSlide();
  const color = domainColors[domain];
  slide.background = { color: C.paper };
  addTitle(slide, headline, `${domain} challenge`, number);
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 0.72, y: 1.62, w: 1.22, h: 1.22,
    fill: { color }, line: { color: C.white, width: 2 }, shadow: makeShadow(),
  });
  slide.addText(domain === "Patient Experience" ? "PX" : domain === "Preventive Care" ? "PC" : domain[0], {
    x: 0.72, y: 1.94, w: 1.22, h: 0.42, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 24, bold: true, color: C.white, align: "center",
  });
  addPill(slide, 2.15, 1.78, 2.8, table, color);
  slide.addText("Questions to investigate", {
    x: 0.75, y: 3.28, w: 4.7, h: 0.38, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 20, bold: true, color: C.ink,
  });
  slide.addText(questions.map((q, i) => ({ text: q, options: { bullet: true, breakLine: i < questions.length - 1 } })), {
    x: 0.82, y: 3.85, w: 4.82, h: 2.15, margin: 0,
    fontFace: "Aptos", fontSize: 15, color: C.darkGray, paraSpaceAfterPt: 12, fit: "shrink",
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 6.0, y: 1.56, w: 6.55, h: 4.75, rectRadius: 0.08,
    fill: { color: C.white }, line: { color, width: 1.6 }, shadow: makeShadow(),
  });
  slide.addText("Fabric build ideas", {
    x: 6.38, y: 1.95, w: 3.2, h: 0.38, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 20, bold: true, color,
  });
  builds.forEach((b, i) => {
    const y = 2.65 + i * (caution ? 0.58 : 0.66);
    slide.addShape(pptx.ShapeType.ellipse, {
      x: 6.4, y: y + 0.02, w: 0.38, h: 0.38,
      fill: { color }, line: { color, transparency: 100 },
    });
    slide.addText(String(i + 1), {
      x: 6.4, y: y + 0.1, w: 0.38, h: 0.18, margin: 0,
      fontFace: "Aptos", fontSize: 10.5, bold: true, color: C.white, align: "center",
    });
    slide.addText(b, {
      x: 6.95, y, w: 4.95, h: 0.4, margin: 0,
      fontFace: "Aptos", fontSize: 14.5, color: C.ink, fit: "shrink",
    });
  });
  if (caution) {
    slide.addShape(pptx.ShapeType.roundRect, {
      x: 6.38, y: 5.57, w: 5.78, h: 0.46, rectRadius: 0.06,
      fill: { color: "FFF0ED" }, line: { color: C.coral, width: 1 },
    });
    slide.addText(caution, {
      x: 6.62, y: 5.69, w: 5.3, h: 0.2, margin: 0,
      fontFace: "Aptos", fontSize: 9.8, bold: true, color: C.ink, align: "center", fit: "shrink",
    });
  }
  addNotes(slide, `Challenge introduction for ${domain}. Encourage the team to choose a focused question, build one trustworthy analytical view, then add an innovative Fabric capability.`);
}

addChallengeSlide(11, "Readmissions", "quality.fact_readmission", "Find the avoidable return journey", [
  "Which diagnoses, populations, and facilities drive readmissions?",
  "Where are post-discharge emergency visits increasing?",
  "Which cohorts show the greatest preventable-risk opportunity?",
], [
  "Domain semantic model + explicit readmission measures",
  "Driver-analysis report with facility and diagnosis drilldown",
  "Risk-cohort notebook or ML experiment",
  "Readmission Data Agent",
  "Intervention scenario or outreach workflow",
]);

addChallengeSlide(12, "Mortality", "quality.fact_mortality", "Explain observed risk—without overstating certainty", [
  "What drives observed-to-expected mortality?",
  "Which populations have elevated risk?",
  "How do sepsis and intensive-care indicators affect patterns?",
], [
  "Observed-to-expected semantic model",
  "Risk-segmentation report",
  "Explainable predictive experiment",
  "Mortality ontology extension",
  "Clinical-quality agent",
], "expected_mortality is a demo risk value—not a validated clinical methodology");

addChallengeSlide(13, "Patient Experience", "quality.fact_hcahps", "Turn patient voice into a care experience signal", [
  "Which experience dimensions are declining?",
  "What differs by facility or service line?",
  "What themes are present in synthetic comments?",
], [
  "HCAHPS semantic extension",
  "Experience trend and driver report",
  "Text-theme or sentiment notebook",
  "Patient-experience ontology",
  "Experience Data Agent",
]);

addChallengeSlide(14, "Safety", "quality.fact_patient_safety", "Detect emerging harm before it becomes a trend", [
  "Which event types and harm levels are emerging?",
  "Where are HAI, fall, pressure injury, or medication risks concentrated?",
  "Which signals should trigger investigation?",
], [
  "Safety-event model and report",
  "Anomaly-detection experiment",
  "Fabric Activator or event-driven demo",
  "Safety ontology extension",
  "Safety investigation agent",
]);

addChallengeSlide(15, "Preventive Care", "quality.fact_preventive_care", "Prioritize the next best outreach opportunity", [
  "Which populations have open care gaps?",
  "Which outreach cohorts should be prioritized?",
  "What factors are associated with lower completion?",
], [
  "Care-gap semantic model",
  "Outreach prioritization notebook",
  "Population-health report",
  "Preventive Care Agent",
  "Intervention workflow",
], "Preventive Care is an enterprise domain—not a sixth CMS Overall Star group");

addChallengeSlide(16, "Access & Effectiveness", "quality.fact_access_effectiveness", "Make the path to care visible", [
  "Which specialties or facilities have the longest waits?",
  "Where do referrals fail to convert?",
  "What contributes to no-shows and treatment delays?",
], [
  "Access semantic model",
  "Bottleneck and conversion report",
  "Scheduling or referral analysis notebook",
  "Operations or Data Agent",
  "Event-driven access alert",
]);

// 17 — Deliverables
{
  const slide = pptx.addSlide();
  slide.background = { color: C.cream };
  addTitle(slide, "Ship a reusable capability—not just a screenshot", "Team integration contract", 17);
  const outputs = [
    ["1", "Experience", "One report or user experience", C.teal],
    ["2", "Reusable asset", "A semantic or analytical artifact", C.coral],
    ["3", "Finding", "A concise set of reviewed insights", C.gold],
    ["4", "Machine capability", "Agent, ontology, notebook function, API, or MCP tool", C.violet],
    ["5", "Trust record", "Assumptions, limitations, and provenance", C.blue],
  ];
  outputs.forEach((o, i) => {
    const y = 1.48 + i * 1.0;
    slide.addShape(pptx.ShapeType.ellipse, {
      x: 0.86, y, w: 0.68, h: 0.68,
      fill: { color: o[3] }, line: { color: C.white, width: 1.5 }, shadow: makeShadow(),
    });
    slide.addText(o[0], {
      x: 0.86, y: y + 0.17, w: 0.68, h: 0.24, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 16, bold: true, color: C.white, align: "center",
    });
    slide.addText(o[1], {
      x: 1.82, y: y + 0.02, w: 2.15, h: 0.3, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 16, bold: true, color: C.ink,
    });
    slide.addText(o[2], {
      x: 4.15, y: y + 0.03, w: 4.45, h: 0.32, margin: 0,
      fontFace: "Aptos", fontSize: 14.5, color: C.darkGray, fit: "shrink",
    });
    slide.addShape(pptx.ShapeType.line, {
      x: 1.84, y: y + 0.65, w: 6.8, h: 0,
      line: { color: C.gray, width: 0.8 },
    });
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 9.15, y: 1.55, w: 3.4, h: 4.83, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.ink, transparency: 100 },
  });
  slide.addText("READY FOR DAY 2?", {
    x: 9.65, y: 2.0, w: 2.4, h: 0.35, margin: 0,
    fontFace: "Aptos", fontSize: 14, bold: true, charSpacing: 1.8, color: C.aqua, align: "center",
  });
  slide.addText("Your handoff includes", {
    x: 9.65, y: 2.65, w: 2.4, h: 0.38, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 18, bold: true, color: C.white, align: "center",
  });
  slide.addText([
    { text: "Problem and user", options: { bullet: true, breakLine: true } },
    { text: "Reusable artifact", options: { bullet: true, breakLine: true } },
    { text: "Data and measures", options: { bullet: true, breakLine: true } },
    { text: "Reviewed findings", options: { bullet: true, breakLine: true } },
    { text: "Limits and provenance", options: { bullet: true, breakLine: true } },
    { text: "Integration instructions", options: { bullet: true } },
  ], {
    x: 9.72, y: 3.25, w: 2.3, h: 2.25, margin: 0,
    fontFace: "Aptos", fontSize: 13.5, color: C.mint, align: "left", paraSpaceAfterPt: 8, fit: "shrink",
  });
  addNotes(slide, "Use this as the team definition of done. The Day 2 integration team should not have to reverse-engineer metrics or scrape screenshots.");
}

// 18 — Day 2
{
  const slide = pptx.addSlide();
  slide.background = { color: C.paper };
  addTitle(slide, "Day 2 connects domain intelligence into executive action", "Integration", 18);
  const domainNames = Object.keys(domainColors);
  domainNames.forEach((d, i) => {
    const angle = (Math.PI * 2 * i) / domainNames.length - Math.PI / 2;
    const cx = 2.55 + Math.cos(angle) * 1.65;
    const cy = 3.72 + Math.sin(angle) * 1.65;
    slide.addShape(pptx.ShapeType.ellipse, {
      x: cx - 0.52, y: cy - 0.52, w: 1.04, h: 1.04,
      fill: { color: domainColors[d] }, line: { color: C.white, width: 1.5 },
    });
    slide.addText(d === "Patient Experience" ? "PX" : d === "Preventive Care" ? "PC" : d[0], {
      x: cx - 0.52, y: cy - 0.17, w: 1.04, h: 0.3, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 17, bold: true, color: C.white, align: "center",
    });
    addArrow(slide, cx + 0.52, cy, 5.58, 3.72, domainColors[d], 1.6);
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 5.55, y: 2.52, w: 3.0, h: 2.35, rectRadius: 0.08,
    fill: { color: C.ink }, line: { color: C.aqua, width: 2 }, shadow: makeShadow(),
  });
  slide.addText("STAR RATING\nCOMMAND CENTER", {
    x: 5.9, y: 2.98, w: 2.3, h: 0.85, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 21, bold: true, color: C.white, align: "center",
  });
  slide.addText("Ontology + shared models + team capabilities", {
    x: 5.85, y: 4.03, w: 2.4, h: 0.38, margin: 0,
    fontFace: "Aptos", fontSize: 11.5, color: C.aqua, align: "center", fit: "shrink",
  });
  addArrow(slide, 8.6, 3.72, 9.25, 3.72, C.teal, 2.6);
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 9.38, y: 1.72, w: 3.1, h: 4.0, rectRadius: 0.08,
    fill: { color: "E5F7F6" }, line: { color: C.teal, width: 1.5 },
  });
  slide.addText("EXECUTIVE QUESTIONS", {
    x: 9.78, y: 2.12, w: 2.3, h: 0.32, margin: 0,
    fontFace: "Aptos", fontSize: 12.5, bold: true, charSpacing: 1.2, color: C.teal, align: "center",
  });
  slide.addText([
    { text: "What is driving rating movement?", options: { bullet: true, breakLine: true } },
    { text: "Where is the largest improvement opportunity?", options: { bullet: true, breakLine: true } },
    { text: "Which domains should leadership prioritize?", options: { bullet: true, breakLine: true } },
    { text: "What action should happen next?", options: { bullet: true } },
  ], {
    x: 9.72, y: 2.82, w: 2.35, h: 2.15, margin: 0,
    fontFace: "Aptos", fontSize: 14, color: C.ink, paraSpaceAfterPt: 12, fit: "shrink",
  });
  addNotes(slide, "Day 2 is integration, not rebuilding. Domain outputs become callable capabilities and trusted evidence for an executive command center and agent.");
}

// 19 — Start
{
  const slide = pptx.addSlide();
  slide.background = { color: C.ink };
  addTitle(slide, "Your first 90 minutes", "Start here", 19, true);
  const steps = [
    ["01", "Open your workspace", "Confirm access, Git connection, and shared model permissions."],
    ["02", "Inspect your fact", "Understand its grain, keys, flags, and provenance."],
    ["03", "Pick one question", "Choose a focused outcome and success measure."],
    ["04", "Reconcile a baseline", "Match counts and rates to the shared foundation."],
    ["05", "Build one trusted view", "Get the analysis right before adding AI."],
    ["06", "Add your innovation", "Agent, ontology, ML, workflow, RTI, or novel Fabric item."],
  ];
  steps.forEach((s, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = 0.82 + col * 6.18;
    const y = 1.52 + row * 1.65;
    slide.addText(s[0], {
      x, y, w: 0.75, h: 0.58, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 25, bold: true,
      color: i % 3 === 0 ? C.aqua : i % 3 === 1 ? C.coral : C.gold,
    });
    slide.addText(s[1], {
      x: x + 0.92, y: y + 0.01, w: 4.7, h: 0.35, margin: 0,
      fontFace: "Trebuchet MS", fontSize: 17, bold: true, color: C.white,
    });
    slide.addText(s[2], {
      x: x + 0.92, y: y + 0.52, w: 4.75, h: 0.43, margin: 0,
      fontFace: "Aptos", fontSize: 12.5, color: C.mint, fit: "shrink",
    });
    slide.addShape(pptx.ShapeType.line, {
      x, y: y + 1.16, w: 5.65, h: 0,
      line: { color: C.darkGray, width: 0.8 },
    });
  });
  slide.addShape(pptx.ShapeType.roundRect, {
    x: 2.35, y: 6.48, w: 8.65, h: 0.47, rectRadius: 0.06,
    fill: { color: C.teal }, line: { color: C.teal, transparency: 100 },
  });
  slide.addText("Build trustworthy intelligence first. Then make it remarkable.", {
    x: 2.62, y: 6.61, w: 8.1, h: 0.2, margin: 0,
    fontFace: "Aptos", fontSize: 14.5, bold: true, color: C.white, align: "center",
  });
  addNotes(slide, "This is the practical kickoff. Teams should establish access and a reconciled baseline before experimenting.");
}

// 20 — Close
{
  const slide = pptx.addSlide();
  slide.background = { color: C.ink };
  slide.addShape(pptx.ShapeType.ellipse, {
    x: -1.0, y: 4.5, w: 4.2, h: 4.2,
    fill: { color: C.teal, transparency: 18 }, line: { color: C.teal, transparency: 100 },
  });
  slide.addShape(pptx.ShapeType.ellipse, {
    x: 10.25, y: -1.3, w: 4.25, h: 4.25,
    fill: { color: C.coral, transparency: 15 }, line: { color: C.coral, transparency: 100 },
  });
  slide.addText("Build the capability\nthat changes the conversation.", {
    x: 1.3, y: 1.52, w: 10.75, h: 1.75, margin: 0,
    fontFace: "Trebuchet MS", fontSize: 39, bold: true, color: C.white,
    align: "center", fit: "shrink",
  });
  slide.addText("Trusted foundation  ×  Domain expertise  ×  Fabric innovation", {
    x: 2.0, y: 3.72, w: 9.35, h: 0.48, margin: 0,
    fontFace: "Aptos", fontSize: 19, bold: true, color: C.mint, align: "center",
  });
  addPill(slide, 3.65, 4.7, 1.65, "ASK WHY", C.violet);
  addPill(slide, 5.52, 4.7, 1.65, "BUILD TRUST", C.teal);
  addPill(slide, 7.39, 4.7, 1.65, "SHOW IMPACT", C.coral);
  slide.addText("Multi-AMC Data & AI Hackathon", {
    x: 4.2, y: 6.43, w: 4.93, h: 0.3, margin: 0,
    fontFace: "Aptos", fontSize: 14, color: C.aqua, align: "center",
  });
  addSlideNumber(slide, 20, true);
  addNotes(slide, "Close with the desired mindset: use the trusted platform, bring domain expertise, and demonstrate an innovative Fabric capability that can be reused on Day 2.");
}

pptx.writeFile({ fileName: OUT });
