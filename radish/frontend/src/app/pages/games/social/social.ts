import { Chat, FriendLists, PlayerIdentity } from '../../../core/api.service';
import { Conversation } from '../../../core/chat-history';

/**
 * @brief Waehlt die Gespraechspartner, die weder Freunde noch ignoriert sind.
 *
 * @param waiting Von wem Nachrichten warten.
 * @param known Die Gespraeche, die dieser Browser kennt.
 * @param lists Freunde und Ignorierte des Spielers.
 * @return Jeder Spieler einmal; zuerst, von wem Nachrichten warten.
 */
export function otherPartners(
  waiting: readonly Chat[],
  known: readonly Conversation[],
  lists: FriendLists,
): PlayerIdentity[] {
  const listed = new Set([...lists.friends, ...lists.ignored].map((player) => player.identifier));
  const partners = [...waiting, ...known].map(({ player }) => player);
  const firstIndex = (identifier: string) => partners.findIndex((player) => player.identifier === identifier);
  return partners.filter(({ identifier }, index) => !listed.has(identifier) && firstIndex(identifier) === index);
}
