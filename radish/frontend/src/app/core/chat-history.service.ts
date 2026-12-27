import { Injectable, signal } from '@angular/core';

import { ChatMessage, PlayerIdentity } from './api.service';
import { CHAT_HISTORY_KEY, Conversation, mergeMessages } from './chat-history';

/**
 * @brief Der Verlauf der Gespraeche, den nur dieser Browser-Tab kennt.
 *
 * Das Backend loescht eine Nachricht, sobald ihr Empfang bestaetigt ist. Der Verlauf
 * liegt deshalb hier und im sessionStorage: Er uebersteht ein Neuladen und endet mit
 * dem Tab oder beim Abmelden.
 */
@Injectable({ providedIn: 'root' })
export class ChatHistoryService {
  private readonly stored = signal<readonly Conversation[]>(loadConversations());

  /** @brief Alle Gespraeche mit mindestens einer Nachricht. */
  readonly conversations = this.stored.asReadonly();

  /**
   * @brief Liefert den Verlauf mit einem Spieler; in computed() folgt er jeder Aenderung.
   *
   * @param partner Kennung des anderen.
   * @return Die Nachrichten, die aelteste zuerst; leer ohne Gespraech.
   */
  messagesWith(partner: string): readonly ChatMessage[] {
    return this.stored().find((entry) => entry.player.identifier === partner)?.messages ?? [];
  }

  /**
   * @brief Nimmt Nachrichten in den Verlauf auf.
   *
   * Kehrt die Funktion zurueck, sind sie gespeichert. Ist der Speicher des Browsers voll,
   * wirft sie, und der Verlauf bleibt, wie er war.
   *
   * @param player Der andere Spieler.
   * @param messages Empfangene oder gesendete Nachrichten, auch schon bekannte; ohne welche geschieht nichts.
   */
  add(player: PlayerIdentity, messages: readonly ChatMessage[]): void {
    if (messages.length > 0) {
      const merged = mergeMessages(this.messagesWith(player.identifier), messages);
      this.store([{ player, messages: merged }, ...this.allExcept(player.identifier)]);
    }
  }

  /**
   * @brief Vergisst das Gespraech mit einem Spieler.
   *
   * @param partner Kennung des anderen.
   */
  remove(partner: string): void {
    this.store(this.allExcept(partner));
  }

  private allExcept(partner: string): Conversation[] {
    return this.stored().filter((entry) => entry.player.identifier !== partner);
  }

  private store(conversations: readonly Conversation[]): void {
    sessionStorage.setItem(CHAT_HISTORY_KEY, JSON.stringify(conversations));
    this.stored.set(conversations);
  }
}

function loadConversations(): Conversation[] {
  try {
    return JSON.parse(sessionStorage.getItem(CHAT_HISTORY_KEY) ?? '[]') as Conversation[];
  } catch {
    return [];
  }
}
