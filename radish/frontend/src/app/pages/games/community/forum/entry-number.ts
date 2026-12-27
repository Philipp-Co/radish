import { FORUM_ENTRY_NUMBER_MAX, ForumNumberedEntry } from '../../../../core/api.service';

/**
 * @brief Sagt, ob das Backend den Wert als Nummer eines Eintrags annimmt; ob sie frei ist, weiss nur das Backend.
 *
 * @param value Wert des Formularfeldes; null, solange dort keine Zahl steht.
 * @return true fuer ganze Zahlen von 1 bis FORUM_ENTRY_NUMBER_MAX.
 */
export function isEntryNumber(value: number | null): value is number {
  return Number.isInteger(value) && Number(value) >= 1 && Number(value) <= FORUM_ENTRY_NUMBER_MAX;
}

/**
 * @brief Schlaegt die Nummer fuer einen neuen Eintrag vor.
 *
 * @param entries Die vorhandenen Eintraege der Liste, in beliebiger Reihenfolge.
 * @return Die hoechste vergebene Nummer plus eins, hoechstens FORUM_ENTRY_NUMBER_MAX (dann womoeglich vergeben); ohne Eintraege 1.
 */
export function nextEntryNumber(entries: readonly ForumNumberedEntry[]): number {
  return Math.min(Math.max(0, ...entries.map(({ number }) => number)) + 1, FORUM_ENTRY_NUMBER_MAX);
}
