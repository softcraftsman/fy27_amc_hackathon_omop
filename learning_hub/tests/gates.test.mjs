import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { LearningHub } from "../rayfin/functions/src/gates.ts";
import { PreviewStore } from "../tools/sqlite-store.ts";

const lessons = [
  { id: "01_intro", label: "Introduction", section: "Start", revision: "a".repeat(64),
    body: 'INTRODUCTION <a href="02_environment_check.html#top">setup</a>' },
  { id: "02_environment_check", label: "Setup", section: "Start", revision: "b".repeat(64), body: "PRIVATE SETUP" },
];
function fixture(t) {
  const folder = mkdtempSync(join(tmpdir(), "omop-gates-"));
  const store = new PreviewStore(join(folder, "state.sqlite"));
  t.after(() => { store.close(); rmSync(folder, { recursive: true }); });
  return { hub: new LearningHub(store, lessons), store };
}
test("nothing is visible until released, and unreleased bodies are never returned", async t => {
  const { hub } = fixture(t);
  assert.deepEqual((await hub.catalog()).pages, []);
  await assert.rejects(hub.read("01_intro"), /Lesson unavailable/);
  await assert.rejects(hub.read("../lessons.json"), /Lesson unavailable/);
});
test("releasing and withdrawing a lesson updates navigation and links", async t => {
  const { hub, store } = fixture(t);
  store.setReleased("01_intro", true);
  assert.deepEqual((await hub.catalog()).pages.map(page => page.id), ["01_intro"]);
  const page = await hub.read("01_intro");
  assert.match(page.body, /Linked lesson not released/);
  assert.doesNotMatch(JSON.stringify(page), /PRIVATE SETUP/);
  store.setReleased("02_environment_check", true);
  assert.match((await hub.read("01_intro")).body, /href="\?lesson=02_environment_check#top"/);
  store.setReleased("01_intro", false);
  await assert.rejects(hub.read("01_intro"), /Lesson unavailable/);
});
test("storage failure never returns lessons", async t => {
  const { store } = fixture(t);
  const broken = new LearningHub({ ...store, released: async () => { throw new Error("offline"); } }, lessons);
  await assert.rejects(broken.catalog(), /offline/);
});
