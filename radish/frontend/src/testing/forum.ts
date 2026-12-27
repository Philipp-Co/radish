import {
  ForumNumberedEntry,
  ForumPost,
  ForumPostPage,
  ForumThread,
  ForumThreadPage,
  ForumTopic,
} from '../app/core/api.service';

/** @brief Baut ein Topic des Forums, dessen Texte die Id nennen; overrides ersetzt einzelne Felder. */
export function forumTopic(id: number, overrides: Partial<ForumTopic> = {}): ForumTopic {
  return { id, name: `Topic ${id}`, description: `Worum es in ${id} geht.`, open_thread_count: 0, ...overrides };
}

/** @brief Baut eine Regel (oder, gleich gebaut, eine Konsequenz), deren Texte die Nummer nennen; die Id ist mit Absicht eine andere Zahl (100 mehr). */
export function forumRule(number: number, overrides: Partial<ForumNumberedEntry> = {}): ForumNumberedEntry {
  return { id: number + 100, number, name: `Regel-Name ${number}`, description: `Was ${number} heisst.`, ...overrides };
}

/** @brief Baut einen offenen, fremden Thread von anna in Topic 1; overrides ersetzt einzelne Felder. */
export function forumThread(id: number, overrides: Partial<ForumThread> = {}): ForumThread {
  return {
    id,
    topic_id: 1,
    title: `Thread ${id}`,
    description: `Kurz ${id}`,
    content: `Inhalt ${id}`,
    author_name: 'anna',
    is_author: false,
    is_closed: false,
    created_at: '2026-12-26T10:15:00Z',
    updated_at: null,
    post_count: 0,
    ...overrides,
  };
}

/** @brief Baut eine Seite der Threads mit der Seitengroesse 20; ohne count gibt es nur die uebergebenen. */
export function threadPage(threads: ForumThread[], page = 1, count = threads.length): ForumThreadPage {
  return { threads, count, page, page_size: 20 };
}

/** @brief Baut einen fremden Post von bert; overrides ersetzt einzelne Felder. */
export function forumPost(id: number, overrides: Partial<ForumPost> = {}): ForumPost {
  return {
    id,
    content: `Post ${id}`,
    author_name: 'bert',
    is_author: false,
    created_at: '2026-12-26T11:00:00Z',
    updated_at: null,
    attachments: [],
    ...overrides,
  };
}

/** @brief Baut eine Seite der Posts mit der Seitengroesse 20; ohne count gibt es nur die uebergebenen. */
export function postPage(posts: ForumPost[], page = 1, count = posts.length): ForumPostPage {
  return { posts, count, page, page_size: 20 };
}

/** @brief Findet den Knopf mit genau dieser Beschriftung; undefined, wenn es ihn nicht gibt. */
export function buttonIn(page: HTMLElement, label: string): HTMLButtonElement | undefined {
  return Array.from(page.querySelectorAll('button')).find((button) => button.textContent!.trim() === label);
}

/** @brief Tippt Werte in die Felder eines Formulars, zum Namen des Felds. */
export function fillIn(page: HTMLElement, values: Record<string, string>): void {
  for (const [name, value] of Object.entries(values)) {
    const field = page.querySelector<HTMLInputElement>(`[name=${name}]`)!;
    field.value = value;
    field.dispatchEvent(new Event('input'));
  }
}
