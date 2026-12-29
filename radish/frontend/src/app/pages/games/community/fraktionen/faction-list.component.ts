import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, FactionEntry } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { OrphanedArticlesComponent } from './orphaned-articles.component';

/**
 * @brief Seite "Fraktionen" unter /games/community/fraktionen: je Fraktion des Armeekatalogs eine Kachel.
 *
 * Fluff-Admins sehen darunter, welche Texte und Bilder zu keinem Eintrag des Katalogs mehr gehoeren.
 */
@Component({
  selector: 'app-faction-list',
  imports: [OrphanedArticlesComponent, RouterLink],
  template: `
    <h2 class="tiles-heading">Fraktionen</h2>
    @if (loadError(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    } @else if (factions(); as all) {
      <nav class="tiles" aria-label="Fraktionen">
        @for (faction of all; track faction.name) {
          <a class="card tile" [routerLink]="['/games/community/fraktionen', faction.name]">
            <strong>{{ faction.name }}</strong>
          </a>
        }
      </nav>
      @if (all.length === 0) {
        <p class="muted">Der Armeekatalog enthält noch keine Fraktion.</p>
      }
      @if (auth.isFluffAdmin()) {
        <app-orphaned-articles [factions]="all" />
      }
    } @else {
      <p class="muted">Lade...</p>
    }
  `,
  styles: [
    `
      p {
        margin: 0;
      }
      strong {
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class FactionListComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly factions = signal<FactionEntry[] | null>(null);
  protected readonly loadError = signal<string | null>(null);

  ngOnInit(): void {
    this.api.listFactions().subscribe({
      next: (factions) => this.factions.set(factions),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Die Fraktionen konnten nicht geladen werden.')),
    });
  }
}
