import { Injectable, inject, signal } from '@angular/core';
import { EMPTY, Observable, Subject, Subscription, defer, repeat, retry, switchMap } from 'rxjs';
import { webSocket } from 'rxjs/webSocket';

import { AuthService } from './auth.service';
import { socketUrl } from './socket-url';

const RECONNECT_DELAY_MS = 10_000;

/** @brief So viele Hinweise haelt NotificationService hoechstens; ein weiterer verdraengt den aeltesten. */
export const MAX_NOTIFICATIONS = 20;

/**
 * @brief Ein Hinweis, wie ihn das Backend ueber ws/notifications/ schickt.
 *
 * NotificationConsumer in radish/backend/api/interfaces/notifications/views/consumers.py.
 */
export interface NotificationMessage {
  /** Das verschickende Subsystem oder seine Komponente, z.B. "social.chat", nie ein Spieler (ADR 7). */
  sender: string;
  /** Zeitpunkt des Verschickens, ISO 8601. */
  created_at: string;
  /** Fertiger Text fuer den Spieler, auch wer was getan hat. */
  payload: string;
}

/** @brief Ein empfangener Hinweis; die Id gilt nur in diesem Tab, das Backend schickt keine. */
export interface Notification extends NotificationMessage {
  id: number;
}

/**
 * @brief Empfaengt die Hinweise des angemeldeten Spielers und haelt sie, bis er sie schliesst.
 *
 * Zwischen start() und stop() steht die Verbindung. Endet sie, gleich warum, wird sie
 * mit frischem Token neu aufgebaut. Das Backend loescht einen Hinweis beim Zustellen;
 * hier liegt er nur im Speicher und uebersteht kein Neuladen der Seite.
 */
@Injectable({ providedIn: 'root' })
export class NotificationService {
  private readonly auth = inject(AuthService);
  private readonly received = signal<readonly Notification[]>([]);
  private readonly opened = new Subject<void>();
  private readonly delivered = new Subject<NotificationMessage>();
  private subscription: Subscription | null = null;
  private lastId = 0;

  /** @brief Die offenen Hinweise, der neueste zuerst; hoechstens MAX_NOTIFICATIONS. */
  readonly notifications = this.received.asReadonly();
  /** @brief Meldet jede geoeffnete Verbindung; davor kann der Spieler Hinweise verpasst haben. */
  readonly connected = this.opened.asObservable();
  /** @brief Meldet jeden eintreffenden Hinweis, auch wenn der Spieler ihn nie schliesst. */
  readonly arrived = this.delivered.asObservable();

  /** @brief Verbindet; ein zweiter Aufruf ohne stop() ersetzt die erste Verbindung. */
  start(): void {
    this.stop();
    this.subscription = this.connect()
      .pipe(retry({ delay: RECONNECT_DELAY_MS }), repeat({ delay: RECONNECT_DELAY_MS }))
      .subscribe((message) => this.add(message));
  }

  /** @brief Trennt die Verbindung; die offenen Hinweise bleiben stehen. */
  stop(): void {
    this.subscription?.unsubscribe();
    this.subscription = null;
  }

  /**
   * @brief Entfernt einen Hinweis.
   *
   * @param id Id des Hinweises; eine unbekannte aendert nichts.
   */
  dismiss(id: number): void {
    this.received.update((notifications) => notifications.filter((notification) => notification.id !== id));
  }

  /** @brief Entfernt alle Hinweise. */
  dismissAll(): void {
    this.received.set([]);
  }

  private connect(): Observable<NotificationMessage> {
    return defer(() => this.auth.getValidAccessToken()).pipe(
      switchMap((token) =>
        token
          ? webSocket<NotificationMessage>({
              url: socketUrl('/ws/notifications/', token),
              openObserver: { next: () => this.opened.next() },
            })
          : EMPTY,
      ),
    );
  }

  private add(message: NotificationMessage): void {
    this.lastId += 1;
    const notification: Notification = { ...message, id: this.lastId };
    this.received.update((notifications) => [notification, ...notifications].slice(0, MAX_NOTIFICATIONS));
    this.delivered.next(message);
  }
}
