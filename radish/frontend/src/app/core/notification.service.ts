import { Injectable, inject, signal } from '@angular/core';
import { EMPTY, Observable, Subject, Subscription, defer, repeat, retry, switchMap } from 'rxjs';
import { webSocket } from 'rxjs/webSocket';

import { AuthService } from './auth.service';
import { NotificationSummary, mergeSummaries, parseSummary } from './notification-summary';
import { socketUrl } from './socket-url';

const RECONNECT_DELAY_MS = 10_000;

/** @brief So viele Hinweise haelt NotificationService hoechstens, je Absender einen; ein weiterer verdraengt den aeltesten. */
export const MAX_NOTIFICATIONS = 20;

/**
 * @brief Ein Hinweis, wie ihn das Backend ueber ws/notifications/ schickt.
 *
 * NotificationConsumer in radish/backend/api/interfaces/notifications/views/consumers.py.
 */
export interface NotificationMessage {
  /** Das verschickende Subsystem oder seine Komponente, z.B. "social.chat", nie ein Spieler (ADR 7). */
  sender: string;
  /** Text mit JSON: was seit dem letzten Hinweis dieses Absenders geschah, siehe parseSummary. */
  payload: string;
}

/** @brief Was von einem Absender offen steht; die Id gilt nur in diesem Tab, das Backend schickt keine. */
export interface Notification {
  id: number;
  sender: string;
  summary: NotificationSummary;
}

/**
 * @brief Empfaengt die Hinweise des angemeldeten Spielers und haelt sie, bis er sie schliesst.
 *
 * Zwischen start() und stop() steht die Verbindung. Endet sie, gleich warum, wird sie
 * mit frischem Token neu aufgebaut. Je Absender steht hoechstens ein Hinweis offen; kommt
 * ein weiterer, ergaenzt er den offenen. Das Backend loescht einen Hinweis beim Zustellen;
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

  /** @brief Die offenen Hinweise, der zuletzt ergaenzte zuerst; hoechstens MAX_NOTIFICATIONS. */
  readonly notifications = this.received.asReadonly();
  /** @brief Meldet jede geoeffnete Verbindung; davor kann der Spieler Hinweise verpasst haben. */
  readonly connected = this.opened.asObservable();
  /** @brief Meldet jeden eintreffenden Hinweis, wie ihn das Backend schickt; wer den payload braucht, packt ihn aus. */
  readonly arrived = this.delivered.asObservable();

  /** @brief Verbindet; ein zweiter Aufruf ohne stop() ersetzt die erste Verbindung. */
  start(): void {
    this.stop();
    this.subscription = this.connect()
      .pipe(retry({ delay: RECONNECT_DELAY_MS }), repeat({ delay: RECONNECT_DELAY_MS }))
      .subscribe((message) => {
        this.delivered.next(message);
        this.show(message);
      });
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

  private show({ sender, payload }: NotificationMessage): void {
    const newer = parseSummary(payload);
    const open = this.received().find((notification) => notification.sender === sender);
    const shown = open
      ? { ...open, summary: mergeSummaries(open.summary, newer) }
      : { id: this.nextId(), sender, summary: newer };
    this.received.update((notifications) =>
      [shown, ...notifications.filter((notification) => notification !== open)].slice(0, MAX_NOTIFICATIONS),
    );
  }

  private nextId(): number {
    this.lastId += 1;
    return this.lastId;
  }
}
