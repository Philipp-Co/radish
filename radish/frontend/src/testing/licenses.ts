import { License } from '../app/core/api.service';

/**
 * @brief Baut eine Lizenz.
 *
 * @param id Id der Lizenz.
 * @param name Die Schrift oder Bibliothek.
 * @return Die Lizenz, wie sie das Backend liefert.
 */
export function license(id: number, name: string): License {
  return { id, name, usage: 'Frontend', license: 'MIT', license_url: `https://example.com/${id}` };
}
