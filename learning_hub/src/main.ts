import "./course.css";
import "./hub.css";
import { initialize, invoke, signIn } from "./transport";

type Page = { id: string; label: string; section: string; revision: string };
type Catalog = { pages: Page[] };
type Body = Page & { body: string };
const root = document.querySelector<HTMLDivElement>("#app")!;
let catalog: Catalog | null = null;
let generation = 0;
const preview = import.meta.env.MODE === "local-preview";

function node<K extends keyof HTMLElementTagNameMap>(tag: K, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  return element;
}

function button(text: string, action: () => void | Promise<void>, className = "") {
  const element = node("button", text, className);
  element.type = "button";
  element.onclick = () => { void Promise.resolve(action()).catch(showError); };
  return element;
}

function showError(error: unknown) {
  const target = document.querySelector("#notice");
  if (target) {
    target.textContent = error instanceof Error ? error.message : "Service unavailable.";
    target.classList.add("notice-error");
  }
}

function go(id?: string) {
  const url = new URL(window.location.href);
  url.searchParams.delete("lesson");
  url.hash = "";
  if (id) url.searchParams.set("lesson", id);
  history.pushState(null, "", url);
  void refresh();
}

function shell() {
  root.replaceChildren();
  if (preview) {
    const banner = node("div", "", "preview-banner");
    banner.append(node("strong", "LOCAL REVIEW ONLY"), node("span",
      " Simulated release data. No Fabric sign-in, deployment, or participant sharing."));
    root.append(banner);
  }
  const header = node("header", "", "hub-header");
  const brand = button("OMOP / Learning Hub", () => go(), "brand");
  const account = node("div", "", "account");
  if (!catalog && !preview) account.append(button("Continue with Microsoft Fabric", async () => {
    await signIn();
    await refresh();
  }, "primary"));
  header.append(brand, account);
  root.append(header);
  const notice = node("div", "", "notice");
  notice.id = "notice";
  notice.setAttribute("role", "status");
  root.append(notice);
  const layout = node("div", "", "layout");
  const menu = node("details", "", "course-menu");
  menu.open = !window.matchMedia("(max-width: 54rem)").matches;
  menu.append(node("summary", "Course navigation"));
  const nav = node("nav", "", "course-nav");
  nav.setAttribute("aria-label", "Released course lessons");
  let section = "";
  for (const page of catalog?.pages ?? []) {
    if (page.section !== section) { section = page.section; nav.append(node("h2", section)); }
    nav.append(button(page.label, () => go(page.id), "nav-lesson"));
  }
  menu.append(nav);
  const main = node("main");
  main.id = "main";
  main.tabIndex = -1;
  layout.append(menu, main);
  root.append(layout);
  return main;
}

function overview(main: HTMLElement) {
  const hero = node("section", "", "hero");
  hero.append(node("p", "MICROSOFT FABRIC / GUIDED WORKSHOP", "eyebrow"),
    node("h1", "Build. Verify. Explain."),
    node("p", "Carry one trustworthy answer from an OMOP notebook to a semantic model, a report, and a Data Agent.", "lead"),
    node("p", "Your workspace starts blank. Build your own items; shared sources and facilitator references stay read-only."));
  main.append(hero);
  if (!catalog) {
    main.append(node("article", "Continue with Microsoft Fabric to see the lessons available to you."));
    return;
  }
  const summary = node("div", "", "summary-grid");
  summary.append(node("div", `${catalog.pages.length} lessons available`, "stat"),
    node("div", "4 learner-built Fabric items", "stat"),
    node("div", "More lessons open as your facilitator releases them", "stat"));
  main.append(summary);
  if (!catalog.pages.length) {
    main.append(node("article", "Your facilitator has not released any lessons yet. Keep this page open; availability refreshes automatically."));
  }
  const search = node("input");
  search.type = "search";
  search.placeholder = "Find an available lesson";
  search.setAttribute("aria-label", "Search available lessons");
  main.append(search);
  const grid = node("div", "", "lesson-grid");
  for (const page of catalog.pages) {
    const card = node("section", "", "lesson-card");
    card.dataset.search = `${page.label} ${page.section}`.toLowerCase();
    card.append(node("p", page.section, "eyebrow"), node("h2", page.label));
    const actions = node("div", "", "card-actions");
    actions.append(button("Open lesson", () => go(page.id), "primary"));
    card.append(actions);
    grid.append(card);
  }
  search.oninput = () => {
    for (const card of grid.children) {
      (card as HTMLElement).hidden = !(card as HTMLElement).dataset.search!.includes(search.value.toLowerCase());
    }
  };
  main.append(grid);
}

async function refresh() {
  const request = ++generation;
  // Never leave a previously authorized lesson visible while access is being rechecked.
  root.replaceChildren(node("p", "Loading lessons...", "notice"));
  let error: unknown;
  try { catalog = await invoke<Catalog>("catalog"); }
  catch (failure) { catalog = null; error = failure; }
  if (request !== generation) return;
  const main = shell();
  const id = new URL(window.location.href).searchParams.get("lesson");
  if (id && catalog) {
    try {
      const page = await invoke<Body>("read", id);
      if (request !== generation) return;
      const back = button("All available lessons", () => go());
      const article = node("article");
      // Only escaped, reviewed Markdown from the authorized server response enters this surface.
      article.innerHTML = page.body;
      main.append(back, node("h1", page.label), article);
      const fragment = window.location.hash.slice(1);
      if (fragment) {
        const target = document.getElementById(decodeURIComponent(fragment));
        for (let parent = target?.parentElement; parent; parent = parent.parentElement) {
          if (parent instanceof HTMLDetailsElement) parent.open = true;
        }
        target?.scrollIntoView();
      }
    } catch (failure) {
      if (request !== generation) return;
      main.append(node("article", "Lesson unavailable. It may not be released yet."));
      error = failure;
    }
  } else overview(main);
  if (error) showError(error);
}

root.addEventListener("click", event => {
  const link = (event.target as Element).closest("a");
  if (link && link.origin === location.origin && new URL(link.href).searchParams.has("lesson")) {
    event.preventDefault();
    history.pushState(null, "", link.href);
    void refresh();
  }
});
window.addEventListener("popstate", () => { void refresh(); });
window.addEventListener("focus", () => { void refresh(); });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    generation++;
    catalog = null;
    root.replaceChildren(node("p", "Return to recheck access.", "notice"));
  } else void refresh();
});
setInterval(() => { if (!document.hidden) void refresh(); }, 60000);
void initialize().then(refresh).catch(error => { shell(); showError(error); });
