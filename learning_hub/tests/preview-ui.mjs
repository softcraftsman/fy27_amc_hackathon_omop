import puppeteer from "puppeteer";
import { spawn } from "node:child_process";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

const state = await mkdtemp(join(tmpdir(), "omop-ui-"));
const origin = "http://127.0.0.1:4178";
const server = spawn(process.execPath, ["tools/preview.mjs"], {
  cwd: process.cwd(), env: { ...process.env, PREVIEW_PORT: "4178", PREVIEW_STATE: state, PREVIEW_RELEASED: "01_intro,03_lab1_omop_notebook" },
  stdio: ["ignore", "pipe", "pipe"],
});
let browser;
try {
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("Preview readiness timeout")), 60000);
    server.stdout.on("data", bytes => {
      if (bytes.toString().includes("preview ready:")) { clearTimeout(timer); resolve(); }
    });
    server.on("exit", code => { clearTimeout(timer); reject(new Error(`Preview exited: ${code}`)); });
  });
  browser = await puppeteer.launch({ headless: true });
  const page = await browser.newPage();
  let catalogRequests = 0;
  const intervals = [];
  page.on("request", request => {
    if (request.url().endsWith("/api/workshop") && request.postData()?.includes('"catalog"')) catalogRequests++;
  });
  await page.exposeFunction("recordInterval", delay => intervals.push(delay));
  await page.evaluateOnNewDocument(() => {
    const original = window.setInterval;
    window.setInterval = (callback, delay, ...args) => {
      void window.recordInterval(delay);
      return original(callback, delay, ...args);
    };
  });
  page.on("dialog", dialog => { void dialog.accept(); });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const clickText = async text => {
    await page.waitForFunction(text => [...document.querySelectorAll("button")]
      .some(button => button.textContent === text), {}, text);
    await page.evaluate(text => [...document.querySelectorAll("button")]
      .find(button => button.textContent === text).click(), text);
  };
  await page.goto(origin);
  await page.waitForFunction(() => document.querySelectorAll(".lesson-card").length === 2);
  assert.match(await page.$eval(".hero", element => element.innerText), /lakehouse Data Agent/);
  assert.match(await page.$eval(".hero", element => element.innerText), /assigned Fabric-capacity workspace/);
  assert.match(await page.$eval(".hero .lead", element => element.innerText), /AI-supported analysis/);
  const initialRequests = catalogRequests;
  await page.evaluate(() => {
    window.dispatchEvent(new Event("focus"));
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await new Promise(resolve => setTimeout(resolve, 300));
  assert.equal(catalogRequests, initialRequests, "Tab events do not refresh lessons");
  assert.equal(intervals.includes(60000), false, "No minute-based refresh timer");
  await clickText("Refresh lessons");
  await page.waitForFunction(() => document.querySelectorAll(".lesson-card").length === 2);
  assert.equal(catalogRequests, initialRequests + 1, "Manual refresh fetches current availability");
  assert.equal(await page.evaluate(() => [...document.querySelectorAll("button")]
    .some(e => /Release|Withdraw|Preview|Sign out/.test(e.textContent))), false);
  for (const theme of ["light", "dark"]) {
    const palette = await page.evaluate(theme => {
      document.documentElement.dataset.theme = theme;
      const style = getComputedStyle(document.querySelector(".primary"));
      const channels = color => color.match(/[\d.]+/g).slice(0, 3).map(Number);
      const background = channels(style.backgroundColor);
      const foreground = channels(style.color);
      const luminance = rgb => rgb.map(value => {
        const channel = value / 255;
        return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4;
      }).reduce((sum, value, index) => sum + value * [.2126, .7152, .0722][index], 0);
      const values = [luminance(background), luminance(foreground)].sort((a, b) => b - a);
      return { blueAccent: background[2] > background[0], contrast: (values[0] + .05) / (values[1] + .05) };
    }, theme);
    assert.equal(palette.blueAccent, true, `${theme} uses a friendly blue accent`);
    assert.ok(palette.contrast >= 4.5, `${theme} primary button text contrast meets WCAG AA`);
  }
  await page.evaluate(() => { document.documentElement.dataset.theme = "light"; });
  await page.evaluate(() => { document.documentElement.dataset.theme = "light"; });
  await clickText("Open lesson");
  await page.waitForSelector("article h2");
  assert.match(await page.$eval("main h1", e => e.textContent), /Introduction/);
  assert.equal(await page.$eval("article h2", e => e.textContent), "Welcome: Learn Fabric Through OMOP");
  await page.goto(origin + "/?lesson=04_lab2_omop_semantic_model");
  await page.waitForFunction(() => document.body.textContent.includes("Lesson unavailable."));
  assert.equal(await page.$("article pre"), null);
  assert.equal(await page.$eval("#notice", element => {
    const rgb = getComputedStyle(element).color.match(/\d+/g).map(Number);
    return element.classList.contains("notice-error") && rgb[0] > rgb[2];
  }), true, "Errors retain red styling");
  await page.goto(origin + "/?lesson=03_lab1_omop_notebook");
  await page.waitForFunction(() => document.querySelector("article")?.innerText.includes("Explore OMOP with Copilot"));
  assert.match(await page.$eval("article", element => element.innerText), /30[–-]40 minutes/);
  assert.doesNotMatch(await page.$eval("article", element => element.innerText), /def publication_snapshot|source_tables_uri/);
  assert.match(await page.$eval("article", element => element.innerText), /Why this matters/);
  for (const theme of ["light", "dark"]) {
    const panels = await page.evaluate(theme => {
      document.documentElement.dataset.theme = theme;
      const channels = color => color.match(/[\d.]+/g).slice(0, 3).map(Number);
      const luminance = rgb => rgb.map(value => {
        const c = value / 255;
        return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
      }).reduce((sum, value, i) => sum + value * [.2126, .7152, .0722][i], 0);
      return [".admonition-copilot", "pre", ".admonition-info", ".admonition-caution"].map(selector => {
        const style = getComputedStyle(document.querySelector(`article ${selector}`));
        const background = channels(style.backgroundColor);
        const values = [luminance(background), luminance(channels(style.color))].sort((a, b) => b - a);
        return { selector, background, contrast: (values[0] + .05) / (values[1] + .05) };
      });
    }, theme);
    for (const panel of panels) {
      assert.ok(panel.contrast >= 4.5, `${theme} ${panel.selector} text meets WCAG AA`);
    }
    const [blue, green, yellow, red] = panels.map(panel => panel.background);
    assert.ok(blue[2] > blue[0] && blue[2] > blue[1], "Copilot prompts are blue");
    assert.ok(green[1] > green[0] && green[1] > green[2], "Code is green");
    assert.ok(yellow[0] >= yellow[1] && yellow[1] > yellow[2], "Information is yellow");
    assert.ok(red[0] > red[1] && red[0] > red[2], "Cautions are red");
  }
  assert.equal(await page.$eval("article h3", element =>
    getComputedStyle(element).borderTopStyle), "solid", "Sections have visible dividers");
  await page.click('article a[href$="--learning-resources"]');
  await page.waitForFunction(() => {
    const target = document.querySelector('[id$="--learning-resources"]');
    return target && location.hash.endsWith("--learning-resources")
      && target.getBoundingClientRect().top < innerHeight;
  });
  await page.setViewport({ width: 390, height: 844 });
  assert.equal(await page.$eval("html", e => e.scrollWidth <= window.innerWidth), true);
  await page.goto(origin + "/?scoutTheme=dark");
  assert.equal(await page.$eval("html", e => e.dataset.theme), "dark");
  assert.equal((await fetch(origin + "/rayfin/functions/src/lessons.json")).status, 404);
  const blocked = await page.evaluate(async () => (await fetch("/api/workshop", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "read", input: "05_lab3_omop_report" }),
  })).text());
  assert.doesNotMatch(blocked, /source_tables_uri|publication_snapshot/);

  const navigation = await browser.newPage();
  const lessons = JSON.parse(await readFile("rayfin/functions/src/lessons.json", "utf8"));
  const lessonIds = new Set(lessons.map(lesson => lesson.id));
  for (const lesson of lessons) {
    assert.doesNotMatch(lesson.body, /!!! copilot/, `${lesson.id} renders nested Copilot callouts`);
    assert.match(lesson.body, /Learning resources and help/, `${lesson.id} links to help at the top`);
    assert.match(lesson.body, /id="[^"]+--learning-resources"/, `${lesson.id} includes learning resources`);
    for (const [, target] of lesson.body.matchAll(/href="([0-9]{2}_[^"#]+)\.html(?:#[^"]*)?"/g)) {
      assert.ok(lessonIds.has(target), `${lesson.id} links to a stable release ID: ${target}`);
    }
  }
  assert.match(lessons.find(lesson => lesson.id === "04_lab2_omop_semantic_model").body,
    /04_lab2_omop_analytical_tables\.md/);
  assert.match(lessons.find(lesson => lesson.id === "05_lab3_omop_report").body,
    /05_lab3_omop_notebook_charts\.md/);
  await navigation.setRequestInterception(true);
  navigation.on("request", request => {
    if (request.url().endsWith("/api/workshop") && request.postData()?.includes('"catalog"')) {
      return request.respond({ contentType: "application/json", body: JSON.stringify({
        ok: true, data: { pages: lessons.map(({ id, label, section, revision }) =>
          ({ id, label, section, revision })) },
      }) });
    }
    return request.continue();
  });
  for (const viewport of [{ width: 1280, height: 720 }, { width: 1920, height: 1080 }]) {
    await navigation.setViewport(viewport);
    await navigation.goto(origin);
    await navigation.waitForFunction(() => document.querySelectorAll(".nav-lesson").length === 12);
    const bounds = await navigation.evaluate(() => {
      const menu = document.querySelector(".course-menu");
      const nav = document.querySelector(".course-nav");
      const last = nav.querySelector(".nav-lesson:last-child");
      return {
        open: menu.open,
        fits: last.getBoundingClientRect().bottom <= innerHeight,
        fullHeight: menu.getBoundingClientRect().bottom >= innerHeight,
        scrolls: nav.scrollHeight > nav.clientHeight,
        lastBottom: last.getBoundingClientRect().bottom,
      };
    });
    assert.equal(bounds.open, true);
    assert.equal(bounds.fits, true, `All twelve lessons fit within the desktop viewport: ${JSON.stringify(bounds)}`);
    assert.equal(bounds.fullHeight, true, "Navigation panel fills the remaining window height");
    assert.equal(bounds.scrolls, false, "Course navigation has no nested scrollbar");
  }
  await navigation.setViewport({ width: 390, height: 844 });
  await navigation.goto(origin);
  await navigation.waitForFunction(() => document.querySelectorAll(".nav-lesson").length === 12);
  assert.equal(await navigation.$eval(".course-menu", element => element.open), false);
  await navigation.click(".course-menu > summary");
  assert.equal(await navigation.$eval("html", element => element.scrollWidth <= innerWidth), true);
  await navigation.close();

  const native = await browser.newPage();
  native.on("pageerror", error => errors.push(error.message));
  let configRequests = 0;
  let invalidConfig = false;
  await native.setRequestInterception(true);
  native.on("request", async request => {
    const url = new URL(request.url());
    if (url.origin !== origin) return request.abort();
    if (url.pathname === "/rayfin.config.json") {
      configRequests++;
      return request.respond({ contentType: "application/json", body: JSON.stringify(invalidConfig ? {} : {
        apiUrl: origin + "/native-api/", publishableKey: "test-publishable",
        workspaceId: "test-workspace", itemId: "test-item",
      }) });
    }
    if (url.pathname.startsWith("/native-api/")) {
      return request.respond({ status: 403, contentType: "application/json",
        body: JSON.stringify({ error: "Access unavailable." }) });
    }
    if (url.pathname === "/" || /^\/assets\/[\w.-]+\.(js|css)$/.test(url.pathname)) {
      const file = url.pathname === "/" ? "index.html" : url.pathname.slice(1);
      return request.respond({
        contentType: file.endsWith(".js") ? "text/javascript" : file.endsWith(".css") ? "text/css" : "text/html",
        body: await readFile(join("dist", file)),
      });
    }
    return request.respond({ status: 404, body: "" });
  });
  await native.goto(origin);
  await native.waitForFunction(() => [...document.querySelectorAll("button")]
    .some(e => e.textContent === "Continue with Microsoft Fabric"));
  assert.equal(configRequests, 1);
  assert.doesNotMatch(await native.$eval("#notice", e => e.textContent), /deployment is not configured/);
  assert.doesNotMatch(await native.$eval("body", e => e.textContent), /LOCAL REVIEW ONLY/);
  invalidConfig = true;
  await native.reload();
  await native.waitForFunction(() => document.querySelector("#notice")?.textContent.includes("incomplete"));
  assert.equal(configRequests, 2);
  assert.deepEqual(errors, []);
  console.log("Browser checks passed: database-driven lesson release, mobile/dark layout, production runtime configuration. Native SSO remains untested.");
} finally {
  await browser?.close();
  server.kill();
  await new Promise(resolve => server.exitCode !== null ? resolve() : server.once("exit", resolve));
  await rm(state, { recursive: true, force: true });
}
