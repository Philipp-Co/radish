import { formatDate } from '@angular/common';

/** @brief Spaetester Wert des Formularfeldes; damit nimmt der Browser nur vierstellige Jahre an. */
export const LATEST_DATE_TIME_INPUT = '9999-12-31T23:59';

/**
 * @brief Sagt, ob der Wert des Formularfeldes ein Zeitpunkt ist, mit dem publishDate rechnen kann.
 *
 * @param input Wert des Feldes; leer, solange die Eingabe unvollstaendig ist.
 * @return false fuer ein leeres Feld und fuer Jahre mit mehr als vier Stellen.
 */
export function isDateTime(input: string): boolean {
  return !Number.isNaN(new Date(input).getTime());
}

/**
 * @brief Wandelt einen Zeitpunkt in den Wert eines Feldes vom Typ datetime-local um.
 *
 * @param iso Der Zeitpunkt in ISO 8601.
 * @return Datum und Uhrzeit in der Zeitzone des Browsers, auf die Minute abgeschnitten.
 */
export function toDateTimeInput(iso: string): string {
  return formatDate(iso, "yyyy-MM-dd'T'HH:mm", 'en');
}

/**
 * @brief Bestimmt das Veroeffentlichungsdatum aus dem Feld im Formular.
 *
 * Das Feld kennt nur Minuten. Hat der Benutzer es nicht veraendert, bleibt es deshalb beim
 * gespeicherten Zeitpunkt; sonst aenderte schon ein korrigierter Tippfehler die Reihenfolge.
 *
 * @param input Wert des Feldes in der Zeitzone des Browsers, gueltig nach isDateTime.
 * @param stored Der gespeicherte Zeitpunkt; null fuer einen neuen Eintrag.
 * @return Der Zeitpunkt in ISO 8601.
 */
export function publishDate(input: string, stored: string | null): string {
  return stored !== null && toDateTimeInput(stored) === input ? stored : new Date(input).toISOString();
}

/**
 * @brief Sagt, ob ein Eintrag fuer Leser noch nicht sichtbar ist.
 *
 * @param publishedAt Das Veroeffentlichungsdatum in ISO 8601.
 * @param now Der aktuelle Zeitpunkt.
 * @return true, wenn das Datum in der Zukunft liegt.
 */
export function isPlanned(publishedAt: string, now: Date): boolean {
  return new Date(publishedAt) > now;
}
