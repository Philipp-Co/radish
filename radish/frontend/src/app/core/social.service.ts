import { HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import {
  Observable, Subject, Subscription, auditTime, filter, forkJoin, map, merge, of, startWith, switchMap, tap,
} from 'rxjs';

import { apiErrorMessage } from './api-error';
import { ApiService, Chat, ChatMessage, FriendLists, PlayerIdentity } from './api.service';
import { ChatHistoryService } from './chat-history.service';
import { NotificationService } from './notification.service';
import { poll } from './polling';

const POLL_INTERVAL_MS = 60_000;

const NEWS_BUNDLE_MS = 500;

const SOCIAL_SENDER_PREFIX = 'social.';

/**
 * @brief Freunde, Einladungen und Gespraeche des angemeldeten Spielers.
 *
 * Laedt sie zwischen start() und stop(), sobald ein Hinweis von social eintrifft
 * (NotificationService), und fuehrt die Aktionen des Freunde-Panels aus. Nicht jede
 * Aenderung loest einen Hinweis aus, etwa eine abgelehnte Anfrage; deshalb fragt der
 * Service zusaetzlich in langem Takt ab. Den Verlauf der Gespraeche haelt ChatHistoryService.
 */
@Injectable({ providedIn: 'root' })
export class SocialService {
  private readonly api = inject(ApiService);
  private readonly history = inject(ChatHistoryService);
  private readonly notifications = inject(NotificationService);
  private readonly refreshes = new Subject<void>();
  private subscription: Subscription | null = null;

  /** @brief Freunde, Anfragen und Ignorierte; leer, bis die erste Antwort da ist. */
  readonly friends = signal<FriendLists>({ friends: [], incoming: [], outgoing: [], ignored: [] });
  /** @brief Wer den Spieler zu einem Spiel eingeladen hat. */
  readonly invitations = signal<PlayerIdentity[]>([]);
  /** @brief Von wem Nachrichten warten; wer zuletzt geschrieben hat, steht zuerst. */
  readonly chats = signal<Chat[]>([]);
  /** @brief Ob gerade eine Aktion laeuft (perform). */
  readonly busy = signal(false);
  /** @brief Die Fehlermeldung der letzten Aktion, sonst null. */
  readonly errorMessage = signal<string | null>(null);

  /** @brief Kennungen der Spieler, von denen Nachrichten warten, ohne ignorierte. */
  readonly newsFrom = computed(() => {
    const ignored = new Set(this.friends().ignored.map((player) => player.identifier));
    return new Set(this.chats().map((chat) => chat.player.identifier).filter((id) => !ignored.has(id)));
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
   * @brief Holt die wartenden Nachrichten eines Spielers in den Verlauf und bestaetigt danach ihren Empfang.
   *
   * Erst gespeichert, dann bestaetigt: Bricht der Aufruf vorher ab, liefert das Backend sie beim naechsten Mal wieder.
   *
   * @param partner Der Absender.
   * @return Die empfangenen Nachrichten, auch keine; schlaegt fehl, wenn Laden, Speichern oder Bestaetigen scheitert.
   */
  receiveMessages(partner: PlayerIdentity): Observable<ChatMessage[]> {
    return this.api.getMessages(partner.identifier).pipe(
      tap((messages) => this.history.add(partner, messages)),
      switchMap((messages) => (messages.length > 0 ? this.confirm(partner, messages) : of(messages))),
    );
  }

  private confirm(partner: PlayerIdentity, messages: ChatMessage[]): Observable<ChatMessage[]> {
    const ids = messages.map((message) => message.id);
    return this.api.confirmMessages(partner.identifier, ids).pipe(
      tap(() => this.refreshes.next()),
      map(() => messages),
    );
  }

  private load(): Observable<{ friends: FriendLists; invitations: PlayerIdentity[]; chats: Chat[] }> {
    return forkJoin({
      friends: this.api.getFriends(),
      invitations: this.api.getInvitations(),
      chats: this.api.getChats(),
    });
  }
}
