import { DatePipe } from '@angular/common';
import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { excerpt } from './excerpt';

const TEXT_LENGTH = 128;

/** @brief Eine Kachel des Hubs, die einen laengeren Text ankuendigt und zu ihm fuehrt. */
export interface Teaser {
  id: number;
  title: string;
  /** Der ganze Text; gekuerzt wird erst in der Kachel. */
  text: string;
  link: string;
  /** Sprungmarke auf der Zielseite; ohne sie steht der Text allein auf seiner Seite. */
  fragment?: string;
  /** Zeitpunkt unter dem Titel, in ISO 8601; ohne ihn fehlt die Zeile. */
  date?: string;
}

/**
 * @brief Abschnitt des Hubs mit Kacheln untereinander: Titel und hoechstens 128 Zeichen Text.
 *
 * Ohne Kacheln zeigt er nichts, auch keine Ueberschrift: der Hub kommt auch ohne ihn aus.
 */
@Component({
  selector: 'app-teaser-list',
  imports: [DatePipe, RouterLink],
  template: `
    @if (teasers.length > 0) {
      <h2 class="tiles-heading">{{ heading }}</h2>
      <nav class="tiles" [attr.aria-label]="heading">
        @for (teaser of teasers; track teaser.id) {
          <a class="card tile" [routerLink]="teaser.link" [fragment]="teaser.fragment">
            <strong>{{ teaser.title }}</strong>
            @if (teaser.date; as date) {
              <time class="entry-meta" [attr.datetime]="date">{{ date | date: 'dd.MM.yyyy HH:mm' }}</time>
            }
            <span class="muted">{{ shorten(teaser.text) }}</span>
          </a>
        }
      </nav>
    }
  `,
  styles: [
    `
      .tiles {
        grid-template-columns: 1fr;
      }
      .tile {
        min-width: 0;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class TeaserListComponent {
  /** @brief Ueberschrift des Abschnitts. */
  @Input({ required: true }) heading!: string;
  /** @brief Die Kacheln in der Reihenfolge der Anzeige. */
  @Input({ required: true }) teasers!: Teaser[];

  protected shorten(text: string): string {
    return excerpt(text, TEXT_LENGTH);
  }
}
