// Builds the single-day workshop deck from organizer/workshop-day-deck-content.md.
// Run: NODE_PATH=$(npm root -g) node organizer/tools/build_workshop_day_deck.js
const path = require("path");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const pptxgen = require("pptxgenjs");
const fa = require("react-icons/fa");
const si = require("react-icons/si");

const ASSETS = path.join(__dirname, "assets");
const OUT = path.resolve(__dirname, "..", "Multi-AMC_Workshop_Day.pptx");

const F = { head: "Segoe UI Semibold", body: "Segoe UI" };
const C = {
  ink: "201F1E",
  gray: "605E5C",
  mute: "8A8886",
  line: "E1DFDD",
  bg: "F5F5F5",
  white: "FFFFFF",
  navy: "0B2A4A",
  blue: "0F6CBD",
  blueLt: "DCEBF7",
  teal: "0E7C86",
  tealLt: "D7EFF1",
  green: "107C10",
  greenLt: "DFF3DF",
  orange: "CA5010",
  orangeLt: "FBE5D8",
  gold: "C19C00",
  goldLt: "FFF4CE",
  purple: "5C2E91",
  purpleLt: "E9E0F4",
  red: "A4262C",
};

const pptx = new pptxgen();
pptx.defineLayout({ name: "WIDE", width: 13.333, height: 7.5 });
pptx.layout = "WIDE";
pptx.author = "Workshop organizers";
pptx.title = "Multi-AMC Data and AI Workshop";
pptx.subject = "One-day Microsoft Fabric and Copilot workshop";
pptx.lang = "en-US";
pptx.theme = { headFontFace: F.head, bodyFontFace: F.body, lang: "en-US" };

const origAddSlide = pptx.addSlide.bind(pptx);
let currentSection;
let slideNo = 0;
function section(title) {
  pptx.addSection({ title });
  currentSection = title;
}
function newSlide() {
  slideNo += 1;
  return origAddSlide({ sectionTitle: currentSection });
}

const iconCache = new Map();
async function icon(Comp, color = "FFFFFF") {
  const key = (Comp.displayName || Comp.name) + color;
  if (iconCache.has(key)) return iconCache.get(key);
  const svg = ReactDOMServer.renderToStaticMarkup(
    React.createElement(Comp, { color: "#" + color, size: "256" })
  );
  const withNs = svg.includes("xmlns=") ? svg : svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
  const data = "image/svg+xml;base64," + Buffer.from(withNs).toString("base64");
  iconCache.set(key, data);
  return data;
}
const need = (lib, name) => {
  if (!lib[name]) throw new Error("Missing icon " + name);
  return lib[name];
};

const shadow = () => ({ type: "outer", color: "000000", blur: 8, offset: 2, angle: 90, opacity: 0.12 });

function notes(s, body, takeaways) {
  s.addNotes(`${body}\n\nTAKEAWAYS:\n${takeaways.map((t) => "- " + t).join("\n")}`);
}

function base(s, title, kicker) {
  s.background = { color: C.white };
  if (kicker) {
    s.addText(kicker.toUpperCase(), {
      x: 0.6, y: 0.38, w: 9, h: 0.3, fontFace: F.body, fontSize: 12, bold: true,
      color: C.blue, charSpacing: 3, margin: 0,
    });
  }
  s.addText(title, {
    x: 0.6, y: 0.68, w: 12.1, h: 0.75, fontFace: F.head, fontSize: 30, color: C.ink,
    margin: 0, valign: "top", fit: "shrink",
  });
  s.addText("Multi-AMC Data and AI Workshop", {
    x: 0.6, y: 7.05, w: 6, h: 0.25, fontFace: F.body, fontSize: 10, color: C.mute, margin: 0,
  });
  s.addText(String(slideNo), {
    x: 12.1, y: 7.05, w: 0.63, h: 0.25, fontFace: F.body, fontSize: 10, color: C.mute,
    align: "right", margin: 0,
  });
}

async function badge(s, Comp, x, y, d, fill, color = "FFFFFF") {
  s.addShape(pptx.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
  const p = d * 0.5;
  s.addImage({ data: await icon(Comp, color), x: x + (d - p) / 2, y: y + (d - p) / 2, w: p, h: p });
}

async function card(s, x, y, w, h, o) {
  s.addShape(pptx.shapes.RECTANGLE, {
    x, y, w, h, fill: { color: o.fill || C.white }, line: { color: C.line, width: 0.75 }, shadow: shadow(),
  });
  s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 0.07, h, fill: { color: o.color }, line: { color: o.color } });
  let tx = x + 0.3;
  if (o.icon) {
    await badge(s, o.icon, x + 0.3, y + 0.25, 0.6, o.color);
    tx = x + 1.1;
  }
  s.addText(o.title, {
    x: tx, y: y + 0.2, w: w - (tx - x) - 0.2, h: 0.45, fontFace: F.head, fontSize: o.titleSize || 17,
    color: C.ink, margin: 0, valign: "middle",
  });
  s.addText(o.body, {
    x: tx, y: y + 0.7, w: w - (tx - x) - 0.25, h: h - 0.85, fontFace: F.body, fontSize: o.bodySize || 13,
    color: C.gray, margin: 0, valign: "top", paraSpaceAfter: 4,
  });
}

function bullets(items, size = 16, color = C.ink) {
  return items.map((t, i) => ({
    text: t,
    options: { bullet: { indent: 16 }, breakLine: i < items.length - 1, fontSize: size, color, paraSpaceAfter: 8 },
  }));
}

function tableOpts(extra = {}) {
  return {
    fontFace: F.body, fontSize: 13, color: C.ink, border: { type: "solid", pt: 0.75, color: C.line },
    valign: "middle", ...extra,
  };
}
const th = (t) => ({
  text: t,
  options: { bold: true, color: C.white, fill: { color: C.navy }, fontFace: F.head },
});

function stepRow(s, n, x, y, w, text, color) {
  s.addShape(pptx.shapes.OVAL, { x, y, w: 0.46, h: 0.46, fill: { color }, line: { color } });
  s.addText(String(n), {
    x, y, w: 0.46, h: 0.46, align: "center", valign: "middle", fontFace: F.head, fontSize: 15,
    color: C.white, margin: 0,
  });
  s.addText(text, {
    x: x + 0.65, y: y - 0.05, w: w - 0.65, h: 0.56, fontFace: F.body, fontSize: 15, color: C.ink,
    margin: 0, valign: "middle",
  });
}

function arrow(s, x1, y1, x2, y2, color = C.gray) {
  s.addShape(pptx.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1,
    line: { color, width: 1.75, endArrowType: "triangle" },
  });
}

function box(s, x, y, w, h, text, fill, color = C.white, size = 14, bold = false) {
  s.addShape(pptx.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill } });
  s.addText(text, {
    x, y, w, h, align: "center", valign: "middle", fontFace: bold ? F.head : F.body, fontSize: size,
    color, margin: 0.05,
  });
}

function marker(s, n, x, y) {
  s.addShape(pptx.shapes.OVAL, { x, y, w: 0.34, h: 0.34, fill: { color: C.orange }, line: { color: C.white, width: 1.5 } });
  s.addText(String(n), {
    x, y, w: 0.34, h: 0.34, align: "center", valign: "middle", fontFace: F.head, fontSize: 12,
    color: C.white, margin: 0,
  });
}

async function build() {
  const ms = path.join(ASSETS, "ms.png");
  const pbi = path.join(ASSETS, "powerbi.png");
  const copilotLogo = path.join(ASSETS, "copilot.png");

  // ---------------------------------------------------------------- Section 1
  section("1. Welcome and context");

  // 1 Title
  {
    const s = newSlide();
    s.background = { color: C.navy };
    s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y: 0.55, w: 2.6, h: 0.62, fill: { color: C.white }, line: { color: C.white } });
    s.addImage({ path: ms, x: 0.72, y: 0.62, w: 2.36, h: 0.504 });
    s.addText("ONE DAY  |  MICROSOFT FABRIC  |  COPILOT", {
      x: 0.6, y: 2.2, w: 9, h: 0.35, fontFace: F.body, fontSize: 14, bold: true, color: "9CC9F0",
      charSpacing: 3, margin: 0,
    });
    s.addText("Multi-AMC Data and AI Workshop", {
      x: 0.6, y: 2.65, w: 9.2, h: 1.5, fontFace: F.head, fontSize: 48, color: C.white, margin: 0, valign: "top",
    });
    s.addText("Build confidence, then build freely", {
      x: 0.6, y: 4.3, w: 9, h: 0.6, fontFace: F.body, fontSize: 24, color: "DCEBF7", margin: 0,
    });
    s.addText("Healthcare quality on a governed Fabric platform", {
      x: 0.6, y: 4.95, w: 9, h: 0.4, fontFace: F.body, fontSize: 16, color: "9CC9F0", margin: 0,
    });
    const q = [["F25022", 0, 0], ["7FBA00", 1, 0], ["00A4EF", 0, 1], ["FFB900", 1, 1]];
    q.forEach(([c, i, j]) =>
      s.addShape(pptx.shapes.RECTANGLE, { x: 10.2 + i * 1.3, y: 2.4 + j * 1.3, w: 1.2, h: 1.2, fill: { color: c, transparency: 15 }, line: { color: c, transparency: 15 } })
    );
    notes(s,
      "Welcome the room and introduce the facilitators. Set the tone: the morning is guided and hands-on, the afternoon is a team build. Everyone leaves with something they built themselves. Add the customer logo beside the Microsoft logo and the event date and venue before presenting.",
      ["This is a hands-on day.", "You will leave with something you built."]);
  }

  // 2 Why we are here
  {
    const s = newSlide();
    base(s, "Why we are here", "Context");
    const cols = [
      [fa.FaQuestionCircle, C.blue, "A real question", "Healthcare quality data is large and fragmented. Turning it into a decision is slow."],
      [fa.FaDatabase, C.teal, "Governed data", "Fabric brings the data, the definitions, and Copilot together in one place."],
      [fa.FaLightbulb, C.green, "A faster decision", "Today you learn the tools on shared data, then apply them to a challenge of your own."],
    ];
    for (let i = 0; i < 3; i++) {
      const x = 0.6 + i * 4.15;
      await card(s, x, 1.9, 3.75, 3.6, { icon: cols[i][0], color: cols[i][1], title: cols[i][2], body: cols[i][3], bodySize: 15 });
      if (i < 2) arrow(s, x + 3.8, 3.7, x + 4.1, 3.7, C.mute);
    }
    s.addText("AI is only as trustworthy as the data and definitions beneath it.", {
      x: 0.6, y: 5.9, w: 12.1, h: 0.6, fontFace: F.head, fontSize: 20, color: C.navy, margin: 0, italic: true,
    });
    notes(s,
      "Keep this to about two minutes and do not pitch. The point is the chain from a real question, through governed data, to a decision. Everything we do today reinforces that governed definitions are what make AI answers reliable.",
      ["AI is only as trustworthy as the data and definitions beneath it.", "The workshop moves from question to decision on shared governed data."]);
  }

  // 3 Goals
  {
    const s = newSlide();
    base(s, "Goals of the day", "Context");
    const g = [
      [fa.FaGraduationCap, C.blue, "Learn", "Use Copilot in Fabric across notebooks, semantic models, reports, and Data Agents."],
      [fa.FaShieldAlt, C.teal, "Trust", "See why governed definitions and clear provenance make AI answers reliable."],
      [fa.FaTools, C.green, "Build", "Deliver a working team solution on a healthcare-quality challenge and demo it."],
      [fa.FaUsers, C.purple, "Collaborate", "Work across domains on one shared platform and one set of definitions."],
    ];
    for (let i = 0; i < 4; i++) {
      const x = 0.6 + (i % 2) * 6.15;
      const y = 1.75 + Math.floor(i / 2) * 2.45;
      await card(s, x, y, 5.95, 2.2, { icon: g[i][0], color: g[i][1], title: g[i][2], body: g[i][3], titleSize: 20, bodySize: 15 });
    }
    notes(s,
      "Tie each goal to a block of the agenda: Learn is the four labs, Trust is the architecture and CMS rules, Build is the open hack, Collaborate is the demos.",
      ["You know what success looks like at the end of the day.", "Learn, trust, build, collaborate."]);
  }

  // 4 Agenda
  {
    const s = newSlide();
    base(s, "Agenda", "Context");
    const rows = [
      ["0:00 – 0:30", "Welcome and environment check", C.blue],
      ["0:30 – 1:00", "Architecture and the shared platform", C.blue],
      ["1:00 – 1:45", "Lab 1: Explore with Copilot in a notebook", C.teal],
      ["1:45 – 2:00", "CMS rules and break", C.mute],
      ["2:00 – 2:45", "Lab 2: AI-ready semantic model", C.teal],
      ["2:45 – 3:30", "Lab 3: Report with Copilot", C.teal],
      ["3:30 – 4:15", "Lab 4: Data Agent", C.teal],
      ["4:15 – 5:00", "Lunch and open hack kickoff", C.mute],
      ["5:00 – 7:15", "Open hack build", C.green],
      ["7:15 – 8:00", "Team demos and close", C.orange],
    ];
    rows.forEach((r, i) => {
      const y = 1.6 + i * 0.52;
      s.addText(r[0], { x: 0.6, y, w: 1.9, h: 0.44, fontFace: F.head, fontSize: 15, color: C.ink, margin: 0, valign: "middle" });
      s.addShape(pptx.shapes.RECTANGLE, { x: 2.6, y: y + 0.02, w: 0.12, h: 0.4, fill: { color: r[2] }, line: { color: r[2] } });
      s.addText(r[1], { x: 2.9, y, w: 6.4, h: 0.44, fontFace: F.body, fontSize: 16, color: C.ink, margin: 0, valign: "middle" });
    });
    const lg = [["Setup and context", C.blue], ["Guided labs", C.teal], ["Open hack", C.green], ["Demos", C.orange], ["Breaks", C.mute]];
    s.addText("Key", { x: 9.9, y: 1.6, w: 2.8, h: 0.3, fontFace: F.head, fontSize: 14, color: C.ink, margin: 0 });
    lg.forEach((l, i) => {
      s.addShape(pptx.shapes.RECTANGLE, { x: 9.9, y: 2.05 + i * 0.45, w: 0.28, h: 0.28, fill: { color: l[1] }, line: { color: l[1] } });
      s.addText(l[0], { x: 10.3, y: 2.0 + i * 0.45, w: 2.4, h: 0.38, fontFace: F.body, fontSize: 14, color: C.gray, margin: 0, valign: "middle" });
    });
    s.addShape(pptx.shapes.RECTANGLE, { x: 9.9, y: 4.5, w: 2.85, h: 1.7, fill: { color: C.blueLt }, line: { color: C.blueLt } });
    s.addText([
      { text: "4 guided labs", options: { bold: true, breakLine: true, fontSize: 18, color: C.navy } },
      { text: "then a 2¼-hour team build and demos", options: { fontSize: 14, color: C.navy } },
    ], { x: 10.05, y: 4.6, w: 2.6, h: 1.5, fontFace: F.body, margin: 0, valign: "middle" });
    notes(s,
      "Walk the day in order: setup and architecture, four guided labs, lunch, the open hack, then demos. Times come from the facilitator agenda; adjust to the clock times for the event. Point out the checkpoints that let a lab that runs long be recovered.",
      ["Four guided labs, then a long build block, then demos.", "You can recover any lab from its checkpoint."]);
  }

  // 5 How the day works
  {
    const s = newSlide();
    base(s, "How the day works", "Context");
    const parts = ["Goal", "What you need", "Numbered steps", "Expected result", "If you get stuck"];
    const cols = [C.blue, C.teal, C.green, C.purple, C.orange];
    s.addText("Every lab follows the same five-part format", { x: 0.6, y: 1.6, w: 9, h: 0.4, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0 });
    parts.forEach((p, i) => {
      box(s, 0.6 + i * 2.45, 2.15, 2.3, 0.95, p, cols[i], C.white, 15, true);
      if (i < 4) arrow(s, 2.92 + i * 2.45, 2.62, 3.03 + i * 2.45, 2.62, C.mute);
    });
    s.addText(bullets([
      "All workshop pages are available from the start at one link. Follow them in order.",
      "Every lab can be recovered from its checkpoint, so do not skip ahead.",
      "Ask for help early. A stuck step is a facilitator's job.",
    ], 17), { x: 0.6, y: 3.5, w: 7.3, h: 2.8, fontFace: F.body, margin: 0, valign: "top" });
    s.addShape(pptx.shapes.RECTANGLE, { x: 8.4, y: 3.5, w: 4.3, h: 2.6, fill: { color: C.blueLt }, line: { color: C.blueLt } });
    s.addText([
      { text: "Workshop pages", options: { bold: true, fontSize: 14, color: C.blue, breakLine: true } },
      { text: "softcraftsman.github.io/fabric-workshop", options: { fontSize: 18, color: C.navy, bold: true, breakLine: true } },
      { text: " ", options: { fontSize: 8, breakLine: true } },
      { text: "Save this link. It is the single source for every lab.", options: { fontSize: 14, color: C.gray } },
    ], { x: 8.65, y: 3.65, w: 3.9, h: 2.3, fontFace: F.body, margin: 0, valign: "top" });
    notes(s,
      "Show the workshop site link and ask everyone to open it now. The pages are not gated; facilitators set the pace and tell the room when to move on. Point out that each lab page has the same five-part format and a checkpoint at the end for anyone who falls behind.",
      ["Falling behind is recoverable.", "Asking early is expected."]);
  }

  // 6 Ground rules
  {
    const s = newSlide();
    base(s, "Ground rules and data safety", "Context");
    s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y: 1.7, w: 5.95, h: 2.7, fill: { color: C.orangeLt }, line: { color: C.orange, width: 1 } });
    s.addImage({ data: await icon(need(fa, "FaFlask"), C.orange), x: 0.85, y: 1.9, w: 0.5, h: 0.5 });
    s.addText("Synthetic", { x: 1.5, y: 1.9, w: 4, h: 0.5, fontFace: F.head, fontSize: 22, color: C.orange, margin: 0, valign: "middle" });
    s.addText("Patient-level data is generated by Synthea. It is not real and contains no PHI.", {
      x: 0.85, y: 2.6, w: 5.45, h: 1.6, fontFace: F.body, fontSize: 16, color: C.ink, margin: 0, valign: "top",
    });
    s.addShape(pptx.shapes.RECTANGLE, { x: 6.8, y: 1.7, w: 5.95, h: 2.7, fill: { color: C.blueLt }, line: { color: C.blue, width: 1 } });
    s.addImage({ data: await icon(need(fa, "FaHospital"), C.blue), x: 7.05, y: 1.9, w: 0.5, h: 0.5 });
    s.addText("Real public data", { x: 7.7, y: 1.9, w: 4, h: 0.5, fontFace: F.head, fontSize: 22, color: C.blue, margin: 0, valign: "middle" });
    s.addText("CMS facility-level results are public. They are authoritative for the facility they describe.", {
      x: 7.05, y: 2.6, w: 5.45, h: 1.6, fontFace: F.body, fontSize: 16, color: C.ink, margin: 0, valign: "top",
    });
    s.addText(bullets([
      "Keep synthetic and real data visibly separate in everything you build.",
      "Never paste passwords, keys, or real patient data into Copilot.",
      "Commit your work to Git in your team workspace, not in the shared workspaces.",
    ], 16), { x: 0.6, y: 4.75, w: 12.1, h: 1.9, fontFace: F.body, margin: 0, valign: "top" });
    notes(s,
      "This is also the answer to compliance questions: no PHI is used anywhere in the workshop. Synthea generates the patient-level data; only the CMS facility-level results are real public data. Stress that reports and agents must never imply that synthetic patient events caused a real hospital's published CMS performance.",
      ["No real patient data is used today.", "Provenance labels are mandatory."]);
  }

  // ---------------------------------------------------------------- Section 2
  section("2. Morning setup: Fabric environment");

  // 7 Environment at a glance
  {
    const s = newSlide();
    base(s, "Your environment at a glance", "Morning setup");
    const t = [
      [fa.FaFolderOpen, C.blue, "Team workspace", "Your own workspace with Contributor access. Everything you build lives here."],
      [fa.FaDatabase, C.teal, "Shared Gold data", "GoldLakehouse in AMC Data Engineering. You have read access."],
      [fa.FaCubes, C.green, "Shared models", "Multi-AMC Shared Foundation and CMS Stars Reference. You have Build."],
      [fa.FaMagic, C.purple, "Copilot in Fabric", "Available in notebooks, semantic models, and reports."],
    ];
    for (let i = 0; i < 4; i++) {
      const x = 0.6 + i * 3.08;
      await card(s, x, 1.9, 2.9, 3.6, { icon: t[i][0], color: t[i][1], title: t[i][2], body: t[i][3], titleSize: 16, bodySize: 14 });
    }
    s.addText("For the morning you need only a browser and your workshop account.", {
      x: 0.6, y: 5.95, w: 12.1, h: 0.5, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0,
    });
    notes(s,
      "Preview what each participant should be able to see by the end of the checklist on the next slide. The workspace names are specific to the tenant, so confirm them with the room before you start.",
      ["The morning needs only a browser and your workshop account."]);
  }

  // 8 Morning checklist
  {
    const s = newSlide();
    base(s, "Morning setup checklist: about 10 minutes", "Morning setup");
    const steps = [
      ["Sign in", "Open app.fabric.microsoft.com with the workshop account. Use a private browser window."],
      ["Find your workspace", "Open your team workspace, such as AMC Readmissions. Confirm you are a Contributor."],
      ["See the shared data", "Browse GoldLakehouse. You should see the conformed and quality schemas."],
      ["Confirm Copilot", "Create a notebook and check that the Copilot button is on the ribbon."],
    ];
    for (let i = 0; i < 4; i++) {
      const x = 0.6 + i * 3.08;
      s.addShape(pptx.shapes.RECTANGLE, { x, y: 1.8, w: 2.9, h: 3.9, fill: { color: C.bg }, line: { color: C.line } });
      s.addText(String(i + 1), { x: x + 0.25, y: 1.95, w: 1, h: 1, fontFace: F.head, fontSize: 54, color: C.blue, margin: 0 });
      s.addText(steps[i][0], { x: x + 0.25, y: 3.05, w: 2.45, h: 0.45, fontFace: F.head, fontSize: 18, color: C.ink, margin: 0 });
      s.addText(steps[i][1], { x: x + 0.25, y: 3.55, w: 2.45, h: 2.0, fontFace: F.body, fontSize: 14, color: C.gray, margin: 0, valign: "top" });
    }
    s.addText("If a step fails, raise your hand now. This is the cheapest moment to fix it.", {
      x: 0.6, y: 6.1, w: 12.1, h: 0.5, fontFace: F.body, fontSize: 16, color: C.navy, italic: true, margin: 0,
    });
    notes(s,
      "Walk the four steps live once on the projector, then let people work through them at their own pace while facilitators circulate. Most delays in workshops come from sign-in and access problems, so find them now. Add screenshots from the target tenant to each step before presenting.",
      ["If a step fails, raise your hand now.", "Four checks confirm the environment is ready."]);
  }

  // 9 Stuck
  {
    const s = newSlide();
    base(s, "If you get stuck", "Morning setup");
    const rows = [
      [th("Symptom"), th("Try this")],
      ["Cannot sign in to Fabric", "Use a private browser window and the workshop account, not a personal one"],
      ["Your team workspace is missing", "Ask a facilitator to confirm your group membership"],
      ["No Copilot button on the ribbon", "Tell a facilitator. The capacity or a tenant setting may need attention"],
      ["GoldLakehouse not visible", "Ask a facilitator to confirm read access to AMC Data Engineering"],
    ];
    s.addTable(rows, tableOpts({ x: 0.6, y: 1.75, w: 12.1, colW: [4.2, 7.9], rowH: 0.62, fontSize: 15 }));
    s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y: 5.3, w: 12.1, h: 1.2, fill: { color: C.greenLt }, line: { color: C.greenLt } });
    s.addImage({ data: await icon(need(fa, "FaLifeRing"), C.green), x: 0.85, y: 5.65, w: 0.5, h: 0.5 });
    s.addText("Facilitators are in the room all day. Ask early.", {
      x: 1.6, y: 5.3, w: 10.8, h: 1.2, fontFace: F.head, fontSize: 20, color: C.green, margin: 0, valign: "middle",
    });
    notes(s,
      "Name the facilitators and the help channel for the event, and tell people how to flag a problem. Most blockers are access issues and are fixed in minutes.",
      ["Most blockers are access issues and take minutes to fix.", "Ask for help early."]);
  }

  // ---------------------------------------------------------------- Section 3
  section("3. The platform and the data");

  // 10 Architecture
  {
    const s = newSlide();
    base(s, "End-to-end architecture", "Platform");
    // sources
    box(s, 0.6, 4.35, 1.9, 0.6, "Synthea (synthetic)", C.orange, C.white, 12);
    box(s, 0.6, 5.1, 1.9, 0.6, "CMS public data", C.blue, C.white, 12);
    // medallion
    s.addShape(pptx.shapes.RECTANGLE, { x: 2.85, y: 1.6, w: 5.2, h: 3.5, fill: { color: C.bg }, line: { color: C.line } });
    s.addText("AMC Data Engineering", { x: 2.95, y: 1.65, w: 4, h: 0.3, fontFace: F.head, fontSize: 12, color: C.gray, margin: 0 });
    box(s, 3.05, 2.5, 1.45, 1.1, "Bronze\nraw files", "8C5A2B", C.white, 14, true);
    box(s, 4.8, 2.5, 1.45, 1.1, "Silver\nby source", "6B7C8C", C.white, 14, true);
    box(s, 6.55, 2.5, 1.35, 1.1, "Gold\nanalysis-ready", C.gold, C.white, 14, true);
    arrow(s, 4.5, 3.05, 4.8, 3.05); arrow(s, 6.25, 3.05, 6.55, 3.05);
    arrow(s, 1.55, 4.35, 3.4, 3.62); arrow(s, 1.55, 5.4, 3.55, 3.62);
    // models
    s.addShape(pptx.shapes.RECTANGLE, { x: 8.45, y: 1.6, w: 2.3, h: 3.5, fill: { color: C.bg }, line: { color: C.line } });
    s.addText("AMC Modeling", { x: 8.55, y: 1.65, w: 2, h: 0.3, fontFace: F.head, fontSize: 12, color: C.gray, margin: 0 });
    box(s, 8.6, 2.05, 2.0, 0.85, "Shared Foundation", C.blue, C.white, 13, true);
    box(s, 8.6, 3.0, 2.0, 0.85, "CMS Stars Reference", C.teal, C.white, 13, true);
    box(s, 8.6, 3.95, 2.0, 0.85, "Shared Ontology", C.purple, C.white, 13, true);
    arrow(s, 7.9, 3.05, 8.6, 2.5); arrow(s, 7.9, 3.1, 8.6, 3.42); arrow(s, 7.9, 3.15, 8.6, 4.35);
    // teams
    s.addShape(pptx.shapes.RECTANGLE, { x: 11.05, y: 1.6, w: 1.7, h: 3.5, fill: { color: C.greenLt }, line: { color: C.green } });
    s.addText([
      { text: "Team workspaces", options: { bold: true, breakLine: true, fontSize: 11, color: C.green } },
      { text: "Readmissions", options: { breakLine: true, fontSize: 11, color: C.ink } },
      { text: "Mortality", options: { breakLine: true, fontSize: 11, color: C.ink } },
      { text: "Patient Experience", options: { breakLine: true, fontSize: 11, color: C.ink } },
      { text: "Safety", options: { breakLine: true, fontSize: 11, color: C.ink } },
      { text: "Preventive Care", options: { breakLine: true, fontSize: 11, color: C.ink } },
      { text: "Access", options: { fontSize: 11, color: C.ink } },
    ], { x: 11.1, y: 1.7, w: 1.6, h: 3.3, fontFace: F.body, margin: 0.05, valign: "top", paraSpaceAfter: 4 });
    arrow(s, 10.6, 3.2, 11.05, 3.2);
    // foundry
    s.addShape(pptx.shapes.RECTANGLE, { x: 8.45, y: 5.35, w: 4.3, h: 0.6, fill: { color: C.white }, line: { color: C.purple, width: 1.25, dashType: "dash" } });
    s.addText("Optional: shared Foundry project and model", { x: 8.45, y: 5.35, w: 4.3, h: 0.6, align: "center", valign: "middle", fontFace: F.body, fontSize: 12, color: C.purple, margin: 0 });
    marker(s, 1, 0.6, 3.95); marker(s, 2, 2.75, 1.45); marker(s, 3, 8.35, 1.45); marker(s, 4, 10.95, 1.45); marker(s, 5, 8.35, 5.25);
    // legend
    const leg = [
      "1  Sources: synthetic Synthea patients and real public CMS data",
      "2  Bronze, Silver, Gold: raw, source-separated, then analysis-ready",
      "3  Governed models and ontology built on Gold",
      "4  Teams build reports, agents, and experiments on the shared models",
      "5  Optional shared Foundry project for stretch work",
    ];
    s.addText(leg.map((t, i) => ({ text: t, options: { breakLine: i < 4, fontSize: 12, color: C.gray } })), {
      x: 0.6, y: 6.05, w: 12.1, h: 0.95, fontFace: F.body, margin: 0, valign: "top", paraSpaceAfter: 1,
    });
    notes(s,
      "Place this before the first demo. Explain what each feature does for the solution: Bronze keeps raw files and ingestion metadata, Silver separates sources (synthea, cms, reference, synthetic), Gold publishes shared dimensions, domain facts, CMS results and benchmarks, and the star-rating scorecard. The two semantic models and the ontology sit on Gold. Teams build on the shared models instead of redefining them. Then state which parts people will touch today: Gold through notebooks, the models, reports, Data Agents, and optionally Foundry.",
      ["Shared governed data and models; teams own the experience on top.", "You will build on Gold and the shared models, not redefine them."]);
  }

  // 11 Capability landscape
  {
    const s = newSlide();
    base(s, "Fabric capability landscape", "Platform");
    const caps = [
      ["OneLake", true], ["Lakehouse", true], ["Notebooks", true], ["Semantic models", true],
      ["Power BI reports", true], ["Data Agents", true], ["Fabric IQ ontology", true], ["Copilot in Fabric", true],
      ["Data pipelines", false], ["Warehouse", false], ["Eventstreams", false], ["Activator", false],
      ["Real-Time Intelligence", false], ["Mirroring", false], ["Machine learning", false], ["Git integration", true],
    ];
    caps.forEach((c, i) => {
      const x = 0.6 + (i % 4) * 3.08;
      const y = 1.7 + Math.floor(i / 4) * 1.1;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 2.9, h: 0.9, fill: { color: c[1] ? C.blue : C.bg }, line: { color: c[1] ? C.blue : C.line } });
      s.addText(c[0], { x, y, w: 2.9, h: 0.9, align: "center", valign: "middle", fontFace: c[1] ? F.head : F.body, fontSize: 15, color: c[1] ? C.white : C.gray, margin: 0.05 });
    });
    s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y: 6.25, w: 0.28, h: 0.28, fill: { color: C.blue }, line: { color: C.blue } });
    s.addText("Used in today's workshop", { x: 1.0, y: 6.2, w: 3.2, h: 0.38, fontFace: F.body, fontSize: 13, color: C.gray, margin: 0, valign: "middle" });
    s.addShape(pptx.shapes.RECTANGLE, { x: 4.4, y: 6.25, w: 0.28, h: 0.28, fill: { color: C.bg }, line: { color: C.line } });
    s.addText("Also in Fabric", { x: 4.8, y: 6.2, w: 3, h: 0.38, fontFace: F.body, fontSize: 13, color: C.gray, margin: 0, valign: "middle" });
    notes(s,
      "Give the high-level overview of what Fabric offers, then highlight what this workshop uses. Technology choice follows the customer need; the other capabilities are there when a use case calls for them, for example Activator for event-driven alerts or pipelines for scheduled ingestion. Teams that finish early can reach for one of the unhighlighted items as their new capability.",
      ["Fabric is broader than today's labs.", "We use the pieces that serve today's goals."]);
  }

  // 12 Data behind labs
  {
    const s = newSlide();
    base(s, "The data behind the labs", "Platform");
    const layers = [
      ["Gold", "conformed  |  quality  |  benchmark  |  scorecard", C.gold, 1.7],
      ["Silver", "synthea  |  cms  |  reference  |  synthetic", "6B7C8C", 3.05],
      ["Bronze", "Raw Synthea, CMS, provider-reference, and supplemental files", "8C5A2B", 4.4],
    ];
    layers.forEach((l, i) => {
      const inset = i * 0.0;
      s.addShape(pptx.shapes.RECTANGLE, { x: 0.6 + inset, y: l[3], w: 7.2, h: 1.15, fill: { color: l[2] }, line: { color: l[2] } });
      s.addText(l[0], { x: 0.85, y: l[3] + 0.1, w: 6.7, h: 0.45, fontFace: F.head, fontSize: 22, color: C.white, margin: 0 });
      s.addText(l[1], { x: 0.85, y: l[3] + 0.58, w: 6.7, h: 0.45, fontFace: F.body, fontSize: 14, color: C.white, margin: 0 });
    });
    const stats = [["9", "shared dimensions"], ["6", "domain fact tables"], ["16", "ontology entities"], ["33", "ontology relationships"]];
    stats.forEach((st, i) => {
      const x = 8.3 + (i % 2) * 2.25;
      const y = 1.7 + Math.floor(i / 2) * 2.2;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 2.1, h: 1.95, fill: { color: C.bg }, line: { color: C.line } });
      s.addText(st[0], { x, y: y + 0.15, w: 2.1, h: 1.0, align: "center", fontFace: F.head, fontSize: 48, color: C.blue, margin: 0 });
      s.addText(st[1], { x: x + 0.1, y: y + 1.15, w: 1.9, h: 0.65, align: "center", valign: "top", fontFace: F.body, fontSize: 13, color: C.gray, margin: 0 });
    });
    s.addText("Synthetic patients and real CMS facility data, together in one governed Gold layer.", {
      x: 0.6, y: 5.95, w: 12.1, h: 0.6, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0,
    });
    notes(s,
      "Before presenting, count the data in the target tenant and say the real numbers aloud: the number of synthetic patients, the markets generated, the number of CMS facilities, and the CMS release date. Do not quote numbers from other environments; the FauxUni configuration generates North Carolina markets. Read these from GoldLakehouse and scorecard.model_validation after the build finishes.",
      ["Three layers, one governed Gold layer everyone uses.", "Real and synthetic data are kept apart by design."]);
  }

  // 13 Grains
  {
    const s = newSlide();
    base(s, "Gold tables and their grain", "Platform");
    const rows = [
      [th("Fact table"), th("One row per")],
      ["Readmission", "Eligible index discharge"],
      ["Mortality", "Inpatient encounter"],
      ["HCAHPS", "Synthetic survey response"],
      ["Patient Safety", "Synthetic safety event"],
      ["Preventive Care", "Synthetic care opportunity"],
      ["Access and Effectiveness", "Synthetic scheduled service or referral"],
      ["CMS Measure Result", "Facility, measure, period, release, source"],
    ];
    s.addTable(rows, tableOpts({ x: 0.6, y: 1.65, w: 7.6, colW: [2.9, 4.7], rowH: 0.55, fontSize: 14 }));
    s.addText("Shared dimensions", { x: 8.6, y: 1.65, w: 4, h: 0.4, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0 });
    const dims = ["Date", "Patient", "Organization", "Facility", "Provider", "Service Line", "Diagnosis", "Payer", "CMS Measure"];
    dims.forEach((d, i) => {
      const x = 8.6 + (i % 2) * 2.1;
      const y = 2.2 + Math.floor(i / 2) * 0.72;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 1.95, h: 0.55, fill: { color: C.blueLt }, line: { color: C.blueLt } });
      s.addText(d, { x, y, w: 1.95, h: 0.55, align: "center", valign: "middle", fontFace: F.body, fontSize: 13, color: C.navy, margin: 0 });
    });
    s.addText("Know the grain before you count anything.", {
      x: 0.6, y: 6.25, w: 12.1, h: 0.5, fontFace: F.head, fontSize: 18, color: C.orange, margin: 0,
    });
    notes(s,
      "Grain is the most common source of wrong numbers: counting rows without knowing what a row represents. Tie it to Lab 1, where participants verify the grain of the Readmissions fact before they trust any rate. The star-rating scorecard has one row per matched facility and source release.",
      ["Know the grain before you count anything.", "All six domain facts share the same dimensions."]);
  }

  // 14 Models and ontology
  {
    const s = newSlide();
    base(s, "Shared semantic models and ontology", "Platform");
    const m = [
      [fa.FaCubes, C.blue, "Shared Foundation", "Direct Lake model over Gold.\nRelationships, descriptions, and foundational measures.\nThe default starting point for reports and agents."],
      [fa.FaStar, C.teal, "CMS Stars Reference", "Measure catalog and directionality.\nFacility results and benchmarks.\nPublished ratings with clearly labeled demo scores."],
      [fa.FaProjectDiagram, C.purple, "Shared Ontology", "16 entities and 33 relationships.\nA common business vocabulary.\nExtend it; do not redefine it."],
    ];
    for (let i = 0; i < 3; i++) {
      await card(s, 0.6 + i * 4.15, 1.75, 3.9, 3.7, { icon: m[i][0], color: m[i][1], title: m[i][2], body: m[i][3], titleSize: 18, bodySize: 14 });
    }
    s.addText("Centrally governed: grains, keys, conformed dimensions, published CMS values.   Team controlled: domain measures, reports, agents, ontology extensions.", {
      x: 0.6, y: 5.8, w: 12.1, h: 0.9, fontFace: F.body, fontSize: 15, color: C.gray, margin: 0, valign: "top",
    });
    notes(s,
      "Explain the governance boundary. The platform team owns the grains, keys, and conformed dimensions, and the published CMS values. Teams own domain-specific calculations, reports, agents, and ontology extensions. A measure is only promoted into a certified shared model once it has a clear definition, a documented numerator and denominator, correct provenance, validation, and a unique name.",
      ["Start from the shared models and add your own layer.", "Central governance, team innovation."]);
  }

  // 15 CMS labels
  {
    const s = newSlide();
    base(s, "CMS Star Rating: three labels, never mixed", "Platform");
    const b = [
      ["Published Overall Star Rating", "Authoritative CMS value", C.blue],
      ["Demo Calculated Star Score", "Workshop demonstration only", C.orange],
      ["Demo Scenario Score", "Illustrative scenario only", C.purple],
    ];
    b.forEach((x, i) => {
      const y = 1.75 + i * 1.45;
      s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y, w: 6.6, h: 1.25, fill: { color: x[2] }, line: { color: x[2] } });
      s.addText(x[0], { x: 0.85, y: y + 0.1, w: 6.2, h: 0.55, fontFace: F.head, fontSize: 20, color: C.white, margin: 0, valign: "middle" });
      s.addText(x[1], { x: 0.85, y: y + 0.65, w: 6.2, h: 0.45, fontFace: F.body, fontSize: 15, color: C.white, margin: 0, valign: "middle" });
    });
    s.addText("Use the exact labels. Never call a demo score a CMS star rating.", {
      x: 0.6, y: 6.15, w: 6.6, h: 0.6, fontFace: F.body, fontSize: 14, color: C.gray, margin: 0, valign: "top",
    });
    s.addText("CMS measure-group weights", { x: 7.9, y: 1.7, w: 4.8, h: 0.4, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0 });
    s.addChart(pptx.charts.DOUGHNUT, [{
      name: "Weight", labels: ["Mortality", "Safety of Care", "Readmission", "Patient Experience", "Timely and Effective Care"], values: [22, 22, 22, 22, 12],
    }], {
      x: 7.7, y: 2.1, w: 5.1, h: 4.3, holeSize: 55, chartColors: [C.red, C.orange, C.blue, C.teal, C.mute],
      showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: F.body, legendColor: C.gray,
      showPercent: false, showValue: true, dataLabelColor: C.white, dataLabelFontSize: 12, dataLabelFormatCode: "0\\%",
      showLabel: false, showTitle: false,
    });
    notes(s,
      "Demo scores are not reproductions or forecasts of an official CMS rating. The workshop calculation averages available performance percentiles; it does not perform the full CMS standardization, peer grouping, or clustering. Preserve measure directionality, keep reporting periods and source releases visible, and never describe a half-point scenario as an official rating change. Always check the methodology document for the specific rating release, since weights and rules change between releases.",
      ["Use the exact labels and keep real and demo values visually distinct.", "Demo scores are illustrations, not CMS ratings."]);
  }

  // ---------------------------------------------------------------- Section 4
  section("4. The guided labs");

  // 16 Lab overview
  {
    const s = newSlide();
    base(s, "Four labs, each building on the last", "Guided labs");
    const labs = [
      [fa.FaBookOpen, C.blue, "Lab 1", "Explore with Copilot", "Profile the Gold Readmissions data in a notebook", "30–40 min"],
      [fa.FaCubes, C.teal, "Lab 2", "AI-ready model", "Build and describe a Direct Lake semantic model", "40–45 min"],
      [fa.FaChartBar, C.green, "Lab 3", "Report with Copilot", "Turn the model into a labeled report page", "30–40 min"],
      [fa.FaRobot, C.purple, "Lab 4", "Data Agent", "Ask the model questions in conversation", "40–45 min"],
    ];
    for (let i = 0; i < 4; i++) {
      const x = 0.6 + i * 3.08;
      const h = 2.9 + i * 0.5;
      const y = 6.55 - h;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 2.9, h, fill: { color: labs[i][1] }, line: { color: labs[i][1] } });
      s.addImage({ data: await icon(labs[i][0], "FFFFFF"), x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5 });
      s.addText(labs[i][2], { x: x + 0.9, y: y + 0.25, w: 1.9, h: 0.5, fontFace: F.head, fontSize: 16, color: "FFFFFF", margin: 0, valign: "middle" });
      s.addText(labs[i][3], { x: x + 0.25, y: y + 0.9, w: 2.5, h: 0.5, fontFace: F.head, fontSize: 18, color: "FFFFFF", margin: 0 });
      s.addText(labs[i][4], { x: x + 0.25, y: y + 1.4, w: 2.45, h: h - 1.95, fontFace: F.body, fontSize: 13, color: "FFFFFF", margin: 0, valign: "top" });
      s.addText(labs[i][5], { x: x + 0.25, y: y + h - 0.5, w: 2.4, h: 0.35, fontFace: F.body, fontSize: 13, bold: true, color: "FFFFFF", margin: 0 });
    }
    s.addText("Every lab uses the Readmissions slice so everyone gets comparable results.", {
      x: 0.6, y: 1.55, w: 12.1, h: 0.4, fontFace: F.body, fontSize: 15, color: C.gray, margin: 0,
    });
    notes(s,
      "Each lab reuses the result of the previous one: the numbers from Lab 1 reconcile with the model in Lab 2, the model feeds the report in Lab 3, and the same model feeds the agent in Lab 4. Remind everyone about the checkpoint for each lab.",
      ["Four skills, each building on the last.", "Every lab can be recovered from its checkpoint."]);
  }

  const demos = [
    {
      n: 1, icon: fa.FaBookOpen, color: C.blue, title: "Copilot in a notebook",
      points: ["Ask Copilot in plain language what is in GoldLakehouse.", "Run the generated code and compare it with the Explorer pane.", "Confirm the grain and a sensible 30-day readmission rate per facility."],
      note: "Demo script, Lab 1. 1) Create a notebook named Lab 1 - Explore Readmissions and attach GoldLakehouse from AMC Data Engineering. 2) Open the Copilot pane and ask: List the tables in the conformed and quality schemas of GoldLakehouse with their row counts. Insert and run the code, then compare with the Explorer pane. 3) Ask for the columns and data types of quality.fact_readmission, then ask for the 30-day readmission rate per facility by joining to conformed.dim_facility on facility_key. Confirm each facility appears once and the rate is between 0 and 100 percent. Fallback: use the Lab 1 checkpoint notebook. Stress reading the code before running it.",
      take: ["Copilot speeds up exploration.", "You still verify what it produces."],
    },
    {
      n: 2, icon: fa.FaCubes, color: C.teal, title: "Make the model AI-ready",
      points: ["Create a Direct Lake model from the Readmissions fact and three dimensions.", "Add relationships, measures, and descriptions.", "See how descriptions and synonyms change the answers."],
      note: "Demo script, Lab 2. 1) Create a semantic model named Readmissions Model from GoldLakehouse with fact_readmission, dim_facility, dim_date, and dim_diagnosis. 2) Confirm single-direction many-to-one relationships from the fact to each dimension. 3) Add the Eligible Discharges, 30-Day Readmissions, and 30-Day Readmission Rate measures, letting Copilot draft descriptions and then editing them for accuracy. 4) Show a before and after: ask the same question with and without descriptions. Reconcile the model counts with the Lab 1 baseline. Fallback: use the Lab 2 checkpoint model.",
      take: ["Good metadata is the difference between a guess and an answer.", "Reconcile model numbers with Lab 1."],
    },
    {
      n: 3, icon: fa.FaChartBar, color: C.green, title: "Report with Copilot",
      points: ["Generate a report page from a single prompt.", "Check each visual against the Lab 1 numbers.", "Add the synthetic-data label and rename visuals in plain language."],
      note: "Demo script, Lab 3. 1) From Readmissions Model create a report named Readmissions Overview. 2) In the Copilot pane ask for the 30-Day Readmission Rate by facility, the trend by calendar year, and the top diagnoses by eligible discharges. 3) Check each visual against Lab 1, then add cards for Eligible Discharges and the readmission rate, a calendar_year slicer, and plain-language titles. 4) Add the visible text box stating patient-level events are synthetic. Do not use the words CMS Star Rating anywhere in the report. 5) Ask the same question twice, once with the model wording and once vague (Which hospitals are doing badly?), and compare. Fallback: use the Lab 3 checkpoint report.",
      take: ["Copilot accelerates layout.", "You own correctness and labeling."],
    },
    {
      n: 4, icon: fa.FaRobot, color: C.purple, title: "Data Agent",
      points: ["Create an agent over Readmissions Model and write short instructions.", "Test six sample questions, including one it should decline.", "Improve one weak answer and retest."],
      note: "Demo script, Lab 4. 1) Create a Data Agent named Readmissions Agent and add Readmissions Model as a data source, leaving out technical columns. 2) Add short instructions: the data is synthetic, report the readmission rate as a percentage, say so when a question cannot be answered, and never call a value an official CMS rating. 3) Ask the sample questions: how many eligible discharges, the overall rate, the five highest-rate facilities, the trend by calendar year, the top diagnosis categories, and whether these are real outcomes (it should say synthetic). 4) Pick one weak answer, change the model description, instructions, or a measure, then retest. 5) Add two or three approved example questions. Fallback: use the Lab 4 checkpoint agent.",
      take: ["An agent is only as good as the model beneath it.", "Change one thing, then retest."],
    },
  ];
  for (const d of demos) {
    const s = newSlide();
    s.background = { color: C.white };
    s.addShape(pptx.shapes.RECTANGLE, { x: 0, y: 0, w: 4.6, h: 7.5, fill: { color: d.color }, line: { color: d.color } });
    s.addText("DEMO", { x: 0.6, y: 0.7, w: 3.4, h: 0.4, fontFace: F.body, fontSize: 14, bold: true, charSpacing: 4, color: "FFFFFF", margin: 0 });
    s.addImage({ data: await icon(d.icon, "FFFFFF"), x: 0.6, y: 1.5, w: 1.3, h: 1.3 });
    s.addText(`Lab ${d.n}`, { x: 0.6, y: 3.2, w: 3.6, h: 0.7, fontFace: F.head, fontSize: 36, color: "FFFFFF", margin: 0 });
    s.addText(d.title, { x: 0.6, y: 3.95, w: 3.6, h: 1.4, fontFace: F.body, fontSize: 22, color: "FFFFFF", margin: 0, valign: "top" });
    s.addText("What we will show", { x: 5.3, y: 1.0, w: 7.4, h: 0.5, fontFace: F.head, fontSize: 24, color: C.ink, margin: 0 });
    for (let i = 0; i < d.points.length; i++) {
      const y = 1.9 + i * 1.35;
      s.addShape(pptx.shapes.OVAL, { x: 5.3, y, w: 0.6, h: 0.6, fill: { color: d.color }, line: { color: d.color } });
      s.addText(String(i + 1), { x: 5.3, y, w: 0.6, h: 0.6, align: "center", valign: "middle", fontFace: F.head, fontSize: 20, color: "FFFFFF", margin: 0 });
      s.addText(d.points[i], { x: 6.15, y: y - 0.1, w: 6.55, h: 0.8, fontFace: F.body, fontSize: 18, color: C.ink, margin: 0, valign: "middle" });
    }
    s.addShape(pptx.shapes.RECTANGLE, { x: 5.3, y: 6.0, w: 7.4, h: 0.75, fill: { color: C.bg }, line: { color: C.line } });
    s.addText("Then it is your turn: open the lab page and follow along.", { x: 5.5, y: 6.0, w: 7.0, h: 0.75, fontFace: F.body, fontSize: 15, color: C.gray, margin: 0, valign: "middle" });
    s.addText(String(slideNo), { x: 12.1, y: 7.05, w: 0.63, h: 0.25, fontFace: F.body, fontSize: 10, color: C.mute, align: "right", margin: 0 });
    notes(s, d.note, d.take);
  }

  // ---------------------------------------------------------------- Section 5
  section("5. Afternoon setup: Codespaces");

  // 21 Why Codespace
  {
    const s = newSlide();
    base(s, "Your workbench for the hack: a Codespace", "Afternoon setup");
    const flow = [
      [fa.FaGlobe, C.blue, "Your browser", "Nothing to install on your laptop"],
      [null, C.navy, "GitHub Codespace", "A cloud development environment, the same for everyone"],
      [fa.FaFolderOpen, C.green, "Your Fabric workspace", "The runtime and the security boundary"],
    ];
    for (let i = 0; i < 3; i++) {
      const x = 0.6 + i * 4.3;
      s.addShape(pptx.shapes.RECTANGLE, { x, y: 1.75, w: 3.5, h: 2.1, fill: { color: flow[i][1] }, line: { color: flow[i][1] } });
      if (flow[i][0]) s.addImage({ data: await icon(flow[i][0], "FFFFFF"), x: x + 0.3, y: 2.0, w: 0.6, h: 0.6 });
      else s.addImage({ data: await icon(need(si, "SiGithub"), "FFFFFF"), x: x + 0.3, y: 2.0, w: 0.6, h: 0.6 });
      s.addText(flow[i][2], { x: x + 0.3, y: 2.7, w: 3.0, h: 0.4, fontFace: F.head, fontSize: 18, color: "FFFFFF", margin: 0 });
      s.addText(flow[i][3], { x: x + 0.3, y: 3.1, w: 3.0, h: 0.65, fontFace: F.body, fontSize: 13, color: "FFFFFF", margin: 0, valign: "top" });
      if (i < 2) arrow(s, x + 3.55, 2.8, x + 4.25, 2.8, C.mute);
    }
    s.addText("Preinstalled", { x: 0.6, y: 4.2, w: 4, h: 0.4, fontFace: F.head, fontSize: 18, color: C.navy, margin: 0 });
    const tools = [
      [need(si, "SiPython"), "Python 3.12"], [need(si, "SiNodedotjs"), "Node.js 22"], [need(si, "SiGithubcopilot"), "Copilot CLI"],
      [need(si, "SiJupyter"), "Jupyter"], [need(fa, "FaTerminal"), "Azure and Fabric CLI"], [need(fa, "FaProjectDiagram"), "TMDL and Fabric MCP"],
    ];
    for (let i = 0; i < tools.length; i++) {
      const x = 0.6 + (i % 3) * 4.15;
      const y = 4.75 + Math.floor(i / 3) * 0.95;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 3.9, h: 0.75, fill: { color: C.bg }, line: { color: C.line } });
      s.addImage({ data: await icon(tools[i][0], C.navy), x: x + 0.2, y: y + 0.17, w: 0.4, h: 0.4 });
      s.addText(tools[i][1], { x: x + 0.8, y, w: 3, h: 0.75, fontFace: F.body, fontSize: 15, color: C.ink, margin: 0, valign: "middle" });
    }
    notes(s,
      "Explain why we use a Codespace: a consistent cloud environment so no one installs anything locally, with Copilot CLI, the Fabric CLI, and the Fabric and Power BI modeling MCP servers already configured. Fabric stays the runtime and the security boundary; the Codespace is the control surface. Codespaces are personal; teams collaborate through their Fabric workspace, not a shared running Codespace.",
      ["Same tools for everyone, nothing to install.", "Fabric remains the security boundary."]);
  }

  // 22 Codespace setup steps
  {
    const s = newSlide();
    base(s, "Open your Codespace: about 10 minutes", "Afternoon setup");
    const steps = [
      "Open the Codespace from the link your facilitator shares and wait for setup to finish.",
      "Open Fabric Explorer from the Activity Bar. Sign in and choose the workshop tenant.",
      "Run Tasks: Run Task, then Fabric: Sign in, and complete the device-code prompt in your browser.",
      "Open a terminal with the Copilot CLI profile and ask it a simple question.",
      "Confirm your team workspace appears and is the only one you can change.",
    ];
    steps.forEach((t, i) => stepRow(s, i + 1, 0.6, 1.75 + i * 0.98, 7.4, t, [C.blue, C.teal, C.green, C.purple, C.orange][i]));
    s.addShape(pptx.shapes.RECTANGLE, { x: 8.5, y: 1.7, w: 4.2, h: 4.9, fill: { color: C.navy }, line: { color: C.navy } });
    s.addImage({ data: await icon(need(si, "SiGithub"), "FFFFFF"), x: 8.8, y: 1.95, w: 0.55, h: 0.55 });
    s.addText("Codespace repository", { x: 9.55, y: 1.95, w: 3, h: 0.55, fontFace: F.head, fontSize: 16, color: C.white, margin: 0, valign: "middle" });
    s.addText("github.com/softcraftsman/fabric_workshop_codespace", { x: 8.8, y: 2.75, w: 3.7, h: 0.8, fontFace: F.body, fontSize: 14, color: "9CC9F0", margin: 0, valign: "top" });
    s.addText("Setup notes", { x: 8.8, y: 3.7, w: 3.7, h: 0.4, fontFace: F.head, fontSize: 16, color: C.white, margin: 0 });
    s.addText(bullets(["Use your own GitHub account", "Copilot access is required", "A 2-core, 8 GB machine is enough"], 14, "DCEBF7"), {
      x: 8.8, y: 4.15, w: 3.7, h: 2.2, fontFace: F.body, margin: 0, valign: "top",
    });
    notes(s,
      "Share the Codespace link, then walk the five steps live once. Organizer prerequisites: Codespaces and Copilot are enabled for participants, the machine type is at least 2 cores, 8 GB RAM and 16 GB storage, extension marketplace and ghcr.io access are allowed, and a prebuild has been run so startup is fast. Add screenshots from the target tenant to steps 2 and 3. Reopen any terminal that was already open when you signed in.",
      ["Five steps, about ten minutes, then you are ready to build.", "Sign in once and every new terminal is authenticated."]);
  }

  // 23 Safety loop
  {
    const s = newSlide();
    base(s, "Working safely with AI in the Codespace", "Afternoon setup");
    const loop = ["Inspect", "Confirm the target", "Propose the smallest change", "Review the definition", "Save and validate"];
    const sub = ["Explain the existing item", "Workspace, item name, item type", "Not a rewrite", "Read the full result", "Check it in Fabric"];
    for (let i = 0; i < 5; i++) {
      const x = 0.6 + i * 2.45;
      s.addShape(pptx.shapes.OVAL, { x: x + 0.55, y: 1.9, w: 1.1, h: 1.1, fill: { color: C.blue }, line: { color: C.blue } });
      s.addText(String(i + 1), { x: x + 0.55, y: 1.9, w: 1.1, h: 1.1, align: "center", valign: "middle", fontFace: F.head, fontSize: 32, color: C.white, margin: 0 });
      s.addText(loop[i], { x, y: 3.2, w: 2.2, h: 0.8, align: "center", valign: "top", fontFace: F.head, fontSize: 16, color: C.ink, margin: 0 });
      s.addText(sub[i], { x, y: 4.0, w: 2.2, h: 0.7, align: "center", valign: "top", fontFace: F.body, fontSize: 13, color: C.gray, margin: 0 });
      if (i < 4) arrow(s, x + 1.75, 2.45, x + 2.45, 2.45, C.mute);
    }
    s.addShape(pptx.shapes.RECTANGLE, { x: 0.6, y: 5.2, w: 12.1, h: 1.45, fill: { color: C.orangeLt }, line: { color: C.orangeLt } });
    s.addImage({ data: await icon(need(fa, "FaExclamationTriangle"), C.orange), x: 0.9, y: 5.65, w: 0.55, h: 0.55 });
    s.addText("Copilot instructions are guardrails. Your Fabric permissions are the real boundary. Never change an item in a workspace that is not yours.", {
      x: 1.75, y: 5.2, w: 10.7, h: 1.45, fontFace: F.body, fontSize: 17, color: C.ink, margin: 0, valign: "middle",
    });
    notes(s,
      "Before any modification, the agent should identify and state the workspace, item name, item type, and proposed change, and the participant confirms. Point to the safety and recovery guidance in the codespace repository for operational controls. Governed workspaces are read-only for participants through Fabric permissions, not through instructions alone.",
      ["Check twice, change once.", "Permissions in Fabric are the real boundary."]);
  }

  // 24 Codespace troubleshooting
  {
    const s = newSlide();
    base(s, "Codespace troubleshooting", "Afternoon setup");
    const rows = [
      [th("Symptom"), th("Try this")],
      ["Sign-in loops or fails", "Use a private browser window and the workshop account"],
      ["Terminal is not authenticated", "Close it and open a new terminal after you sign in"],
      ["Copilot CLI does not respond", "Run its sign-in prompt again in the terminal"],
      ["An extension is missing", "Reload the window, then tell a facilitator"],
      ["Codespace is slow to start", "Wait for setup to finish. The first launch installs tools"],
    ];
    s.addTable(rows, tableOpts({ x: 0.6, y: 1.75, w: 12.1, colW: [4.2, 7.9], rowH: 0.68, fontSize: 15 }));
    notes(s,
      "Most fixes are a re-login or reopening the terminal. If a participant cannot get a Codespace working within a few minutes, pair them with a neighbor and have a facilitator follow up while the team starts building in Fabric.",
      ["Most fixes are a re-login or a reopened terminal.", "A teammate can bridge any short delay."]);
  }

  // ---------------------------------------------------------------- Section 6
  section("6. Open hack");

  // 25 Hack format
  {
    const s = newSlide();
    base(s, "Hack format and your team workspace", "Open hack");
    s.addText("Six teams. One challenge each. Each team gets a Contributor workspace with Git integration, Build on the shared models, and read access to Gold.", {
      x: 0.6, y: 1.6, w: 12.1, h: 0.8, fontFace: F.body, fontSize: 16, color: C.gray, margin: 0, valign: "top",
    });
    await card(s, 0.6, 2.7, 5.95, 3.6, {
      icon: need(fa, "FaPlay"), color: C.blue, title: "Starter path",
      body: "Connect a thin report or Data Agent to Shared Foundation.\nBest when you want to focus on report, agent, or Fabric IQ skills without rebuilding the model.", titleSize: 20, bodySize: 15,
    });
    await card(s, 6.75, 2.7, 5.95, 3.6, {
      icon: need(fa, "FaRocket"), color: C.teal, title: "Advanced path",
      body: "Build a team-owned Direct Lake model over your fact and the shared dimensions.\nBest when semantic-model design is part of your learning goal. Keep the shared grains, keys, provenance, and CMS definitions.", titleSize: 20, bodySize: 15,
    });
    notes(s,
      "Teams pick the path that matches what they want to learn. The advanced path must preserve the shared table grains, keys, provenance, and CMS definitions. Workspace names to share: AMC Readmissions, AMC Mortality, AMC Patient Experience, AMC Safety, AMC Preventive Care, and AMC Access and Effectiveness.",
      ["Pick the path that matches what you want to learn.", "Your workspace is yours; shared ones are read-only."]);
  }

  // 26 Six challenges
  {
    const s = newSlide();
    base(s, "The six challenges", "Open hack");
    const ch = [
      [fa.FaUndo, C.blue, "Readmissions", "quality.fact_readmission", "What drives readmissions?"],
      [fa.FaHeartbeat, C.red, "Mortality", "quality.fact_mortality", "What drives observed-to-expected mortality?"],
      [fa.FaCommentDots, C.teal, "Patient Experience", "quality.fact_hcahps", "Which experience dimensions are declining?"],
      [fa.FaShieldAlt, C.orange, "Safety", "quality.fact_patient_safety", "Which safety events are emerging?"],
      [fa.FaStethoscope, C.green, "Preventive Care", "quality.fact_preventive_care", "Which populations have open care gaps?"],
      [fa.FaCalendarCheck, C.purple, "Access and Effectiveness", "quality.fact_access_effectiveness", "Where do waits and referrals break down?"],
    ];
    for (let i = 0; i < 6; i++) {
      const x = 0.6 + (i % 3) * 4.15;
      const y = 1.7 + Math.floor(i / 3) * 2.6;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 3.9, h: 2.35, fill: { color: C.white }, line: { color: C.line }, shadow: shadow() });
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 3.9, h: 0.09, fill: { color: ch[i][1] }, line: { color: ch[i][1] } });
      await badge(s, ch[i][0], x + 0.25, y + 0.3, 0.6, ch[i][1]);
      s.addText(ch[i][2], { x: x + 1.05, y: y + 0.3, w: 2.7, h: 0.6, fontFace: F.head, fontSize: 16, color: C.ink, margin: 0, valign: "middle" });
      s.addText(ch[i][3], { x: x + 0.25, y: y + 1.05, w: 3.5, h: 0.35, fontFace: "Consolas", fontSize: 11, color: C.gray, margin: 0 });
      s.addText(ch[i][4], { x: x + 0.25, y: y + 1.5, w: 3.5, h: 0.7, fontFace: F.body, fontSize: 14, color: C.ink, margin: 0, valign: "top" });
    }
    notes(s,
      "Each team owns the analytical and experiential layer for its domain; the examples are starting points. The Mortality expected value comes from a demonstration risk model and must not be described as a validated clinical risk adjustment. Preventive Care is valuable but is not a separate group in the CMS Overall Hospital Quality Star Rating, so applicable official measures should be mapped to their CMS group. Detailed suggestions for each domain are on the open hack challenges page.",
      ["Every team has a clear question and its own fact table.", "The examples are starting points, not requirements."]);
  }

  // 27 Build sequence
  {
    const s = newSlide();
    base(s, "Suggested build sequence", "Open hack");
    const st = [
      "Inspect your fact and its grain", "Connect to the shared model or build your own", "Reconcile baseline counts", "Define your question and success metric",
      "Build one trustworthy view before adding AI", "Add one new Fabric capability", "Document assumptions and provenance", "Prepare a repeatable demo",
    ];
    const cols = [C.blue, C.blue, C.teal, C.teal, C.green, C.green, C.purple, C.purple];
    st.forEach((t, i) => {
      const x = 0.6 + (i % 4) * 3.08;
      const y = 1.8 + Math.floor(i / 4) * 2.55;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 2.9, h: 2.2, fill: { color: cols[i] }, line: { color: cols[i] } });
      s.addText(String(i + 1), { x: x + 0.25, y: y + 0.15, w: 1, h: 0.8, fontFace: F.head, fontSize: 40, color: "FFFFFF", margin: 0 });
      s.addText(t, { x: x + 0.25, y: y + 1.0, w: 2.45, h: 1.1, fontFace: F.body, fontSize: 15, color: "FFFFFF", margin: 0, valign: "top" });
    });
    s.addText("Trust first, AI second, demo last.", { x: 0.6, y: 6.6, w: 12.1, h: 0.4, fontFace: F.head, fontSize: 16, color: C.navy, margin: 0 });
    notes(s,
      "Use the labs as the reference for steps 1 to 3. Steps 5 and 6 are where teams add their own value: one trustworthy analytical view first, then one new Fabric capability such as an agent, an ontology extension, a notebook function, or an experiment. Remind teams to commit their work to Git as they go.",
      ["Trust first, AI second, demo last.", "Commit your work to Git as you go."]);
  }

  // 28 What good looks like
  {
    const s = newSlide();
    base(s, "What good looks like", "Open hack");
    const items = [
      "Counts reconcile with the Gold table",
      "Rates show their numerator and denominator",
      "Real and synthetic values are labeled and visually distinct",
      "CMS labels are exact: Published, Demo Calculated, Demo Scenario",
      "Provider analysis is not an individual performance review",
      "Reporting period filters are visible",
      "The demo works from a clean browser session",
      "Source changes are committed to Git",
    ];
    const check = await icon(need(fa, "FaCheckCircle"), C.green);
    items.forEach((t, i) => {
      const x = 0.6 + (i % 2) * 6.15;
      const y = 1.75 + Math.floor(i / 2) * 1.2;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 5.95, h: 1.0, fill: { color: C.greenLt }, line: { color: C.greenLt } });
      s.addImage({ data: check, x: x + 0.25, y: y + 0.25, w: 0.5, h: 0.5 });
      s.addText(t, { x: x + 1.0, y, w: 4.85, h: 1.0, fontFace: F.body, fontSize: 15, color: C.ink, margin: 0, valign: "middle" });
    });
    notes(s,
      "These are also the criteria for the demos. Add the judging criteria and any prizes you want to announce. Every published measure should have a name, description, grain, numerator, denominator, exclusions, directionality, provenance, owner, and status; the template is in the appendix.",
      ["These checks are what a good demo is judged on.", "Synthetic and real data stay separate."]);
  }

  // 29 Foundry stretch
  {
    const s = newSlide();
    base(s, "Optional stretch: Foundry and agents", "Open hack");
    const fl = [
      [fa.FaCode, C.blue, "Notebook or agent", "Your team's item in Fabric"],
      [fa.FaCloud, C.purple, "Shared Foundry project", "One project and one model deployment for all teams"],
      [fa.FaRobot, C.teal, "Your agent", "Calls the model and a Data Agent for answers"],
    ];
    for (let i = 0; i < 3; i++) {
      const x = 0.6 + i * 4.3;
      await card(s, x, 1.9, 3.7, 2.6, { icon: fl[i][0], color: fl[i][1], title: fl[i][2], body: fl[i][3], titleSize: 17, bodySize: 14 });
      if (i < 2) arrow(s, x + 3.75, 3.2, x + 4.25, 3.2, C.mute);
    }
    s.addText(bullets([
      "Start only after you have a working base from the labs.",
      "Ask a facilitator for the project endpoint, model deployment name, and role assignment.",
      "Keep the same labeling and provenance rules in any agent you build.",
    ], 16), { x: 0.6, y: 4.95, w: 12.1, h: 1.7, fontFace: F.body, margin: 0, valign: "top" });
    notes(s,
      "Foundry is a stretch goal for teams that finish early. Before the event, create the shared Foundry project and model deployment, grant participants the Azure AI User role, and have the endpoint and deployment name ready to share. Build and test a sample Foundry agent against at least one Data Agent. Confirm with the target tenant that the capability is available.",
      ["Foundry is a stretch after you have a working base.", "The same provenance rules apply to agents."]);
  }

  // 30 Demos and close
  {
    const s = newSlide();
    s.background = { color: C.navy };
    s.addText("DEMOS AND CLOSE", { x: 0.6, y: 0.5, w: 8, h: 0.3, fontFace: F.body, fontSize: 12, bold: true, color: "9CC9F0", charSpacing: 3, margin: 0 });
    s.addText("Show it working, then say what you would do next", { x: 0.6, y: 0.85, w: 12.1, h: 0.9, fontFace: F.head, fontSize: 30, color: C.white, margin: 0, valign: "top" });
    s.addText("5", { x: 0.6, y: 2.0, w: 2.2, h: 1.6, fontFace: F.head, fontSize: 110, color: "FFB900", margin: 0 });
    s.addText("minutes per team", { x: 0.6, y: 3.6, w: 2.6, h: 0.5, fontFace: F.body, fontSize: 16, color: "DCEBF7", margin: 0 });
    const q = [
      "The problem you chose", "The Fabric items you created", "The data and measures you used",
      "The insight or decision enabled", "How provenance and limits are shown", "What you would build next",
    ];
    q.forEach((t, i) => {
      const x = 3.9 + (i % 2) * 4.45;
      const y = 2.0 + Math.floor(i / 2) * 1.35;
      s.addShape(pptx.shapes.RECTANGLE, { x, y, w: 4.25, h: 1.15, fill: { color: "163A5F" }, line: { color: "2A5580" } });
      s.addText(String(i + 1), { x: x + 0.2, y, w: 0.6, h: 1.15, fontFace: F.head, fontSize: 28, color: "FFB900", margin: 0, valign: "middle" });
      s.addText(t, { x: x + 0.85, y, w: 3.3, h: 1.15, fontFace: F.body, fontSize: 15, color: C.white, margin: 0, valign: "middle" });
    });
    s.addText("Each demo shows one report or experience, one reusable model or artifact, and one agent, ontology extension, or notebook function.", {
      x: 0.6, y: 6.25, w: 12.1, h: 0.6, fontFace: F.body, fontSize: 14, color: "9CC9F0", margin: 0, valign: "top",
    });
    s.addText(String(slideNo), { x: 12.1, y: 7.05, w: 0.63, h: 0.25, fontFace: F.body, fontSize: 10, color: "9CC9F0", align: "right", margin: 0 });
    notes(s,
      "Keep demos to about five minutes per team and leave ten minutes for the close. Add the judging criteria, prizes, and how winners are chosen before presenting. Each team demo contract: one report or user experience, one reusable semantic or analytical artifact, a concise set of reviewed findings, one machine-consumable capability such as an agent or ontology extension, and a list of assumptions, limitations, and provenance. Close by thanking teams and pointing to the workshop site for the materials.",
      ["Show it working, then say what you would do next.", "Be clear about assumptions and provenance."]);
  }

  // ---------------------------------------------------------------- Section 7
  section("7. Appendix");

  // A1 Links
  {
    const s = newSlide();
    base(s, "Appendix: links and resources", "Appendix");
    const rows = [
      [th("Resource"), th("Where")],
      ["Workshop pages", "softcraftsman.github.io/fabric-workshop"],
      ["Codespace repository", "github.com/softcraftsman/fabric_workshop_codespace"],
      ["Microsoft Fabric", "app.fabric.microsoft.com"],
      ["CMS Overall Hospital Quality Star Rating", "qualitynet.cms.gov/inpatient/public-reporting/overall-ratings/resources"],
      ["CMS Provider Data Catalog", "data.cms.gov/provider-data"],
    ];
    s.addTable(rows, tableOpts({ x: 0.6, y: 1.75, w: 12.1, colW: [4.6, 7.5], rowH: 0.62, fontSize: 14 }));
    s.addImage({ path: pbi, x: 0.6, y: 5.7, w: 0.7, h: 0.7 });
    s.addImage({ path: copilotLogo, x: 1.55, y: 5.7, w: 0.8, h: 0.7 });
    s.addImage({ data: await icon(need(si, "SiGithub"), C.ink), x: 2.6, y: 5.7, w: 0.7, h: 0.7 });
    notes(s, "Leave this slide up during breaks. Add the help channel, facilitator names, and Wi-Fi details for the event.", ["Everything you need is at the workshop pages link."]);
  }

  // A2 Measure metadata
  {
    const s = newSlide();
    base(s, "Appendix: measure metadata template", "Appendix");
    const rows = [
      [th("Field"), th("Requirement")],
      ["Name", "Unique, business-readable"],
      ["Description", "What the measure means"],
      ["Grain", "The level at which it is valid"],
      ["Numerator and denominator", "Included records, and the eligible population"],
      ["Exclusions", "Explicit exclusions"],
      ["Directionality", "Higher, lower, or target is better"],
      ["Provenance", "CMS, Synthea, synthetic supplemental, or derived"],
      ["Owner and status", "Responsible team; experimental, reviewed, or approved"],
    ];
    s.addTable(rows, tableOpts({ x: 0.6, y: 1.65, w: 12.1, colW: [4.2, 7.9], rowH: 0.52, fontSize: 14 }));
    notes(s, "Every published measure should carry this metadata. A measure is promoted into a certified shared model only when it has a clear definition, a documented numerator and denominator, correct provenance, validation across facilities and periods, and a unique name.", ["Document every measure you publish."]);
  }

  await pptx.writeFile({ fileName: OUT });
  console.log("Wrote", OUT, "slides:", slideNo);
}

build().catch((e) => { console.error(e); process.exit(1); });
