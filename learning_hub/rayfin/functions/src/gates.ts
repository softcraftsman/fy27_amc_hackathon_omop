export type Lesson = { id: string; label: string; section: string; revision: string; body: string };
export interface Store {
  released(): Promise<Set<string>>;
}

export class HubError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export class LearningHub {
  store: Store;
  lessons: Lesson[];
  constructor(store: Store, lessons: Lesson[]) {
    this.store = store;
    this.lessons = lessons;
  }

  async catalog() {
    const released = await this.store.released();
    return { pages: this.lessons.filter(lesson => released.has(lesson.id))
      .map(({ id, label, section, revision }) => ({ id, label, section, revision })) };
  }

  async read(id: string) {
    const catalog = await this.catalog();
    const page = catalog.pages.find(page => page.id === id);
    if (!page) throw new HubError(404, "Lesson unavailable.");
    const permitted = new Set(catalog.pages.map(page => page.id));
    const body = this.lessons.find(lesson => lesson.id === id)!.body.replace(
      /<a href="([0-9]{2}_[^"#]+)\.html(#[^"]*)?"[^>]*>([\s\S]*?)<\/a>/g,
      (_match, target: string, fragment: string | undefined, label: string) =>
        permitted.has(target)
          ? `<a href="?lesson=${target}${fragment ?? ""}">${label}</a>`
          : '<span class="locked-link">Linked lesson not released</span>');
    return { ...page, body };
  }
}
