/**
 * @brief Rechnet aus, wie viele Seiten eine Liste hat, die das Backend seitenweise liefert.
 *
 * @param count Zahl aller Eintraege ueber alle Seiten.
 * @param pageSize So viele Eintraege hat eine volle Seite; groesser als 0.
 * @return Die Zahl der Seiten, zugleich die Nummer der letzten; mindestens 1, auch ohne Eintraege.
 */
export function pageCount(count: number, pageSize: number): number {
  return Math.max(1, Math.ceil(count / pageSize));
}
