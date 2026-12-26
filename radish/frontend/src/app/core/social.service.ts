import { HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, Subject, Subscription, auditTime, filter, forkJoin, merge, startWith, switchMap } from 'rxjs';

import { apiErrorMessage } from './api-error';
import { ApiService, Chat, FriendLists, PlayerIdentity } from './api.service';
import { NotificationService } from './notification.service';
import { poll } from './polling';

const POLL_INTERVAL_MS = 60_000;

const NEWS_BUNDLE_MS = 500;

const SOCIAL_SENDER_PREFIX = 'social.';

const SEEN_KEY = 'radish.social.seen';

/**
 * @brief Die Id der letzten gesehenen Nachricht je Gespraechspartner (Kennung).
 */
export type SeenMessages = Readonly<Record<string, number>>;

/**
 * @brief Prueft, ob ein Gespraech etwas Neues vom anderen enthaelt.
 *
 * @param chat Das Gespraech mit seiner letzten Nachricht.
 * @param seen Was der Benutzer schon gesehen hat.
 * @return true, wenn die letzte Nachricht vom anderen kommt und noch nicht gesehen ist.
 */
export function hasNews(chat: Chat, seen: SeenMessages): boolean {
  const partner = chat.player.identifier;
  return chat.last_message.sender === partner && chat.last_message.id > (seen[partner] ?? 0);
}

/**
 * @brief Freunde, Einladungen und Gespraeche des angemeldeten Spielers.
 *
 * Laedt sie zwischen start() und stop(), sobald ein Hinweis von social eintrifft
 * (NotificationService), und fuehrt die Aktionen des Freunde-Panels aus. Nicht jede
 * Aenderung loest einen Hinweis aus, etwa eine abgelehnte Anfrage; deshalb fragt der
 * Service zusaetzlich in langem Takt ab. Welche Nachrichten gesehen sind, merkt sich
 * nur dieser Browser (localStorage).
 */
@Injectable({ providedIn: 'root' })
export class SocialService {
  private readonly api = inject(ApiService);
  private readonly notifications = inject(NotificationService);
  private readonly refreshes = new Subject<void>();
  private readonly seen = signal<SeenMessages>(loadSeen());
  private subscription: Subscription | null = null;

  /** @brief Freunde, Anfragen und Ignorierte; leer, bis die erste Antwort da ist. */
  readonly friends = signal<FriendLists>({ friends: [], incoming: [], outgoing: [], ignored: [] });
  /** @brief Wer den Spieler zu einem Spiel eingeladen hat. */
  readonly invitations = signal<PlayerIdentity[]>([]);
  /** @brief Die juengsten Gespraeche, das neueste zuerst. */
  readonly chats = signal<Chat[]>([]);
  /** @brief Ob gerade eine Aktion laeuft (perform). */
  readonly busy = signal(false);
  /** @brief Die Fehlermeldung der letzten Aktion, sonst null. */
  readonly errorMessage = signal<string | null>(null);

  /** @brief Kennungen der Spieler mit ungesehenen Nachrichten, ohne ignorierte. */
  readonly newsFrom = computed(() => {
    const ignored = new Set(this.friends().ignored.map((player) => player.identifier));
    const partners = this.chats().filter((chat) => hasNews(chat, this.seen()));
    return new Set(partners.map((chat) => chat.player.identifier).filter((id) => !ignored.has(id)));
  });

  /** @brief Wie vieles auf den Spieler wartet: Einladungen, Anfragen und Gespraeche mit Neuem. */
  readonly attentionCount = computed(
    () => this.invitations().length + this.friends().incoming.length + this.newsFrom().size,
  );

  /**
   * @brief Meldet, dass es Neues geben kann: ein Hinweis von social ist da oder die Verbindung steht wieder.
   *
   * Mehrere Anlaesse kurz nacheinander ergeben eine Meldung.
   */
  readonly possibleNews: Observable<unknown> = merge(
    this.notifications.connected,
    this.notifications.arrived.pipe(filter((message) => message.sender.startsWith(SOCIAL_SENDER_PREFIX))),
  ).pipe(auditTime(NEWS_BUNDLE_MS));

  /** @brief Laedt sofort und beginnt die Abfrage; ein zweiter Aufruf ohne stop() ersetzt die erste. */
  start(): void {
    this.stop();
    this.subscription = merge(this.refreshes, this.possibleNews)
      .pipe(
        startWith(undefined),
        switchMap(() => poll(POLL_INTERVAL_MS, () => this.load())),
      )
      .subscribe((loaded) => {
        if (loaded !== null) {
          this.friends.set(loaded.friends);
          this.invitations.set(loaded.invitations);
          this.chats.set(loaded.chats);
        }
      });
  }

  /** @brief Beendet die Abfrage; der letzte Stand bleibt stehen. */
  stop(): void {
    this.subscription?.unsubscribe();
    this.subscription = null;
  }

  /**
   * @brief Fuehrt eine Aktion aus und fragt danach sofort neu ab, auch nach einem Fehler.
   *
   * Setzt busy und errorMessage.
   *
   * @param action Der Aufruf der API.
   * @param fallback Meldung, wenn das Backend keine lesbare liefert.
   * @param done Bekommt das Ergebnis; wird nach einem Fehler nicht gerufen.
   */
  perform<T>(action: Observable<T>, fallback: string, done?: (result: T) => void): void {
    this.busy.set(true);
    this.errorMessage.set(null);
    action.subscribe({
      next: (result) => {
        this.busy.set(false);
        this.refreshes.next();
        done?.(result);
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        this.refreshes.next();
        this.errorMessage.set(apiErrorMessage(err, fallback));
      },
    });
  }

  /**
   * @brief Merkt, dass der Spieler ein Gespraech bis zu einer Nachricht gesehen hat.
   *
   * @param partner Kennung des anderen.
   * @param messageId Id der neuesten angezeigten Nachricht.
   */
  markSeen(partner: string, messageId: number): void {
    if ((this.seen()[partner] ?? 0) >= messageId) {
      return;
    }
    this.seen.update((seen) => ({ ...seen, [partner]: messageId }));
    localStorage.setItem(SEEN_KEY, JSON.stringify(this.seen()));
  }

  private load(): Observable<{ friends: FriendLists; invitations: PlayerIdentity[]; chats: Chat[] }> {
    return forkJoin({
      friends: this.api.getFriends(),
      invitations: this.api.getInvitations(),
      chats: this.api.getChats(),
    });
  }
}

function loadSeen(): SeenMessages {
  try {
    return JSON.parse(localStorage.getItem(SEEN_KEY) ?? '{}') as SeenMessages;
  } catch {
    return {};
  }
}
