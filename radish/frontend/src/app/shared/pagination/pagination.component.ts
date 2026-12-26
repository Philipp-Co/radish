import { Component, EventEmitter, Input, Output } from '@angular/core';

import { pageCount } from './page-count';

/** @brief Leiste zum Blaettern unter einer Liste, die das Backend seitenweise liefert. */
@Component({
  selector: 'app-pagination',
  template: `
    <nav class="pagination" aria-label="Seiten">
      <button class="secondary" type="button" [disabled]="disabled || page <= 1" (click)="pageChange.emit(page - 1)">
        ← Zurück
      </button>
      <span class="muted">Seite {{ page }} von {{ pageCount }}</span>
      <button
        class="secondary"
        type="button"
        [disabled]="disabled || page >= pageCount"
        (click)="pageChange.emit(page + 1)"
      >
        Weiter →
      </button>
    </nav>
  `,
  styles: [
    `
      .pagination {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        margin-top: 1rem;
        padding-top: 0.75rem;
        border-top: 1px solid var(--border);
      }
    `,
  ],
})
export class PaginationComponent {
  /** @brief Die angezeigte Seite, ab 1. */
  @Input({ required: true }) page!: number;
  /** @brief Zahl aller Eintraege ueber alle Seiten. */
  @Input({ required: true }) count!: number;
  /** @brief So viele Eintraege hat eine volle Seite; groesser als 0. */
  @Input({ required: true }) pageSize!: number;
  /** @brief Sperrt das Blaettern, z.B. solange ein Formular offen ist. */
  @Input() disabled = false;
  /** @brief Die Seite, zu der der Benutzer blaettern will. */
  @Output() readonly pageChange = new EventEmitter<number>();

  protected get pageCount(): number {
    return pageCount(this.count, this.pageSize);
  }
}
