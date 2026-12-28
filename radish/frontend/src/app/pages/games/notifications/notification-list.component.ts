import { Component, OnDestroy, OnInit, computed, inject } from '@angular/core';

import { NotificationService } from '../../../core/notification.service';
import { notificationLines } from './notification-lines';
import { notificationTitle } from './notification-title';

const MAX_VISIBLE = 3;

/**
 * @brief Die offenen Hinweise an den Spieler als Karten, auf jeder Seite unter /games.
 *
 * Je Absender eine Karte, die sagt, wer was wie oft getan hat. Zeigt die neuesten drei und
 * die Zahl der uebrigen; eine Karte bleibt und wird ergaenzt, bis der Spieler sie schliesst.
 * Solange die Komponente lebt, haelt NotificationService die Verbindung. Braucht die Rolle
 * "Player" (siehe GamesShellComponent). Der Bereich steht auch leer im DOM, damit
 * Screenreader neue Hinweise ansagen.
 */
@Component({
  selector: 'app-notification-list',
  template: `
    <section class="notifications" aria-label="Hinweise" aria-live="polite">
      @for (notification of visible(); track notification.id) {
        <article class="card notification">
          <div class="list-header">
            <h2>{{ notification.title }}</h2>
            <button
              type="button"
              [attr.aria-label]="'Hinweis schließen: ' + notification.title"
              (click)="service.dismiss(notification.id)"
            >
              Schließen
            </button>
          </div>
          <ul class="lines">
            @for (line of notification.lines; track line) {
              <li>{{ line }}</li>
            }
          </ul>
        </article>
      }
      @if (service.notifications().length > 1) {
        <div class="summary">
          @if (hiddenCount(); as count) {
            <span>Noch {{ count }} weitere</span>
          }
          <button type="button" (click)="service.dismissAll()">Alle schließen</button>
        </div>
      }
    </section>
  `,
  styles: [
    `
      :host {
        position: fixed;
        left: 1rem;
        bottom: 1rem;
        z-index: 30;
        width: 22rem;
        max-width: calc(100vw - 2rem);
      }
      .notifications {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        max-height: calc(100dvh - 5rem);
        overflow-y: auto;
      }
      .notification {
        flex-shrink: 0;
        margin: 0;
        padding: 0.75rem 1rem;
        border-color: var(--button-hover);
      }
      .list-header h2 {
        min-width: 0;
        margin: 0;
        font-size: 1rem;
        text-transform: none;
        overflow-wrap: anywhere;
      }
      button {
        flex-shrink: 0;
        padding: 0.45rem 0.9rem;
      }
      .lines {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        margin: 0.5rem 0;
        padding: 0;
        overflow-wrap: anywhere;
        list-style: none;
      }
      .summary {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 0.75rem;
        padding: 0.5rem 1rem;
        background: var(--bg);
        border: 1px solid var(--button-hover);
      }
      .summary span {
        margin-right: auto;
      }
      @media (max-width: 480px) {
        :host {
          top: 4rem;
          bottom: auto;
          left: 0.5rem;
          width: calc(100vw - 1rem);
          max-width: none;
        }
        .notifications {
          max-height: calc(100dvh - 8rem);
        }
      }
    `,
  ],
})
export class NotificationListComponent implements OnInit, OnDestroy {
  protected readonly service = inject(NotificationService);

  protected readonly visible = computed(() =>
    this.service
      .notifications()
      .slice(0, MAX_VISIBLE)
      .map(({ id, sender, summary }) => ({ id, title: notificationTitle(sender), lines: notificationLines(summary) })),
  );
  protected readonly hiddenCount = computed(() => this.service.notifications().length - this.visible().length);

  ngOnInit(): void {
    this.service.start();
  }

  ngOnDestroy(): void {
    this.service.stop();
  }
}
