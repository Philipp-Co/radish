import { Chat, ChatMessage, FriendLists, PlayerIdentity } from '../app/core/api.service';

/** Ein Spieler; die Kennung ist "id-" und der Name. */
export function player(name: string): PlayerIdentity {
  return { identifier: `id-${name}`, name };
}

/** Beziehungen eines Spielers, ohne Angabe leer. */
export function friendLists(overrides: Partial<FriendLists> = {}): FriendLists {
  return { friends: [], incoming: [], outgoing: [], ignored: [], ...overrides };
}

/** Eine Nachricht von diesem Spieler; der Text ist "Text <id>". */
export function chatMessage(id: number, senderName: string): ChatMessage {
  return { id, sender: `id-${senderName}`, text: `Text ${id}`, sent_at: '2026-12-23T12:03:00Z' };
}

/** Ein Gespraech mit partnerName, dessen letzte Nachricht senderName geschrieben hat. */
export function chat(partnerName: string, lastId: number, senderName = partnerName): Chat {
  return { player: player(partnerName), last_message: chatMessage(lastId, senderName) };
}

/**
 * Ein leerer Speicher fuer vi.stubGlobal('localStorage', ...): neuere
 * Node-Versionen bringen ein eigenes localStorage mit, das ohne Datei nicht
 * funktioniert und das von jsdom verdeckt.
 */
export function memoryStorage(): Pick<Storage, 'getItem' | 'setItem'> {
  const entries = new Map<string, string>();
  return {
    getItem: (key) => entries.get(key) ?? null,
    setItem: (key, value) => void entries.set(key, value),
  };
}

/** Ein leerer Speicher fuer vi.stubGlobal('sessionStorage', ...), in den nichts mehr passt. */
export function fullStorage(): Pick<Storage, 'getItem' | 'setItem'> {
  return {
    getItem: () => null,
    setItem: () => {
      throw new Error('voll');
    },
  };
}
