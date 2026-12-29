import { Component, Input } from '@angular/core';

import { ArsenalEntry } from './arsenal';
import { EntryArticleComponent } from './entry-article.component';

/** @brief Ein Abschnitt des Arsenals als Karten, je Waffe oder Gegenstand eine; ohne Eintraege zeigt er nichts. */
@Component({
  selector: 'app-arsenal-entries',
  imports: [EntryArticleComponent],
  template: `
    @if (entries.length > 0) {
      <h3 [id]="anchor">{{ heading }}</h3>
    }
    @for (entry of entries; track entry.anchor) {
      <article class="card" [id]="entry.anchor">
        <h4>{{ entry.ref.name }}</h4>
        <p class="muted">
          @if (entry.weaponClass) {
            {{ entry.weaponClass }} ·
          }
          {{ entry.cost }} Punkte
        </p>
        <app-entry-article [ref]="entry.ref" [fluff]="entry.fluff" />
        <p class="values">
          @for (stat of entry.stats; track stat.short) {
            <span>
              <abbr [title]="stat.label">{{ stat.short }}</abbr>
              {{ stat.value }}
            </span>
          }
          @if (entry.effect) {
            <span>{{ entry.effect }}</span>
          }
        </p>
      </article>
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      h3,
      h4,
      p {
        margin: 0;
      }
      h4 {
        overflow-wrap: anywhere;
        hyphens: auto;
      }
      .card {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .values {
        display: flex;
        flex-wrap: wrap;
        gap: 0.25rem 1rem;
      }
      .values:empty {
        display: none;
      }
      abbr {
        color: var(--heading);
        font-weight: 600;
        text-decoration: none;
      }
    `,
  ],
})
export class ArsenalEntriesComponent {
  /** @brief Die Ueberschrift des Abschnitts. */
  @Input({ required: true }) heading!: string;
  /** @brief Id der Ueberschrift, Ziel des Inhaltsverzeichnisses. */
  @Input({ required: true }) anchor!: string;
  /** @brief Was der Abschnitt zeigt, in dieser Reihenfolge. */
  @Input({ required: true }) entries!: ArsenalEntry[];
}
