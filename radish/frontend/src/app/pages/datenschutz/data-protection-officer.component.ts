import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { apiErrorMessage } from '../../core/api-error';
import { ApiService, Datenschutz, OFFICER_NAME_MAX_LENGTH } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';

/**
 * @brief Kachel "Datenschutzbeauftragter"; Besucher lesen Name und E-Mail, Admins aendern sie direkt darin.
 *
 * Laedt ihre Werte selbst: Schlaegt das fehl, bleibt der uebrige Text der Seite lesbar.
 */
@Component({
  selector: 'app-data-protection-officer',
  imports: [FormsModule],
  template: `
    <article class="card text-card">
      <h2>Datenschutzbeauftragter</h2>
      @if (loadError(); as message) {
        <p class="error">{{ message }}</p>
      } @else if (stored(); as officer) {
        @if (auth.isAdmin()) {
          <form (ngSubmit)="save()">
            <label>
              Name
              <input
                type="text"
                name="officer_name"
                autocomplete="off"
                [maxlength]="nameMaxLength"
                [readonly]="saving()"
                [(ngModel)]="name"
              />
            </label>
            <label>
              E-Mail
              <input type="text" name="officer_email" autocomplete="off" [readonly]="saving()" [(ngModel)]="email" />
            </label>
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
            {{ officer.officer_name }}<br />
            E-Mail:
            @if (officer.officer_email) {
              <a [href]="'mailto:' + officer.officer_email">{{ officer.officer_email }}</a>
            }
          </p>
        }
      } @else {
        <p class="muted">Lade...</p>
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
      p {
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class DataProtectionOfficerComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly nameMaxLength = OFFICER_NAME_MAX_LENGTH;
  protected readonly stored = signal<Datenschutz | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly name = signal('');
  protected readonly email = signal('');
  protected readonly changed = computed(
    () => this.name() !== this.stored()?.officer_name || this.email() !== this.stored()?.officer_email,
  );
  protected readonly saving = signal(false);
  protected readonly saved = signal(false);
  protected readonly errorMessage = signal<string | null>(null);

  ngOnInit(): void {
    this.api.getDatenschutz().subscribe({
      next: (datenschutz) => this.adopt(datenschutz),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Datenschutzbeauftragter konnte nicht geladen werden.')),
    });
  }

  protected save(): void {
    if (this.saving() || !this.changed()) {
      return;
    }
    this.saving.set(true);
    this.saved.set(false);
    this.errorMessage.set(null);
    this.api.updateDatenschutz({ officer_name: this.name(), officer_email: this.email() }).subscribe({
      next: (datenschutz) => {
        this.adopt(datenschutz);
        this.saving.set(false);
        this.saved.set(true);
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.errorMessage.set(
          apiErrorMessage(err, 'Datenschutzbeauftragter konnte nicht gespeichert werden.', {
            officer_name: 'Name',
            officer_email: 'E-Mail',
          }),
        );
      },
    });
  }

  private adopt(datenschutz: Datenschutz): void {
    this.stored.set(datenschutz);
    this.name.set(datenschutz.officer_name);
    this.email.set(datenschutz.officer_email);
  }
}
