import { DatePipe } from '@angular/common';
import { Component, Input } from '@angular/core';

/** @brief Wer einen Thread oder Post wann geschrieben und zuletzt geaendert hat, in einer Zeile. */
@Component({
  selector: 'app-byline',
  imports: [DatePipe],
  template: `
    {{ entry.author_name }} ·
    <time [attr.datetime]="entry.created_at">{{ entry.created_at | date: 'dd.MM.yyyy HH:mm' }}</time>
    @if (entry.updated_at; as updatedAt) {
      · geändert <time [attr.datetime]="updatedAt">{{ updatedAt | date: 'dd.MM.yyyy HH:mm' }}</time>
    }
  `,
  styles: [
    `
      :host {
        display: block;
        color: var(--text-dim);
        font-size: 0.875rem;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class BylineComponent {
  /** @brief Der Thread oder Post. */
  @Input({ required: true }) entry!: { author_name: string; created_at: string; updated_at: string | null };
}
