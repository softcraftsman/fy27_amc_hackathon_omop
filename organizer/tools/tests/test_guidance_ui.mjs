import assert from "node:assert/strict";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";
import puppeteer from "puppeteer";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const browser = await puppeteer.launch({
  headless: true,
  executablePath: process.env.PUPPETEER_EXECUTABLE_PATH || undefined,
});

try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") errors.push(message.text());
  });
  await page.setRequestInterception(true);
  page.on("request", request => {
    assert.equal(new URL(request.url()).protocol, "file:", "No network runtime dependencies");
    request.continue();
  });
  await page.setViewport({ width: 1280, height: 720 });
  const url = pathToFileURL(path.join(root, "hackathon_guidance", "app", "09_architecture.html")).href;
  await page.goto(url);
  assert.equal(await page.$eval("#course-menu", node => node.open), true);
  const expandedWidth = await page.$eval("main", node => node.getBoundingClientRect().width);
  await page.click("#course-menu > summary");
  assert.equal(await page.$eval("#course-menu", node => node.open), false);
  assert.ok(await page.$eval("main", node => node.getBoundingClientRect().width) > expandedWidth);
  await page.focus("#course-menu > summary");
  await page.keyboard.press("Enter");
  assert.equal(await page.$eval("#course-menu", node => node.open), true);
  await page.keyboard.press("Space");
  assert.equal(await page.$eval("#course-menu", node => node.open), false);

  for (const width of [800, 390]) {
    await page.setViewport({ width, height: 640 });
    await page.reload();
    assert.equal(await page.$eval("#course-menu", node => node.open), false);
    await page.click("#course-menu > summary");
    assert.equal(await page.$eval("#course-menu", node => node.open), true);
    assert.equal(await page.$$eval("#course-navigation a", nodes => nodes.length), 12);
    await page.click("#course-menu > summary");
    assert.equal(await page.$eval("#course-menu", node => node.open), false);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
      "Horizontal overflow must stay inside the diagram/table regions");
  }

  for (const name of ["09_architecture.html", "10_foundry_stretch.html"]) {
    for (const theme of ["light", "dark"]) {
      await page.goto(pathToFileURL(path.join(root, "hackathon_guidance", "app", name)).href +
        `?scoutTheme=${theme}`);
      assert.equal(await page.$eval("html", node => node.dataset.theme), theme);
      assert.equal(await page.$$eval(".diagram svg", nodes => nodes.length), 1);
      assert.ok(await page.$$eval(".diagram svg .node", nodes => nodes.length) > 2);
      const colors = await page.$eval(".diagram", node => ({
        text: getComputedStyle(node.querySelector("text")).fill,
        surface: getComputedStyle(node.querySelector(".node rect")).fill,
      }));
      assert.notEqual(colors.text, colors.surface, "Diagram labels must contrast with nodes");
      assert.ok(await page.$eval(".diagram svg", node => node.getBoundingClientRect().height) > 50);
    }
  }

  await page.goto(pathToFileURL(path.join(root, "hackathon_guidance", "app",
    "04_lab2_omop_analytical_tables.html")).href);
  assert.ok(await page.$$eval("article .admonition-copilot", nodes =>
    nodes.length === 2 && nodes.every(node => !node.closest("details"))),
  "Lab 2's two Dataflow Copilot prompts stay on the main path");
  assert.equal(await page.$$eval("article details.course-reference", nodes =>
    nodes.length === 2 && nodes.every(node => !node.open)), true,
  "Both Dataflow Power Query fallbacks are collapsed initially");
  assert.equal(await page.$$eval("article details.course-reference pre", nodes =>
    nodes.length === 2 && nodes.every(node =>
      node.querySelector("code").classList.contains("language-powerquery"))), true,
  "Only Power Query transformations belong in the Dataflow fallbacks");
  await page.click("article details.course-reference > summary");
  assert.equal(await page.$eval("article details.course-reference", node => node.open), true);

  await page.goto(url);
  await page.setJavaScriptEnabled(false);
  await page.reload();
  assert.equal(await page.$eval("#course-menu", node => node.open), true);
  await page.click("#course-menu > summary");
  assert.equal(await page.$eval("#course-menu", node => node.open), false);
  assert.equal(await page.$$eval(".diagram svg", nodes => nodes.length), 1);
  assert.deepEqual(errors, [], "No JavaScript or CSP errors");
  console.log("Guidance browser checks passed: diagrams, themes, responsive menu, keyboard and no-JS.");
} finally {
  await browser.close();
}
