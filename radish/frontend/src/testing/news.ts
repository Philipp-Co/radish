import { NewsEntry, NewsPage } from '../app/core/api.service';

/**
 * @brief Baut einen Eintrag der News, dessen Titel und Text die Id nennen.
 *
 * @param id Id des Eintrags.
 * @param overrides Felder, die vom Standard abweichen sollen.
 * @return Der Eintrag, wie ihn das Backend liefert.
 */
export function newsEntry(id: number, overrides: Partial<NewsEntry> = {}): NewsEntry {
  return { id, title: `News ${id}`, text: `Text ${id}`, published_at: '2026-12-24T10:15:00Z', ...overrides };
}

/**
 * @brief Baut eine Seite der News, wie sie das Backend liefert.
 *
 * @param news Die Eintraege auf dieser Seite.
 * @param page Nummer der Seite, ab 1.
 * @param count Zahl aller Eintraege ueber alle Seiten; ohne Angabe gibt es nur die uebergebenen.
 * @return Die Seite mit der Seitengroesse 20.
 */
export function newsPage(news: NewsEntry[], page = 1, count = news.length): NewsPage {
  return { news, count, page, page_size: 20 };
}
