import { NotificationEvent, NotificationSummary, countEvents } from '../../../core/notification-summary';

const MAX_LINES = 3;

const MAX_PLAYER_LENGTH = 20;

const SENTENCES: ReadonlyMap<string, (player: string, count: number) => string> = new Map([
  ['message', messageSentence],
  ['invitation', (player: string) => `${player} hat dich zum Spielen aufgefordert.`],
  ['request', (player: string) => `${player} möchte mit dir befreundet sein.`],
  ['confirmed', (player: string) => `${player} hat deine Freundschaftsanfrage angenommen.`],
]);

/**
 * @brief Liefert den Text eines Hinweises, Zeile fuer Zeile.
 *
 * Die Ereignisse stehen im Schema (radish/backend/schema/notification-payload.schema.json).
 * Eines, das hier fehlt, bekommt einen neutralen Satz.
 *
 * @param summary Der Inhalt des Hinweises.
 * @return Je Eintrag ein Satz, hoechstens drei und der neueste zuerst; lange Nicknamen sind gekuerzt.
 *   Fehlen Ereignisse, sagt eine letzte Zeile, wie viele.
 */
export function notificationLines(summary: NotificationSummary): string[] {
  const lines = summary.events.slice(0, MAX_LINES).map(sentence);
  const hiddenCount = countEvents(summary.events.slice(MAX_LINES)) + summary.omitted;
  return hiddenCount > 0 ? [...lines, `und ${hiddenCount} weitere`] : lines;
}

function sentence({ event, player, count }: NotificationEvent): string {
  const shown = shortened(player);
  return SENTENCES.get(event)?.(shown, count) ?? `Neues von ${shown}.`;
}

function messageSentence(player: string, count: number): string {
  return count === 1
    ? `${player} hat dir eine Nachricht geschrieben.`
    : `${player} hat dir ${count} Nachrichten geschrieben.`;
}

function shortened(player: string): string {
  const characters = Array.from(player);
  return characters.length > MAX_PLAYER_LENGTH ? `${characters.slice(0, MAX_PLAYER_LENGTH).join('')}…` : player;
}
