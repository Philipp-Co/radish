import { HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnInit, computed, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import { ForumNumberedEntry, ForumNumberedEntryInput } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { nextEntryNumber } from './entry-number';
import { NumberedEntryFormComponent } from './numbered-entry-form.component';

/** @brief Eine nummerierte Liste des Forums: wie ihre Eintraege heissen und wo sie gespeichert sind. */
export interface NumberedEntrySource {
  /** Ein weibliches Wort: es steht hinter "Neue" und "Die". */
  singular: string;
  plural: string;
  list: () => Observable<ForumNumberedEntry[]>;
  create: (input: ForumNumberedEntryInput) => Observable<ForumNumberedEntry>;
  update: (id: number, input: ForumNumberedEntryInput) => Observable<ForumNumberedEntry>;
  remove: (id: number) => Observable<void>;
}

/**
 * @brief Eine nummerierte Liste des Forums, z.B. die Regeln, nach der Nummer ihrer Eintraege; ohne Ueberschrift.
 *
 * Anlegen, aendern und loeschen sehen nur Forum-Admins, durchgesetzt wird das im Backend. Es ist hoechstens ein
 * Formular offen, und solange laesst sich nichts loeschen.
 */
@Component({
  selector: 'app-numbered-entries',
  imports: [NumberedEntryFormComponent],
  template: `
    @if (loadError(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (entries(); as all) {
      @for (entry of all; track entry.id) {
        @if (editing() === entry.id) {
          <app-numbered-entry-form
            [entry]="entry"
            [label]="source.singular"
            [store]="update"
            (saved)="reload()"
            (cancelled)="editing.set(null)"
          />
        } @else {
          <article class="card">
            <h3>{{ entry.number }}. {{ entry.name }}</h3>
            <p class="text">{{ entry.description }}</p>
            @if (deleteError()?.id === entry.id) {
              <p class="error" role="alert">{{ deleteError()?.message }}</p>
            }
            @if (auth.isForumAdmin()) {
              <div class="actions">
                <button
                  type="button"
                  class="secondary"
                  [disabled]="locked()"
                  [attr.aria-label]="source.singular + ' ' + entry.number + ' ändern'"
                  (click)="editing.set(entry.id)"
                >
                  Ändern
                </button>
                <button
                  type="button"
                  class="secondary danger"
                  [disabled]="locked()"
                  [attr.aria-label]="source.singular + ' ' + entry.number + ' löschen'"
                  (click)="remove(entry)"
                >
                  Löschen
                </button>
              </div>
            }
          </article>
        }
      } @empty {
        <p class="muted">Noch keine {{ source.plural }}.</p>
      }

      @if (auth.isForumAdmin()) {
        @if (editing() === 'new') {
          <app-numbered-entry-form
            [entry]="null"
            [label]="source.singular"
            [suggestedNumber]="nextNumber()"
            [store]="create"
            (saved)="reload()"
            (cancelled)="editing.set(null)"
          />
        } @else {
          <button type="button" class="new-entry" [disabled]="locked()" (click)="editing.set('new')">
            Neue {{ source.singular }}
          </button>
        }
      }
    } @else if (!loadError()) {
      <p class="muted">Lade...</p>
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
      p {
        margin: 0;
      }
      h3 {
        font-size: 1rem;
      }
      .text {
        margin-top: 0.5rem;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-top: 0.75rem;
      }
      .danger {
        color: var(--danger);
      }
      .new-entry {
        align-self: center;
      }
    `,
  ],
})
export class NumberedEntriesComponent implements OnInit {
  /** @brief Die Liste; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) source!: NumberedEntrySource;

  protected readonly auth = inject(AuthService);

  protected readonly create = (input: ForumNumberedEntryInput) => this.source.create(input);
  protected readonly update = (input: ForumNumberedEntryInput) => this.source.update(this.editing() as number, input);
  protected readonly entries = signal<ForumNumberedEntry[] | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly editing = signal<number | 'new' | null>(null);
  private readonly deleting = signal(false);
  protected readonly deleteError = signal<{ id: number; message: string } | null>(null);
  protected readonly locked = computed(() => this.editing() !== null || this.deleting());
  protected readonly nextNumber = computed(() => nextEntryNumber(this.entries() ?? []));

  ngOnInit(): void {
    this.load();
  }

  protected reload(): void {
    this.editing.set(null);
    this.load();
  }

  protected remove({ id, number, name }: ForumNumberedEntry): void {
    if (!window.confirm(`${this.source.singular} ${number} „${name}“ wirklich löschen?`)) {
      return;
    }
    this.deleting.set(true);
    this.deleteError.set(null);
    this.source.remove(id).subscribe({
      next: () => {
        this.deleting.set(false);
        this.reload();
      },
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        const fallback = `Die ${this.source.singular} konnte nicht gelöscht werden.`;
        this.deleteError.set({ id, message: apiErrorMessage(err, fallback) });
      },
    });
  }

  private load(): void {
    this.source.list().subscribe({
      next: (entries) => {
        this.entries.set(entries);
        this.loadError.set(null);
      },
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, `${this.source.plural} konnten nicht geladen werden.`)),
    });
  }
}
