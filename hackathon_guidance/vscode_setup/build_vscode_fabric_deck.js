const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
// The theme used to be required from one author's OneDrive profile, so this
// deck could only be built on that machine.
const { C, FONT, cardShadow, subtleShadow } = require("../shared/theme.js");

const pptx = new pptxgen();
pptx.layout = "LAYOUT_16x9";
pptx.author = "Multi-AMC Data & AI Hackathon";
pptx.company = "Multi-AMC";
pptx.subject = "Local VS Code setup for GitHub Copilot and Microsoft Fabric";
pptx.title = "Prepare VS Code for GitHub Copilot and Microsoft Fabric";
pptx.lang = "en-US";
pptx.theme = { headFontFace: FONT.heading, bodyFontFace: FONT.body, lang: "en-US" };

const ROOT = __dirname;
const IMG = path.join(ROOT, "images");
const OUT = path.join(ROOT, "Multi-AMC_VSCode_Fabric_Setup_v1.pptx");
// Optional decoration. The icon used to be an absolute path into another
// author's profile, which crashed the build everywhere else.
const FABRIC_ICON = path.join(IMG, "fabric.png");
const HAS_FABRIC_ICON = fs.existsSync(FABRIC_ICON);
const TOTAL = 17;

const X = {
  navy: C.navy,
  blue: C.darkBlue,
  teal: C.teal,
  mint: C.mint,
  green: C.fabric,
  greenDk: C.fabricDk,
  greenLt: C.fabricLt,
  light: C.light,
  offWhite: C.offWhite,
  white: C.white,
  ink: C.charcoal,
  gray: C.gray,
  lightGray: C.lightGray,
  gold: C.accent,
  red: C.red,
  purple: "6857A6",
};

function footer(slide, n, dark = false) {
  slide.addText("Multi-AMC Data & AI Hackathon", {
    x: 0.34, y: 5.33, w: 4.2, h: 0.14, margin: 0,
    fontFace: FONT.body, fontSize: 7.5, color: dark ? "A9D8D4" : X.gray,
  });
  slide.addText(`${n} / ${TOTAL}`, {
    x: 9.15, y: 5.32, w: 0.5, h: 0.14, margin: 0,
    fontFace: FONT.body, fontSize: 7.5, color: dark ? "A9D8D4" : X.gray, align: "right",
  });
}

function title(slide, text, kicker, n, dark = false) {
  if (kicker) {
    slide.addText(kicker.toUpperCase(), {
      x: 0.48, y: 0.25, w: 4.8, h: 0.18, margin: 0,
      fontFace: FONT.body, fontSize: 8.5, bold: true, charSpacing: 1.4,
      color: dark ? X.mint : X.teal,
    });
  }
  slide.addText(text, {
    x: 0.48, y: 0.53, w: 8.95, h: 0.48, margin: 0,
    fontFace: FONT.heading, fontSize: 25, bold: true,
    color: dark ? X.white : X.navy, fit: "shrink",
  });
  footer(slide, n, dark);
}

function notes(slide, text) {
  slide.addNotes(text);
}

function circle(slide, x, y, size, fill, text, fontSize = 15) {
  slide.addShape(pptx.ShapeType.ellipse, {
    x, y, w: size, h: size,
    fill: { color: fill }, line: { color: fill, transparency: 100 },
  });
  slide.addText(text, {
    x, y: y + size * 0.26, w: size, h: size * 0.38, margin: 0,
    fontFace: FONT.body, fontSize, bold: true, color: X.white, align: "center",
  });
}

function pill(slide, x, y, w, text, fill, color = X.white) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x, y, w, h: 0.28, rectRadius: 0.06,
    fill: { color: fill }, line: { color: fill, transparency: 100 },
  });
  slide.addText(text, {
    x: x + 0.05, y: y + 0.065, w: w - 0.1, h: 0.13, margin: 0,
    fontFace: FONT.body, fontSize: 7.5, bold: true, color, align: "center", fit: "shrink",
  });
}

function card(slide, x, y, w, h, heading, body, accent, icon) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.08,
    fill: { color: X.white }, line: { color: "D8E2EA", width: 0.7 },
    shadow: cardShadow(),
  });
  circle(slide, x + 0.22, y + 0.22, 0.42, accent, icon, icon.length > 2 ? 9 : 13);
  slide.addText(heading, {
    x: x + 0.78, y: y + 0.24, w: w - 1.0, h: 0.3, margin: 0,
    fontFace: FONT.heading, fontSize: 15, bold: true, color: X.navy, fit: "shrink",
  });
  slide.addText(body, {
    x: x + 0.24, y: y + 0.82, w: w - 0.48, h: h - 1.02, margin: 0,
    fontFace: FONT.body, fontSize: 10.5, color: X.ink, valign: "top", fit: "shrink",
  });
}

function bulletText(slide, items, x, y, w, h, opts = {}) {
  slide.addText(items.map((text, i) => ({
    text,
    options: { bullet: true, breakLine: i < items.length - 1 },
  })), {
    x, y, w, h, margin: 0,
    fontFace: FONT.body, fontSize: opts.fontSize || 11.5,
    color: opts.color || X.ink, paraSpaceAfterPt: opts.space || 10,
    breakLine: false, fit: "shrink",
  });
}

function numberRow(slide, n, heading, body, x, y, accent, w = 4.0, dark = false) {
  circle(slide, x, y, 0.42, accent, String(n), 12);
  slide.addText(heading, {
    x: x + 0.58, y: y + 0.01, w: w - 0.58, h: 0.2, margin: 0,
    fontFace: FONT.body, fontSize: 11.5, bold: true, color: dark ? X.white : X.navy,
  });
  slide.addText(body, {
    x: x + 0.58, y: y + 0.29, w: w - 0.58, h: 0.32, margin: 0,
    fontFace: FONT.body, fontSize: 9.2, color: dark ? "BFE9E4" : X.gray, fit: "shrink",
  });
}

function codeBox(slide, x, y, w, h, lines, label, fontSize = 9.1) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.06,
    fill: { color: "101923" }, line: { color: "2B3D4F", width: 0.8 },
    shadow: subtleShadow(),
  });
  if (label) pill(slide, x + 0.18, y + 0.15, 1.25, label, X.teal);
  slide.addText(lines, {
    x: x + 0.22, y: y + (label ? 0.58 : 0.24), w: w - 0.44, h: h - (label ? 0.75 : 0.42),
    margin: 0, fontFace: "Consolas", fontSize, color: "D9F5F1",
    breakLine: false, fit: "shrink",
  });
}

// 1
{
  const s = pptx.addSlide();
  s.background = { color: X.navy };
  s.addShape(pptx.ShapeType.ellipse, {
    x: 7.4, y: -1.2, w: 4.1, h: 4.1,
    fill: { color: X.teal, transparency: 45 }, line: { color: X.teal, transparency: 100 },
  });
  s.addShape(pptx.ShapeType.ellipse, {
    x: 8.1, y: 0.75, w: 1.45, h: 1.45,
    fill: { color: X.green }, line: { color: X.green, transparency: 100 },
  });
  if (HAS_FABRIC_ICON) {
    s.addImage({ path: FABRIC_ICON, x: 8.46, y: 1.1, w: 0.73, h: 0.73, altText: "Microsoft Fabric icon" });
  }
  s.addText("PARTICIPANT SETUP GUIDE", {
    x: 0.62, y: 0.7, w: 4.2, h: 0.22, margin: 0,
    fontFace: FONT.body, fontSize: 11, bold: true, charSpacing: 2.4, color: X.mint,
  });
  s.addText("Prepare VS Code for\nGitHub Copilot + Fabric", {
    x: 0.62, y: 1.32, w: 6.8, h: 1.4, margin: 0,
    fontFace: FONT.heading, fontSize: 34, bold: true, color: X.white, fit: "shrink",
  });
  s.addText("Windows and macOS • local authoring • team-owned Fabric items", {
    x: 0.64, y: 3.15, w: 6.8, h: 0.35, margin: 0,
    fontFace: FONT.body, fontSize: 15, color: "BFE9E4",
  });
  pill(s, 0.64, 4.05, 1.42, "GITHUB COPILOT", X.purple);
  pill(s, 2.23, 4.05, 1.42, "FABRIC MCP", X.teal);
  pill(s, 3.82, 4.05, 1.65, "TEAM WORKSPACE", X.green);
  footer(s, 1, true);
  notes(s, "Prepare Visual Studio Code on Windows or macOS to use GitHub Copilot, Fabric workspace tools, and Fabric MCP. This is a development cockpit, not a replacement for the Fabric portal.");
}

// 2
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  s.addImage({
    path: path.join(IMG, "local-development-flow.png"),
    x: 0, y: 0.28, w: 10, h: 5.625,
    altText: "Local VS Code development flow showing team workspace write access and shared platform read access",
  });
  s.addText("ENVIRONMENT", {
    x: 0.48, y: 0.12, w: 2.0, h: 0.16, margin: 0,
    fontFace: FONT.body, fontSize: 8.5, bold: true, charSpacing: 1.4, color: X.teal,
  });
  footer(s, 2);
  notes(s, "Participants consume the governed platform and create their own items in separate team workspaces. Git is optional for team-owned source. Fabric permissions—not Git—connect users to shared resources.");
}

// 3
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "What you need before the session", "Prerequisites", 3);
  card(s, 0.55, 1.3, 2.75, 3.55, "Accounts", "GitHub account with Copilot access\n\nMicrosoft Entra account with Fabric access\n\nMFA and organization policy approval", X.purple, "ID");
  card(s, 3.62, 1.3, 2.75, 3.55, "Fabric access", "Contributor on the team workspace\n\nBuild on shared semantic models\n\nRead access to approved Gold data and ontology", X.green, "F");
  card(s, 6.69, 1.3, 2.75, 3.55, "Local software", "Current VS Code and browser\n\nPython 3.11+ for local Python work\n\nGit only for team source\n\nNode 20+ only for npm-based MCP", X.teal, "PC");
  notes(s, "Do not install every possible runtime. Install only what the team’s selected Fabric item needs. The recommended Fabric MCP extension does not require Node.js.");
}

// 4
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  title(s, "Install the desktop tools", "Windows and macOS", 4);
  s.addShape(pptx.ShapeType.roundRect, {
    x: 0.58, y: 1.35, w: 4.15, h: 3.32, rectRadius: 0.08,
    fill: { color: "E8F0FB" }, line: { color: X.blue, width: 1.2 },
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 5.27, y: 1.35, w: 4.15, h: 3.32, rectRadius: 0.08,
    fill: { color: "EDF8F4" }, line: { color: X.green, width: 1.2 },
  });
  circle(s, 0.92, 1.72, 0.6, X.blue, "W", 18);
  circle(s, 5.61, 1.72, 0.6, X.green, "M", 18);
  s.addText("Windows", { x: 1.72, y: 1.82, w: 2.2, h: 0.28, margin: 0, fontFace: FONT.heading, fontSize: 18, bold: true, color: X.navy });
  s.addText("macOS", { x: 6.41, y: 1.82, w: 2.2, h: 0.28, margin: 0, fontFace: FONT.heading, fontSize: 18, bold: true, color: X.navy });
  bulletText(s, [
    "Install VS Code from the approved software source",
    "Add code to PATH during setup",
    "Install Git for Windows only when needed",
    "Install approved Python when needed",
  ], 0.94, 2.55, 3.45, 1.75, { fontSize: 11 });
  bulletText(s, [
    "Move VS Code into /Applications",
    "Run Shell Command: Install 'code' in PATH",
    "Install Git or Command Line Tools only when needed",
    "Install Python through the approved package source",
  ], 5.63, 2.55, 3.45, 1.68, { fontSize: 10.6 });
  s.addText("Restart the terminal after changing PATH.", {
    x: 2.65, y: 4.82, w: 4.7, h: 0.24, margin: 0,
    fontFace: FONT.body, fontSize: 11.5, bold: true, color: X.teal, align: "center",
  });
  notes(s, "Managed AMC devices may require Software Center, Company Portal, or administrator approval. Publish local organizational instructions before the event.");
}

// 5
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "Install the core extension set", "VS Code extensions", 5);
  const extensions = [
    ["GitHub Copilot", "GitHub.copilot", "Suggestions and Copilot capabilities", X.purple],
    ["Copilot Chat", "GitHub.copilot-chat", "Chat, edit, and Agent modes", X.purple],
    ["Microsoft Fabric", "fabric.vscode-fabric", "Workspace and item management", X.green],
    ["Fabric MCP Server", "fabric.vscode-fabric-mcp-server", "Fabric tools in Agent mode", X.teal],
    ["Python", "ms-python.python", "Python language support", X.blue],
    ["Jupyter", "ms-toolsai.jupyter", "Notebook authoring and kernels", X.blue],
    ["TMDL", "analysis-services.TMDL", "Semantic-model definition support", X.gold],
  ];
  extensions.forEach((e, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = 0.55 + col * 4.65;
    const y = 1.22 + row * 0.93;
    s.addShape(pptx.ShapeType.roundRect, {
      x, y, w: 4.25, h: 0.72, rectRadius: 0.05,
      fill: { color: X.white }, line: { color: "D4E0E8", width: 0.6 },
    });
    s.addShape(pptx.ShapeType.rect, { x, y, w: 0.12, h: 0.72, fill: { color: e[3] }, line: { color: e[3], transparency: 100 } });
    s.addText(e[0], { x: x + 0.3, y: y + 0.12, w: 1.35, h: 0.18, margin: 0, fontFace: FONT.body, fontSize: 10.5, bold: true, color: X.navy, fit: "shrink" });
    s.addText(e[1], { x: x + 1.72, y: y + 0.12, w: 2.15, h: 0.18, margin: 0, fontFace: "Consolas", fontSize: 7.7, color: e[3], fit: "shrink" });
    s.addText(e[2], { x: x + 0.3, y: y + 0.42, w: 3.55, h: 0.16, margin: 0, fontFace: FONT.body, fontSize: 8.2, color: X.gray, fit: "shrink" });
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 5.2, y: 4.01, w: 4.25, h: 0.72, rectRadius: 0.05,
    fill: { color: "FFF7E4" }, line: { color: X.gold, width: 0.8 },
  });
  s.addText("OPTIONAL", { x: 5.48, y: 4.13, w: 0.7, h: 0.16, margin: 0, fontFace: FONT.body, fontSize: 8, bold: true, color: X.gold });
  s.addText("Power BI Modeling MCP • SQL Server • GitHub Pull Requests", {
    x: 6.25, y: 4.12, w: 2.88, h: 0.19, margin: 0,
    fontFace: FONT.body, fontSize: 8.7, bold: true, color: X.navy, fit: "shrink",
  });
  s.addText("Install optional extensions only when the team’s planned artifact needs them.", {
    x: 5.48, y: 4.43, w: 3.55, h: 0.16, margin: 0, fontFace: FONT.body, fontSize: 7.8, color: X.gray,
  });
  notes(s, "The Microsoft Fabric extension and Fabric MCP Server are different extensions. Install both. Use Microsoft- or GitHub-published extensions for the core workflow; review community extensions before use.");
}

// 6
{
  const s = pptx.addSlide();
  s.background = { color: X.navy };
  title(s, "Install from the terminal", "Repeatable setup", 6, true);
  codeBox(s, 0.62, 1.35, 5.9, 3.35,
`code --install-extension GitHub.copilot
code --install-extension GitHub.copilot-chat
code --install-extension fabric.vscode-fabric
code --install-extension fabric.vscode-fabric-mcp-server
code --install-extension ms-python.python
code --install-extension ms-toolsai.jupyter
code --install-extension analysis-services.TMDL`, "CORE", 10.8);
  s.addShape(pptx.ShapeType.roundRect, {
    x: 6.78, y: 1.35, w: 2.58, h: 1.5, rectRadius: 0.08,
    fill: { color: "183955" }, line: { color: X.teal, width: 1 },
  });
  s.addText("Optional", { x: 7.05, y: 1.7, w: 1.6, h: 0.25, margin: 0, fontFace: FONT.heading, fontSize: 17, bold: true, color: X.white });
  s.addText("analysis-services.powerbi-modeling-mcp", {
    x: 7.05, y: 2.13, w: 1.98, h: 0.16, margin: 0, fontFace: "Consolas", fontSize: 6.2, color: "BFE9E4", fit: "shrink",
  });
  s.addText("ms-mssql.mssql", {
    x: 7.05, y: 2.4, w: 1.98, h: 0.16, margin: 0, fontFace: "Consolas", fontSize: 7.4, color: "BFE9E4",
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 6.78, y: 3.15, w: 2.58, h: 1.55, rectRadius: 0.08,
    fill: { color: "183955" }, line: { color: X.green, width: 1 },
  });
  s.addText("Then verify", { x: 7.05, y: 3.49, w: 1.75, h: 0.25, margin: 0, fontFace: FONT.heading, fontSize: 17, bold: true, color: X.white });
  bulletText(s, ["Restart VS Code", "Open Extensions", "Confirm required extensions are enabled"], 7.05, 3.92, 1.85, 0.55, { fontSize: 8.5, color: "D9F5F1", space: 4 });
  notes(s, "Terminal installation makes the Windows and macOS process nearly identical and avoids similarly named extensions.");
}

// 7
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  s.addImage({
    path: path.join(IMG, "auth-and-permissions.png"),
    x: 0, y: 0.28, w: 10, h: 5.625,
    altText: "Separate GitHub and Microsoft Fabric authentication paths",
  });
  s.addText("AUTHENTICATION", {
    x: 0.48, y: 0.12, w: 2.2, h: 0.16, margin: 0,
    fontFace: FONT.body, fontSize: 8.5, bold: true, charSpacing: 1.4, color: X.teal,
  });
  footer(s, 7);
  notes(s, "GitHub authentication grants Copilot capabilities. Microsoft Entra authentication grants Fabric tenant and workspace access. Many apparent extension problems are actually identity or tenant mismatches.");
}

// 8
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "Verify access before you build", "Permission check", 8);
  const rows = [
    ["Team workspace", "Contributor", "Create a small item"],
    ["Shared semantic models", "Read + Build", "Create or open a thin report"],
    ["Shared ontology", "Read", "Browse the graph"],
    ["Approved Gold resources", "Read", "Query approved data"],
    ["Governed platform workspaces", "Participant use only", "Do not modify"],
  ];
  s.addShape(pptx.ShapeType.roundRect, {
    x: 0.62, y: 1.3, w: 8.76, h: 3.42, rectRadius: 0.06,
    fill: { color: X.white }, line: { color: "D5E1E8", width: 0.7 }, shadow: subtleShadow(),
  });
  const xs = [0.9, 4.0, 6.2];
  ["Resource", "Expected access", "Proof"].forEach((h, i) => s.addText(h, {
    x: xs[i], y: 1.58, w: i === 0 ? 2.6 : i === 1 ? 1.8 : 2.45, h: 0.22,
    margin: 0, fontFace: FONT.body, fontSize: 10.5, bold: true, color: X.teal,
  }));
  rows.forEach((r, i) => {
    const y = 2.02 + i * 0.49;
    if (i % 2 === 1) s.addShape(pptx.ShapeType.rect, { x: 0.82, y: y - 0.08, w: 8.34, h: 0.4, fill: { color: "F1F5F8" }, line: { color: "F1F5F8", transparency: 100 } });
    r.forEach((v, j) => s.addText(v, {
      x: xs[j], y, w: j === 0 ? 2.65 : j === 1 ? 1.9 : 2.6, h: 0.2, margin: 0,
      fontFace: FONT.body, fontSize: 9.4, bold: j === 0, color: j === 1 ? X.greenDk : X.ink, fit: "shrink",
    }));
  });
  s.addText("Copilot and MCP cannot overcome Fabric RBAC—and should never try.", {
    x: 1.55, y: 4.98, w: 6.9, h: 0.25, margin: 0,
    fontFace: FONT.body, fontSize: 12, bold: true, color: X.red, align: "center",
  });
  notes(s, "Resolve participant permissions before the build begins. Confirm access in both VS Code and the Fabric portal.");
}

// 9
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  title(s, "Create your first team-owned item", "Fabric Explorer", 9);
  const steps = [
    ["Select team workspace", "Say the target workspace name before creating anything."],
    ["Select +, then choose a type", "Start with a Notebook, Lakehouse, or Data Pipeline."],
    ["Use a team-owned name", "Apply a team prefix and descriptive purpose."],
    ["Open the definition", "Inspect generated files before editing."],
    ["Publish and validate", "Open the item in Fabric and verify runtime behavior."],
  ];
  steps.forEach((st, i) => {
    const x = 0.65 + i * 1.84;
    circle(s, x + 0.55, 1.42, 0.62, i < 4 ? X.teal : X.green, String(i + 1), 17);
    if (i < 4) s.addShape(pptx.ShapeType.line, {
      x: x + 1.22, y: 1.73, w: 0.57, h: 0,
      line: { color: X.teal, width: 2.6, endArrowType: "triangle" },
    });
    s.addText(st[0], {
      x, y: 2.3, w: 1.72, h: 0.48, margin: 0,
      fontFace: FONT.heading, fontSize: 13.5, bold: true, color: X.navy, align: "center", fit: "shrink",
    });
    s.addText(st[1], {
      x, y: 3.0, w: 1.72, h: 0.9, margin: 0,
      fontFace: FONT.body, fontSize: 10, color: X.gray, align: "center", fit: "shrink",
    });
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 1.55, y: 4.45, w: 6.9, h: 0.48, rectRadius: 0.06,
    fill: { color: X.greenLt }, line: { color: X.green, width: 0.8 },
  });
  s.addText("VS Code authors the item definition. Fabric validates the item behavior.", {
    x: 1.85, y: 4.6, w: 6.3, h: 0.18, margin: 0,
    fontFace: FONT.body, fontSize: 11.3, bold: true, color: X.greenDk, align: "center",
  });
  notes(s, "Demonstrate with a small notebook or lakehouse. Creating items inside workspace folders from VS Code may not be supported; organize items in the Fabric portal when required.");
}

// 10
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "Prompt Copilot in five controlled stages", "AI-assisted workflow", 10);
  const stages = [
    ["Understand", "Explain inputs, outputs, grain, and runtime assumptions.", X.blue],
    ["Plan", "Propose the smallest safe team-owned change.", X.teal],
    ["Implement", "Apply only the approved change.", X.green],
    ["Review", "Inspect the diff for security, grain, and Fabric errors.", X.gold],
    ["Validate", "Run checks and report observed results.", X.purple],
  ];
  stages.forEach((st, i) => {
    const y = 1.22 + i * 0.77;
    circle(s, 0.75, y, 0.48, st[2], String(i + 1), 13);
    s.addText(st[0], {
      x: 1.42, y: y + 0.02, w: 1.3, h: 0.22, margin: 0,
      fontFace: FONT.heading, fontSize: 13.5, bold: true, color: X.navy,
    });
    s.addText(st[1], {
      x: 2.78, y: y + 0.03, w: 3.68, h: 0.2, margin: 0,
      fontFace: FONT.body, fontSize: 10.3, color: X.ink, fit: "shrink",
    });
    if (i < stages.length - 1) s.addShape(pptx.ShapeType.line, {
      x: 0.99, y: y + 0.52, w: 0, h: 0.22, line: { color: "B9CED9", width: 1.5 },
    });
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 6.75, y: 1.23, w: 2.65, h: 3.55, rectRadius: 0.08,
    fill: { color: X.navy }, line: { color: X.navy, transparency: 100 },
  });
  s.addText("Always include", {
    x: 7.12, y: 1.62, w: 1.9, h: 0.28, margin: 0,
    fontFace: FONT.heading, fontSize: 17, bold: true, color: X.white, align: "center",
  });
  bulletText(s, [
    "Target team workspace",
    "Item name and type",
    "Data provenance",
    "Required grain and keys",
    "Protected resources",
    "Explicit non-goals",
  ], 7.13, 2.28, 1.85, 1.9, { fontSize: 10.2, color: "CBEAE6", space: 8 });
  notes(s, "A precise prompt is also a lightweight design review. Do not ask Copilot to implement before it explains the target item, its grain, and its boundaries.");
}

// 11
{
  const s = pptx.addSlide();
  s.background = { color: X.navy };
  title(s, "Start Fabric MCP in read-only mode", "Agent mode", 11, true);
  numberRow(s, 1, "Open Copilot Chat", "Select Agent mode.", 0.6, 1.33, X.purple, 3.4, true);
  numberRow(s, 2, "Refresh tools", "Confirm Fabric MCP Server tools appear.", 0.6, 2.25, X.teal, 3.4, true);
  numberRow(s, 3, "List workspaces", "Identify the assigned team workspace.", 0.6, 3.17, X.blue, 3.4, true);
  numberRow(s, 4, "Inspect schemas", "Understand the item definition before creating it.", 0.6, 4.09, X.green, 3.4, true);
  codeBox(s, 4.55, 1.3, 4.8, 1.28,
`List the Fabric workspaces I can access and identify
my assigned team workspace. Do not create, update,
or delete anything.`, "STEPS 1-3: READ ONLY", 8.8);
  codeBox(s, 4.55, 2.82, 4.8, 1.28,
`Show the supported definition structure for a Fabric
Notebook and explain which files are safe to edit
locally.`, "STEP 4: INSPECT", 8.8);
  s.addShape(pptx.ShapeType.roundRect, {
    x: 4.55, y: 4.35, w: 4.8, h: 0.48, rectRadius: 0.05,
    fill: { color: "4A2525" }, line: { color: X.red, width: 0.8 },
  });
  s.addText("MCP acts with your Fabric permissions. Review every proposed mutation.", {
    x: 4.86, y: 4.5, w: 4.18, h: 0.18, margin: 0,
    fontFace: FONT.body, fontSize: 10.2, bold: true, color: "FFD9D5", align: "center", fit: "shrink",
  });
  notes(s, "The first MCP demonstration must be read-only. Show the tools list and target workspace before any create operation. Fabric MCP acts with the signed-in user’s permissions.");
}

// 12
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  title(s, "Choose the right authoring surface", "VS Code or Fabric", 12);
  const left = [
    "Python and Spark source",
    "Item definitions and REST automation",
    "TMDL semantic-model source",
    "Diff review and team Git",
  ];
  const right = [
    "Thin reports and visual authoring",
    "Fabric IQ configuration",
    "Data Agents and Activator",
    "Runtime execution and monitoring",
  ];
  s.addShape(pptx.ShapeType.roundRect, {
    x: 0.62, y: 1.3, w: 4.1, h: 3.55, rectRadius: 0.08,
    fill: { color: "E8F0FB" }, line: { color: X.blue, width: 1.1 },
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 5.28, y: 1.3, w: 4.1, h: 3.55, rectRadius: 0.08,
    fill: { color: X.greenLt }, line: { color: X.green, width: 1.1 },
  });
  circle(s, 0.95, 1.65, 0.55, X.blue, "</>", 10);
  circle(s, 5.61, 1.65, 0.55, X.green, "F", 17);
  s.addText("Start in VS Code", { x: 1.7, y: 1.77, w: 2.2, h: 0.27, margin: 0, fontFace: FONT.heading, fontSize: 17, bold: true, color: X.navy });
  s.addText("Start in Fabric", { x: 6.36, y: 1.77, w: 2.2, h: 0.27, margin: 0, fontFace: FONT.heading, fontSize: 17, bold: true, color: X.navy });
  bulletText(s, left, 1.0, 2.48, 3.2, 1.65, { fontSize: 11.2, space: 14 });
  bulletText(s, right, 5.66, 2.48, 3.2, 1.65, { fontSize: 11.2, space: 14 });
  s.addText("Use the surface that best exposes the behavior you are trying to learn.", {
    x: 1.65, y: 4.98, w: 6.7, h: 0.22, margin: 0,
    fontFace: FONT.body, fontSize: 11.5, bold: true, color: X.teal, align: "center",
  });
  notes(s, "Can VS Code do it is not the same as whether VS Code is the best learning surface. Use VS Code for file- and code-oriented work; use Fabric for visual configuration and runtime experiences.");
}

// 13
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "Advanced path: a team-owned semantic model", "Direct Lake + TMDL", 13);
  const steps = [
    "Create the model in the team workspace",
    "Connect only to approved Gold or team-owned tables",
    "Preserve shared keys, grains, and provenance",
    "Open the definition in VS Code",
    "Use TMDL diagnostics and optional Modeling MCP",
    "Add domain measures and descriptions",
    "Validate relationships and DAX",
    "Reconcile totals to the shared foundation",
  ];
  const phase = [
    "Own the target", "Control the source", "Protect the contract", "Inspect the files",
    "Author safely", "Add business logic", "Test before publish", "Reconcile outputs",
  ];
  steps.forEach((text, i) => {
    const col = i < 4 ? 0 : 1;
    const row = i % 4;
    numberRow(s, i + 1, text, phase[i], 0.65 + col * 4.65, 1.22 + row * 0.92, i < 4 ? X.teal : X.green, 4.05);
  });
  s.addText("PREPARE", {
    x: 0.65, y: 1.02, w: 1.1, h: 0.14, margin: 0,
    fontFace: FONT.body, fontSize: 7.5, bold: true, color: X.teal, charSpacing: 1.2,
  });
  s.addText("BUILD & VALIDATE", {
    x: 5.3, y: 1.02, w: 1.7, h: 0.14, margin: 0,
    fontFace: FONT.body, fontSize: 7.5, bold: true, color: X.green, charSpacing: 1.2,
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 1.2, y: 4.86, w: 7.6, h: 0.36, rectRadius: 0.04,
    fill: { color: "FFF2EF" }, line: { color: X.red, width: 0.7 },
  });
  s.addText("Do not copy the governed model merely to rename or redefine foundational concepts.", {
    x: 1.55, y: 4.97, w: 6.9, h: 0.14, margin: 0,
    fontFace: FONT.body, fontSize: 9.5, bold: true, color: X.red, align: "center",
  });
  notes(s, "This path is for teams intentionally learning semantic modeling. Starter teams should build thin reports or agents over the shared model.");
}

// 14
{
  const s = pptx.addSlide();
  s.background = { color: X.navy };
  title(s, "Protect data, credentials, and shared assets", "Safe development", 14, true);
  s.addShape(pptx.ShapeType.roundRect, {
    x: 0.65, y: 1.35, w: 4.1, h: 3.4, rectRadius: 0.08,
    fill: { color: "46242A" }, line: { color: X.red, width: 1 },
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 5.25, y: 1.35, w: 4.1, h: 3.4, rectRadius: 0.08,
    fill: { color: "173C37" }, line: { color: X.mint, width: 1 },
  });
  s.addText("NEVER PROVIDE", {
    x: 1.03, y: 1.72, w: 2.35, h: 0.25, margin: 0,
    fontFace: FONT.body, fontSize: 12, bold: true, charSpacing: 1.2, color: "FFBBB4",
  });
  s.addText("ALWAYS PRESERVE", {
    x: 5.63, y: 1.72, w: 2.35, h: 0.25, margin: 0,
    fontFace: FONT.body, fontSize: 12, bold: true, charSpacing: 1.2, color: "A8F0DF",
  });
  bulletText(s, [
    "Passwords, tokens, or private keys",
    "Patient identifiers or real PHI",
    "Unauthorized confidential data",
    "Credentials in prompts or source files",
  ], 1.03, 2.28, 3.15, 1.65, { fontSize: 11.2, color: "FFE3DF", space: 14 });
  bulletText(s, [
    "Synthetic and authoritative labels",
    "CMS score terminology",
    "Shared grains and keys",
    "Least privilege and mutation review",
  ], 5.63, 2.28, 3.15, 1.65, { fontSize: 11.2, color: "D6F7EF", space: 14 });
  s.addText("MCP tools can perform every operation allowed by the signed-in identity.", {
    x: 1.6, y: 4.98, w: 6.8, h: 0.22, margin: 0,
    fontFace: FONT.body, fontSize: 11.5, bold: true, color: X.gold, align: "center",
  });
  notes(s, "The hackathon uses synthetic patient-level data, but the workflow should model controls expected in an AMC environment governed by HIPAA, research policy, and institutional security.");
}

// 15
{
  const s = pptx.addSlide();
  s.background = { color: X.offWhite };
  title(s, "Troubleshoot one layer at a time", "Common issues", 15);
  const issues = [
    ["Copilot unavailable", "GitHub entitlement / policy"],
    ["Workspace missing", "Fabric tenant / identity"],
    ["Creation fails", "Team workspace RBAC"],
    ["Shared model unavailable", "Build permission"],
    ["No model data", "Underlying data access"],
    ["Fabric tools missing", "MCP registration / refresh"],
    ["Notebook cannot run", "Python interpreter / kernel"],
    ["TMDL diagnostics", "Syntax and references"],
    ["Repeated sign-in", "Credential Manager / Keychain"],
  ];
  issues.forEach((it, i) => {
    const col = i % 3;
    const row = Math.floor(i / 3);
    const x = 0.55 + col * 3.05;
    const y = 1.25 + row * 1.14;
    s.addShape(pptx.ShapeType.roundRect, {
      x, y, w: 2.72, h: 0.9, rectRadius: 0.05,
      fill: { color: X.white }, line: { color: "D6E2EA", width: 0.6 }, shadow: subtleShadow(),
    });
    circle(s, x + 0.18, y + 0.2, 0.36, i < 3 ? X.red : i < 6 ? X.gold : X.teal, "?", 12);
    s.addText(it[0], {
      x: x + 0.7, y: y + 0.18, w: 1.78, h: 0.19, margin: 0,
      fontFace: FONT.body, fontSize: 9.7, bold: true, color: X.navy, fit: "shrink",
    });
    s.addText(it[1], {
      x: x + 0.7, y: y + 0.49, w: 1.78, h: 0.18, margin: 0,
      fontFace: FONT.body, fontSize: 8.2, color: X.gray, fit: "shrink",
    });
  });
  s.addText("Capture the exact error, active tenant, target workspace, and extension version before escalating.", {
    x: 1.0, y: 4.82, w: 8.0, h: 0.25, margin: 0,
    fontFace: FONT.body, fontSize: 10.5, bold: true, color: X.teal, align: "center",
  });
  notes(s, "Test one layer at a time. Reinstalling extensions rarely fixes a tenant, RBAC, data permission, or entitlement problem.");
}

// 16
{
  const s = pptx.addSlide();
  s.background = { color: X.light };
  title(s, "Ready-to-build checklist", "Final verification", 16);
  const checks = [
    "VS Code is current and code works in the terminal",
    "Copilot and Copilot Chat are authenticated",
    "Fabric and Fabric MCP extensions are enabled",
    "Python, Jupyter, and TMDL match the team build",
    "The correct Fabric tenant is active",
    "The team workspace is visible and writable",
    "Shared models have Build permission",
    "Shared ontology and approved Gold are readable",
    "Agent mode shows Fabric MCP tools",
    "The first MCP prompt is read-only",
    "Created items target the team workspace",
    "Results are validated in Fabric",
  ];
  checks.forEach((text, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = 0.65 + col * 4.58;
    const y = 1.16 + row * 0.57;
    circle(s, x, y, 0.3, X.green, "✓", 10);
    s.addText(text, {
      x: x + 0.45, y: y + 0.055, w: 3.85, h: 0.17, margin: 0,
      fontFace: FONT.body, fontSize: 9.3, color: X.ink, fit: "shrink",
    });
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 1.1, y: 4.73, w: 7.8, h: 0.48, rectRadius: 0.06,
    fill: { color: X.navy }, line: { color: X.navy, transparency: 100 },
  });
  s.addText("Build code and definitions in VS Code. Validate behavior and communicate results in Fabric.", {
    x: 1.45, y: 4.88, w: 7.1, h: 0.18, margin: 0,
    fontFace: FONT.body, fontSize: 10.5, bold: true, color: X.white, align: "center", fit: "shrink",
  });
  notes(s, "End by asking every participant to locate the team workspace and run the read-only MCP workspace-list prompt. Never modify the governed shared platform.");
}

// 17
{
  const s = pptx.addSlide();
  s.background = { color: X.navy };
  title(s, "Official setup references", "Keep current", 17, true);
  const refs = [
    ["Microsoft Fabric VS Code extension", "learn.microsoft.com/fabric/.../set-up-fabric-vs-code-extension"],
    ["Fabric MCP Server quickstart", "learn.microsoft.com/rest/api/fabric/.../get-started-local"],
    ["GitHub Copilot setup", "docs.github.com/copilot/.../install-copilot-extension"],
    ["TMDL extension", "marketplace.visualstudio.com • analysis-services.TMDL"],
    ["Power BI Modeling MCP", "marketplace.visualstudio.com • analysis-services.powerbi-modeling-mcp"],
    ["Semantic-model Build permission", "learn.microsoft.com/power-bi/.../service-datasets-build-permissions"],
  ];
  refs.forEach((r, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = 0.6 + col * 4.65;
    const y = 1.22 + row * 1.05;
    s.addShape(pptx.ShapeType.roundRect, {
      x, y, w: 4.15, h: 0.82, rectRadius: 0.05,
      fill: { color: "183955" }, line: { color: i < 2 ? X.green : i < 4 ? X.purple : X.teal, width: 0.8 },
    });
    circle(s, x + 0.2, y + 0.22, 0.34, i < 2 ? X.green : i < 4 ? X.purple : X.teal, String(i + 1), 9);
    s.addText(r[0], {
      x: x + 0.72, y: y + 0.16, w: 3.05, h: 0.18, margin: 0,
      fontFace: FONT.body, fontSize: 10.2, bold: true, color: X.white, fit: "shrink",
    });
    s.addText(r[1], {
      x: x + 0.72, y: y + 0.49, w: 3.05, h: 0.15, margin: 0,
      fontFace: "Consolas", fontSize: 8.3, color: "D9F5F1", fit: "shrink",
    });
  });
  s.addShape(pptx.ShapeType.roundRect, {
    x: 1.15, y: 4.82, w: 7.7, h: 0.42, rectRadius: 0.05,
    fill: { color: X.teal }, line: { color: X.teal, transparency: 100 },
  });
  s.addText("Extension behavior evolves. Recheck official documentation before each hackathon.", {
    x: 1.5, y: 4.95, w: 7.0, h: 0.16, margin: 0,
    fontFace: FONT.body, fontSize: 10, bold: true, color: X.white, align: "center",
  });
  notes(s, "These references were checked while preparing this guide. Fabric and Copilot capabilities change quickly, so validate extension names, prerequisites, and supported item types before the event.");
}

pptx.writeFile({ fileName: OUT });
