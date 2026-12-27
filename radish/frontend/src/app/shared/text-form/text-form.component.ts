import { HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, OnInit, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';

import { apiErrorMessage } from '../../core/api-error';

/** @brief Ein Feld eines Textformulars, ohne optional ein Pflichtfeld; name ist der Feldname der API. */
export interface TextField<K extends string> {
  name: K;
  label: string;
  maxLength: number;
  /** Zeilen eines mehrzeiligen Felds; ohne Angabe ist es einzeilig. */
  rows?: number;
  /** Ob das Feld leer gespeichert werden darf. */
  optional?: boolean;
}

/**
 * @brief Formular aus einer Liste von Textfeldern, z.B. fuer News, "Radish sucht" und das Forum.
 *
 * Speichert selbst ueber store; schlaegt das fehl, bleiben die Eingaben stehen. Gespeichert wird erst, wenn
 * kein Pflichtfeld leer ist. Was zwischen den Tags steht (z.B. weitere Felder), erscheint ueber den Knoepfen;
 * seinen Wert ergaenzt store.
 */
@Component({
  selector: 'app-text-form',
  imports: [FormsModule],
  template: `
    <section class="card">
      <h3>{{ heading }}</h3>

      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }

      <form (ngSubmit)="save()">
        @for (field of fields; track field.name) {
          @if (field.rows) {
            <label>
              {{ field.label }}
              <textarea
                [name]="field.name"
                [attr.name]="field.name"
                [rows]="field.rows"
                [maxlength]="field.maxLength"
                [(ngModel)]="input[field.name]"
              ></textarea>
            </label>
            <span class="muted count">{{ input[field.name].length }}/{{ field.maxLength }}</span>
          } @else {
            <label>
              {{ field.label }}
              <input
                type="text"
                autocomplete="off"
                [name]="field.name"
                [attr.name]="field.name"
                [maxlength]="field.maxLength"
                [(ngModel)]="input[field.name]"
              />
            </label>
          }
        }
        <ng-content />
        <div class="entry-actions">
          <button type="submit" [disabled]="saving() || !canSave()">Speichern</button>
          <button type="button" class="secondary" [disabled]="saving()" (click)="cancelled.emit()">Abbrechen</button>
        </div>
      </form>
    </section>
  `,
  styles: [
    `
      h3 {
        margin: 0 0 0.75rem;
        font-size: 1rem;
      }
      form,
      label {
        display: flex;
        flex-direction: column;
      }
      form {
        gap: 0.75rem;
      }
      label {
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .count {
        align-self: flex-end;
        font-size: 0.8rem;
      }
    `,
  ],
})
export class TextFormComponent<T, K extends string> implements OnInit {
  /** @brief Die Ueberschrift ueber dem Formular. */
  @Input({ required: true }) heading!: string;
  /** @brief Die Felder in der Reihenfolge, in der sie erscheinen. */
  @Input({ required: true }) fields!: readonly TextField<K>[];
  /** @brief Womit die Felder beim Oeffnen gefuellt sind; null laesst sie leer. */
  @Input() values: Record<K, string> | null = null;
  /** @brief Sperrt das Speichern, z.B. solange ein weiteres Feld leer ist. */
  @Input() blocked = false;
  /** @brief Namen weiterer Felder fuer Fehlermeldungen, zum Feldnamen der API. */
  @Input() extraLabels: Record<string, string> = {};
  /** @brief Was der Benutzer liest, wenn das Backend keinen Grund fuer den Fehler nennt. */
  @Input() failureMessage = 'Speichern ist fehlgeschlagen.';
  /** @brief Speichert die Eingabe und liefert, was dann gespeichert ist. */
  @Input({ required: true }) store!: (input: Record<K, string>) => Observable<T>;
  /** @brief Was jetzt gespeichert ist. */
  @Output() readonly saved = new EventEmitter<T>();
  /** @brief Der Benutzer will nicht speichern. */
  @Output() readonly cancelled = new EventEmitter<void>();

  protected readonly saving = signal(false);
  protected readonly errorMessage = signal<string | null>(null);
  protected input = {} as Record<K, string>;

  ngOnInit(): void {
    for (const { name } of this.fields) {
      this.input[name] = this.values?.[name] ?? '';
    }
  }

  protected canSave(): boolean {
    return !this.blocked && this.fields.every(({ name, optional }) => optional || !!this.input[name].trim());
  }

  protected save(): void {
    if (this.saving() || !this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.errorMessage.set(null);
    this.store({ ...this.input }).subscribe({
      next: (stored) => this.saved.emit(stored),
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.errorMessage.set(apiErrorMessage(err, this.failureMessage, this.fieldLabels()));
      },
    });
  }

  private fieldLabels(): Record<string, string> {
    return { ...Object.fromEntries(this.fields.map(({ name, label }) => [name, label])), ...this.extraLabels };
  }
}
