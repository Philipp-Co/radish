import { HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Output, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { apiErrorMessage } from '../../core/api-error';
import {
  ApiService,
  LICENSE_URL_MAX_LENGTH,
  LICENSE_VALUE_MAX_LENGTH,
  License,
  LicenseInput,
} from '../../core/api.service';

const FIELDS: { key: keyof LicenseInput; label: string; maxLength: number }[] = [
  { key: 'name', label: 'Name', maxLength: LICENSE_VALUE_MAX_LENGTH },
  { key: 'usage', label: 'Verwendung', maxLength: LICENSE_VALUE_MAX_LENGTH },
  { key: 'license', label: 'Lizenz', maxLength: LICENSE_VALUE_MAX_LENGTH },
  { key: 'license_url', label: 'Adresse des Lizenztexts', maxLength: LICENSE_URL_MAX_LENGTH },
];

const EMPTY: LicenseInput = { name: '', usage: '', license: '', license_url: '' };

/** @brief Kachel, in der ein Admin eine Lizenz hinzufuegt; schlaegt das fehl, bleiben die Eingaben stehen. */
@Component({
  selector: 'app-new-license',
  imports: [FormsModule],
  template: `
    <section class="card text-card">
      <h2>Lizenz hinzufügen</h2>
      <form (ngSubmit)="add()">
        @for (field of fields; track field.key) {
          <label>
            {{ field.label }}
            <input
              type="text"
              autocomplete="off"
              [name]="field.key"
              [maxlength]="field.maxLength"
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
          <button type="submit" [disabled]="saving() || !complete()">Hinzufügen</button>
        </div>
      </form>
    </section>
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
    `,
  ],
})
export class NewLicenseComponent {
  private readonly api = inject(ApiService);

  /** @brief Die Lizenz, wie sie jetzt gespeichert ist. */
  @Output() readonly added = new EventEmitter<License>();

  protected readonly fields = FIELDS;
  protected readonly draft = signal(EMPTY);
  protected readonly complete = computed(() => Object.values(this.draft()).every((value) => value.trim()));
  protected readonly saving = signal(false);
  protected readonly errorMessage = signal<string | null>(null);

  protected change(key: keyof LicenseInput, value: string): void {
    this.draft.update((draft) => ({ ...draft, [key]: value }));
  }

  protected add(): void {
    if (this.saving() || !this.complete()) {
      return;
    }
    this.saving.set(true);
    this.errorMessage.set(null);
    this.api.addLicense(this.draft()).subscribe({
      next: (license) => {
        this.saving.set(false);
        this.draft.set(EMPTY);
        this.added.emit(license);
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        const labels = Object.fromEntries(FIELDS.map(({ key, label }) => [key, label]));
        this.errorMessage.set(apiErrorMessage(err, 'Lizenz konnte nicht hinzugefügt werden.', labels));
      },
    });
  }
}
