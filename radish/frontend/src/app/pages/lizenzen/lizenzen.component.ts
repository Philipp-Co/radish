import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../core/api-error';
import { ApiService, License } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { NewLicenseComponent } from './new-license.component';

/**
 * @brief Seite "Lizenzen" unter "/lizenzen", ohne Anmeldung erreichbar.
 *
 * Listet die Schriften und Bibliotheken, die radish an den Browser ausliefert, je mit Verwendung,
 * Lizenz und Link zum Lizenztext. Die Liste kommt vom Backend; mit der Rolle "Radish-Admin" lassen
 * sich Eintraege hinzufuegen und entfernen, durchgesetzt wird die Rolle im Backend.
 */
@Component({
  selector: 'app-lizenzen',
  imports: [NewLicenseComponent],
  template: `
    <h1>Lizenzen</h1>
    <p class="muted">Diese Schriften und Bibliotheken liefert radish an deinen Browser aus.</p>

    @if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    } @else if (licenses(); as entries) {
      @if (removeError(); as message) {
        <p class="error">{{ message }}</p>
      }
      <section class="card">
        <ul class="entry-list">
          @for (entry of entries; track entry.id) {
            <li class="entry">
              <div class="entry-info">
                <span class="entry-title">{{ entry.name }}</span>
                <span class="entry-meta">{{ entry.license }} · {{ entry.usage }}</span>
              </div>
              <div class="entry-actions">
                <a [href]="entry.license_url" rel="noopener noreferrer">Lizenztext</a>
                @if (auth.isAdmin()) {
                  <button
                    type="button"
                    class="secondary danger"
                    [disabled]="removingId() !== null"
                    [attr.aria-label]="'Lizenz „' + entry.name + '“ entfernen'"
                    (click)="remove(entry)"
                  >
                    Entfernen
                  </button>
                }
              </div>
            </li>
          } @empty {
            <li class="muted">Noch keine Lizenzen eingetragen.</li>
          }
        </ul>
      </section>
      @if (auth.isAdmin()) {
        <app-new-license (added)="append($event)" />
      }
    } @else {
      <p class="muted">Lade...</p>
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }
      h1,
      p {
        margin: 0;
      }
      .danger {
        color: var(--danger);
      }
      @media (max-width: 480px) {
        .entry-actions {
          flex-direction: column;
          align-items: flex-end;
        }
      }
    `,
  ],
})
export class LizenzenComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly licenses = signal<License[] | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly removingId = signal<number | null>(null);
  protected readonly removeError = signal<string | null>(null);

  ngOnInit(): void {
    this.api.listLicenses().subscribe({
      next: (licenses) => this.licenses.set(licenses),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Lizenzen konnten nicht geladen werden.')),
    });
  }

  protected append(license: License): void {
    this.licenses.update((licenses) => [...(licenses ?? []), license]);
  }

  protected remove({ id, name }: License): void {
    if (!window.confirm(`Lizenz „${name}“ wirklich entfernen?`)) {
      return;
    }
    this.removingId.set(id);
    this.removeError.set(null);
    this.api.removeLicense(id).subscribe({
      next: () => {
        this.licenses.update((licenses) => (licenses ?? []).filter((license) => license.id !== id));
        this.removingId.set(null);
      },
      error: (err: HttpErrorResponse) => {
        this.removingId.set(null);
        this.removeError.set(apiErrorMessage(err, 'Lizenz konnte nicht entfernt werden.'));
      },
    });
  }
}
