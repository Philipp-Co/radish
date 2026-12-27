import { ChatMessage, PlayerIdentity } from './api.service';

/** @brief Unter diesem Schluessel liegt der Verlauf im sessionStorage; AuthService loescht ihn beim Abmelden. */
export const CHAT_HISTORY_KEY = 'radish.social.history';

/** @brief So viele Nachrichten je Gespraech behaelt der Browser hoechstens. */
export const MAX_KEPT_MESSAGES = 100;

/** @brief Ein Gespraech, wie es dieser Browser kennt: der andere Spieler und die Nachrichten, die aelteste zuerst. */
export interface Conversation {
  player: PlayerIdentity;
  messages: ChatMessage[];
}

/**
 * @brief Fuehrt bekannte und weitere Nachrichten eines Gespraechs zusammen.
 *
 * @param known Die bisherigen Nachrichten; werden nicht veraendert.
 * @param added Weitere Nachrichten in beliebiger Reihenfolge, auch schon bekannte.
 * @return Jede Nachricht einmal, die aelteste zuerst; hoechstens die neuesten MAX_KEPT_MESSAGES.
 */
export function mergeMessages(known: readonly ChatMessage[], added: readonly ChatMessage[]): ChatMessage[] {
  const byId = new Map([...known, ...added].map((message) => [message.id, message]));
  return Array.from(byId.values())
    .sort((a, b) => a.id - b.id)
    .slice(-MAX_KEPT_MESSAGES);
}
