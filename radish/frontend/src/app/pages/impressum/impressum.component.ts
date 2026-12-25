import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../core/api-error';
import { ApiService, Impressum } from '../../core/api.service';
import { ImpressumTileComponent } from './impressum-tile.component';
import { IMPRESSUM_TILES } from './impressum-tiles';

/**
 * @brief Seite "Impressum" unter "/impressum", ohne Anmeldung erreichbar.
 *
 * Kacheln und Felder stehen fest (impressum-tiles.ts), die Werte kommen vom Backend. Mit der Rolle
 * "Radish-Admin" lassen sie sich je Kachel aendern; durchgesetzt wird die Rolle im Backend.
 */
@Component({
  selector: 'app-impressum',
  imports: [ImpressumTileComponent],
  template: `
    <h1>Impressum</h1>
    @if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    } @else if (impressum(); as loaded) {
      @for (tile of tiles; track tile.heading) {
        <app-impressum-tile [tile]="tile" [impressum]="loaded" />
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
    `,
  ],
})
export class ImpressumComponent implements OnInit {
  private readonly api = inject(ApiService);

  protected readonly tiles = IMPRESSUM_TILES;
  protected readonly impressum = signal<Impressum | null>(null);
  protected readonly loadError = signal<string | null>(null);

  ngOnInit(): void {
    this.api.getImpressum().subscribe({
      next: (impressum) => this.impressum.set(impressum),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Impressum konnte nicht geladen werden.')),
    });
  }
}
