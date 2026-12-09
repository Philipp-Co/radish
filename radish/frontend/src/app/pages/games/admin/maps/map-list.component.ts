import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService } from '../../../../core/api.service';

/**
 * Adminseite "Karten": die Namen aller Karten, je mit einem Link in den Editor
 * (MapEditComponent unter edit/<name>) und zum Löschen; dazu der Weg zu einer
 * neuen Karte (new). Mehr als den Namen liefert die Liste nicht -- er ist
 * eindeutig, alles Weitere zeigt der Editor.
 */
@Component({
  selector: 'app-map-list',
  imports: [RouterLink],
  template: `
    <section class="card">
      <div class="list-header">
        <h2>Karten</h2>
        <button type="button" (click)="createMap()">Neue Karte</button>
      </div>
      <p class="muted">
        Die Karten, auf denen gespielt werden kann: Gelände, Höhen und Siegfelder, höchstens 16 × 16
        Felder.
      </p>

      @if (error(); as message) {
        <p class="error">{{ message }}</p>
      }

      @if (maps(); as names) {
        @if (names.length === 0) {
          <p class="muted">Noch keine Karte angelegt.</p>
        } @else {
          <ul class="entry-list">
            @for (name of names; track name) {
              <li class="entry">
                <div class="entry-info">
                  <a class="entry-title" [routerLink]="['edit', name]" [title]="name">{{ name }}</a>
                </div>
                <div class="entry-actions">
                  <button
                    type="button"
                    class="secondary"
                    [disabled]="deleting() === name"
                    [attr.aria-label]="'Karte ' + name + ' löschen'"
                    (click)="remove(name)"
                  >
                    Löschen
                  </button>
                </div>
              </li>
            }
          </ul>
        }
      } @else if (loadError(); as message) {
        <p class="error">{{ message }}</p>
      } @else {
        <p class="muted">Lade ...</p>
      }
    </section>
  `,
  styles: [
    `
      /* Eintraege (.entry-list) global in styles.css. */
    `,
  ],
})
export class MapListComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly maps = signal<string[] | null>(null);
  readonly loadError = signal<string | null>(null);
  readonly error = signal<string | null>(null);
  /** Die Karte, deren Löschen gerade läuft. */
  readonly deleting = signal<string | null>(null);

  ngOnInit(): void {
    this.api.listMaps().subscribe({
      next: (names) => this.maps.set(names),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Karten konnten nicht geladen werden.')),
    });
  }

  createMap(): void {
    void this.router.navigate(['/games/admin/maps/new']);
  }

  remove(name: string): void {
    if (!confirm(`Karte „${name}“ wirklich löschen?`)) {
      return;
    }
    this.deleting.set(name);
    this.error.set(null);
    this.api.deleteMap(name).subscribe({
      next: () => {
        this.deleting.set(null);
        this.maps.update((names) => names?.filter((entry) => entry !== name) ?? null);
      },
      error: (err: HttpErrorResponse) => {
        this.deleting.set(null);
        this.error.set(apiErrorMessage(err, `Karte „${name}“ nicht gelöscht.`));
      },
    });
  }
}
