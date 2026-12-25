import { HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { apiErrorMessage } from '../../core/api-error';
import { ApiService, IMPRESSUM_VALUE_MAX_LENGTH, Impressum } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { ImpressumTile } from './impressum-tiles';

/**
 * @brief Eine Kachel des Impressums; Besucher lesen die Werte, Admins aendern sie direkt in der Kachel.
 *
 * Speichert nur die Werte dieser Kachel und behaelt sie danach selbst. Eingaben in anderen Kacheln
 * bleiben davon unberuehrt.
 */
@Component({
  selector: 'app-impressum-tile',
  imports: [FormsModule],
  template: `
    <article class="card text-card">
      <h2>{{ tile.heading }}</h2>
      @if (auth.isAdmin()) {
        <form (ngSubmit)="save()">
          @for (field of tile.fields; track field.key) {
            <label>
              {{ field.label }}
              <input
                type="text"
                autocomplete="off"
                [name]="field.key"
                [maxlength]="maxLength"
                [readonly]="saving()"
                [ngModel]="draft()[field.key]"
                (ngModelChange)="change(field.key, $event)"
              />
            </label>
          }
          @if (errorMessage(); as message) {
            <p class="error">{{ message }}</p>
          }
          <div class="entry-actions">
            <button type="submit" [disabled]="saving() || !changed()">Speichern</button>
            @if (saved() && !changed()) {
              <span role="status">Gespeichert.</span>
            }
          </div>
        </form>
      } @else {
        <p>
          @for (field of tile.fields; track field.key) {
            <span class="value">
              @if (field.labelled) {
                {{ field.label }}:
              }
              @if (field.key === 'email') {
                @if (stored().email; as email) {
                  <a [href]="'mailto:' + email">{{ email }}</a>
                }
              } @else {
                {{ stored()[field.key] }}
              }
            </span>
          }
        </p>
      }
    </article>
  `,
  styles: [
    `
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
      .value {
        display: block;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class ImpressumTileComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  /** @brief Ueberschrift und Felder der Kachel. */
  @Input({ required: true }) tile!: ImpressumTile;
  /** @brief Das geladene Impressum; spaetere Aenderungen daran uebernimmt die Kachel nicht. */
  @Input({ required: true }) impressum!: Impressum;

  protected readonly maxLength = IMPRESSUM_VALUE_MAX_LENGTH;
  protected readonly stored = signal<Partial<Impressum>>({});
  protected readonly draft = signal<Partial<Impressum>>({});
  protected readonly changed = computed(() =>
    this.tile.fields.some(({ key }) => this.draft()[key] !== this.stored()[key]),
  );
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly errorMessage = signal<string | null>(null);

  ngOnInit(): void {
    this.adopt(this.impressum);
  }

  protected change(key: keyof Impressum, value: string): void {
    this.draft.update((draft) => ({ ...draft, [key]: value }));
  }

  protected save(): void {
    if (this.saving() || !this.changed()) {
      return;
    }
    this.saving.set(true);
    this.saved.set(false);
    this.errorMessage.set(null);
    this.api.updateImpressum(this.draft()).subscribe({
      next: (impressum) => {
        this.adopt(impressum);
        this.saving.set(false);
        this.saved.set(true);
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.errorMessage.set(apiErrorMessage(err, 'Impressum konnte nicht gespeichert werden.', this.labels()));
      },
    });
  }

  private adopt(impressum: Impressum): void {
    const own = Object.fromEntries(this.tile.fields.map(({ key }) => [key, impressum[key]]));
    this.stored.set(own);
    this.draft.set(own);
  }

  private labels(): Record<string, string> {
    return Object.fromEntries(this.tile.fields.map(({ key, label }) => [key, label]));
  }
}
