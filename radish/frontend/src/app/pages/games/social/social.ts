import { CHAT_PAGE_SIZE, Chat, ChatMessage, FriendLists } from '../../../core/api.service';

/**
 * @brief Fuehrt bekannte und neu geladene Nachrichten eines Gespraechs zusammen.
 *
 * @param known Die bisherigen Nachrichten; werden nicht veraendert.
 * @param loaded Weitere Nachrichten in beliebiger Reihenfolge, auch schon bekannte.
 * @return Jede Nachricht einmal, die aelteste zuerst.
 */
export function mergeMessages(known: readonly ChatMessage[], loaded: readonly ChatMessage[]): ChatMessage[] {
  const byId = new Map([...known, ...loaded].map((message) => [message.id, message]));
  return Array.from(byId.values()).sort((a, b) => a.id - b.id);
}

/**
 * @brief Prueft, ob zwischen den bekannten Nachrichten und einer neuen Seite welche fehlen koennen.
 *
 * @param known Die bekannten Nachrichten, die aelteste zuerst; ohne bekannte gibt es keine Luecke.
 * @param page Eine Seite aus dem Backend, die neueste zuerst.
 * @return true, wenn die Seite voll ist und nicht bis zur neuesten bekannten Nachricht reicht.
 */
export function hasGap(known: readonly ChatMessage[], page: readonly ChatMessage[]): boolean {
  const newestKnown = known.at(-1);
  return newestKnown !== undefined && page.length === CHAT_PAGE_SIZE && page[page.length - 1].id > newestKnown.id;
}

/**
 * @brief Waehlt die Gespraeche mit Spielern, die weder Freunde noch ignoriert sind.
 *
 * @param chats Alle Gespraeche.
 * @param lists Freunde und Ignorierte des Spielers.
 * @return Die uebrigen Gespraeche in derselben Reihenfolge.
 */
export function otherChats(chats: readonly Chat[], lists: FriendLists): Chat[] {
  const listed = new Set([...lists.friends, ...lists.ignored].map((player) => player.identifier));
  return chats.filter((chat) => !listed.has(chat.player.identifier));
}
