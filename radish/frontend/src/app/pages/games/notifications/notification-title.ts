const TITLES: ReadonlyMap<string, string> = new Map([
  ['chat', 'Nachricht'],
  ['friends', 'Freundschaft'],
  ['invitations', 'Einladung'],
]);

/**
 * @brief Liefert die Ueberschrift eines Hinweises zu seinem Absender.
 *
 * Massgeblich ist der Teil nach dem letzten Punkt. Ein Absender ohne Eintrag in der Tabelle
 * funktioniert trotzdem, z.B. "community.news" als "News".
 *
 * @param sender Das verschickende Subsystem oder seine Komponente, z.B. "social.chat" (ADR 7).
 * @return Das Wort aus der Tabelle, sonst der Teil selbst mit grossem Anfangsbuchstaben.
 */
export function notificationTitle(sender: string): string {
  const component = sender.slice(sender.lastIndexOf('.') + 1);
  return TITLES.get(component) ?? component.charAt(0).toUpperCase() + component.slice(1);
}
