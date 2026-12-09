import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import { AdminTerrainType, ApiService } from '../../../../core/api.service';

/**
 * Adminseite "Gelände": alle Tile-Typen in einer Tabelle, darüber eine Suchzeile
 * wie im Armee-Katalog (CatalogEditComponent) -- sie filtert beim Tippen in
 * Bezeichnung und Typname, ohne neue Anfrage. Ein Klick auf eine Zeile führt
 * zur Seite des Typs (TerrainDetailComponent), auf der sich Werte und Aussehen
 * ändern lassen.
 *
 * Anzulegen oder zu löschen gibt es nichts: die Typen gehören zum Spiel, jeder
 * steht genau einmal da (radish/backend/api/interfaces/admin/views/
 * admin_views.py, AdminTerrainTypeListView).
 */
@Component({
  selector: 'app-terrain-list',
  imports: [FormsModule, RouterLink],
  template: `
    <section class="card">
      <h2>Gelände</h2>
      <p class="muted">
        Was jeder Tile-Typ im Spiel bedeutet und wie er aussieht. Werte gelten ab dem nächsten
        Spielstart, das Aussehen ab dem nächsten Laden des Spiels.
      </p>

      <label class="search">
        Suche
        <input
          type="text"
          placeholder="Typ eingeben..."
          [ngModel]="searchTerm()"
          (ngModelChange)="searchTerm.set($event)"
        />
      </label>

      @if (loadError(); as message) {
        <p class="error">{{ message }}</p>
      } @else if (filtered(); as found) {
        <p class="muted count">
          @if (searchTerm().trim()) {
            {{ found.length }} von {{ terrain()?.length ?? 0 }} Typen
          } @else {
            {{ found.length }} Typen
          }
        </p>
        @if (found.length === 0) {
          <p class="muted">Keine Treffer.</p>
        } @else {
          <ul class="entry-list">
            @for (entry of found; track entry.code) {
              <!-- Ganze Zeile klickbar nur als Komfort; per Tastatur fuehrt der Link hin. -->
              <!-- eslint-disable-next-line @angular-eslint/template/click-events-have-key-events, @angular-eslint/template/interactive-supports-focus -->
              <li class="entry terrain" (click)="open(entry)">
                <div class="entry-info">
                  <a class="entry-title" [routerLink]="[entry.code]" (click)="$event.stopPropagation()">
                    {{ entry.label }}
                  </a>
                  <span class="entry-meta">
                    {{ entry.code }} ·
                    <abbr title="Bewegung: Betreten kostet 1 − MV, mindestens 1">MV</abbr>
                    {{ entry.movement_modifier }} ·
                    <abbr title="Deckung">CV</abbr> {{ entry.cover }}
                    @if (properties(entry) !== '–') {
                      · {{ properties(entry) }}
                    }
                  </span>
                  <span class="entry-meta">{{ lookSummary(entry) }}</span>
                </div>
              </li>
            }
          </ul>
        }
      } @else {
        <p class="muted">Lade...</p>
      }
    </section>
  `,
  styles: [
    `
      .search {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .count {
        margin: 0.75rem 0 0.25rem;
        font-size: 0.8rem;
      }
      /* Typen als Eintraege (.entry-* in styles.css). */
      .terrain {
        cursor: pointer;
      }
      .terrain:hover {
        background: var(--bg, #0b0b0d);
      }
      abbr {
        text-decoration: none;
      }
    `,
  ],
})
export class TerrainListComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Alle Typen in der Reihenfolge des Spiels; null, solange sie laden. */
  readonly terrain = signal<AdminTerrainType[] | null>(null);
  readonly loadError = signal<string | null>(null);
  /** Was in der Suchzeile steht -- filtert in Bezeichnung und Typname. */
  readonly searchTerm = signal('');

  readonly filtered = computed(() => {
    const all = this.terrain();
    const term = this.searchTerm().trim().toLowerCase();
    if (all === null || !term) {
      return all;
    }
    return all.filter((entry) => entry.label.toLowerCase().includes(term) || entry.code.includes(term));
  });

  ngOnInit(): void {
    this.api.listTerrainTypes().subscribe({
      next: (terrain) => this.terrain.set(terrain),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Gelände konnte nicht geladen werden.')),
    });
  }

  open(entry: AdminTerrainType): void {
    void this.router.navigate(['/games/admin/terrain', entry.code]);
  }

  lookSummary(entry: AdminTerrainType): string {
    return terrainLookSummary(entry);
  }

  /** Unbegehbar und sichtblockierend in einem Wort -- spart zwei Spalten. */
  properties(entry: AdminTerrainType): string {
    const flags = [entry.impassable ? 'unbegehbar' : '', entry.blocks_sight ? 'sichtblockierend' : ''];
    return flags.filter(Boolean).join(', ') || '–';
  }
}

/** Kurz, was ein Typ zeigt -- für Tabelle und Detailseite. */
export function terrainLookSummary(terrain: AdminTerrainType): string {
  const decor = terrain.decor.length === 1 ? '1 Dekoration' : `${terrain.decor.length} Dekorationen`;
  if (terrain.image_id === null) {
    return terrain.decor.length === 0 ? 'Würfel in Typfarbe' : decor;
  }
  return terrain.decor.length === 0 ? 'Grundbild' : `Grundbild, ${decor}`;
}
