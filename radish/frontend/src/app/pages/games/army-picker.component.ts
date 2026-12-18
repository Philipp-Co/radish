import { Component, EventEmitter, Input, OnChanges, OnInit, Output, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, ArmyListEntry } from '../../core/api.service';

/**
 * Auswahl der eigenen Armee fuer "Spiel erstellen" und "Spiel beitreten",
 * als Dropdown. Laedt die Armeen selbst (api/client/armies/) und zeigt je
 * Armee Kosten, Spezies und Einheiten. Armeen ohne Einheiten oder ueber
 * pointsLimit stehen ausgegraut mit Grund in der Liste -- dieselben Regeln
 * prueft das Backend beim Erstellen/Beitreten (client_views._army_for_game).
 * Ist pointsLimit null (z.B. beim Beitreten, solange das Spiel unbekannt
 * ist), gilt nur die erste Regel.
 *
 * Bewusst ohne ngModel: die Komponente steht im Formular der Elternseite,
 * und ein ngModel hier wuerde sich dort als eigenes Feld anmelden.
 */
@Component({
  selector: 'app-army-picker',
  imports: [RouterLink],
  template: `
    @if (loading()) {
      <p class="muted">Lade Armeen...</p>
    } @else if (error()) {
      <p class="error">{{ error() }}</p>
    } @else if (armies().length === 0) {
      <p class="muted">
        Du hast noch keine Armee.
        <a routerLink="/games/armies/new">Armee erstellen</a>
      </p>
    } @else {
      <label>
        Armee
        <select name="army" (change)="onChange($event)">
          <option value="" disabled [selected]="selectedId === null">– Armee wählen –</option>
          @for (army of armies(); track army.id) {
            <option [value]="army.id" [selected]="army.id === selectedId" [disabled]="reason(army) !== null">
              {{ label(army) }}
            </option>
          }
        </select>
      </label>
    }
  `,
  styles: [
    `
      label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      select {
        width: 100%;
        min-width: 0;
      }
    `,
  ],
})
export class ArmyPickerComponent implements OnInit, OnChanges {
  private readonly api = inject(ApiService);

  @Input() pointsLimit: number | null = null;
  @Input() selectedId: number | null = null;
  @Output() readonly selectedIdChange = new EventEmitter<number | null>();

  readonly armies = signal<ArmyListEntry[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  ngOnInit(): void {
    this.api.listArmies().subscribe({
      next: (response) => {
        this.armies.set(response.armies);
        this.loading.set(false);
        this.dropInvalidSelection();
      },
      error: () => {
        this.error.set('Armeen konnten nicht geladen werden.');
        this.loading.set(false);
      },
    });
  }

  ngOnChanges(): void {
    // Ein geaendertes Punktelimit kann die gewaehlte Armee zu teuer machen.
    this.dropInvalidSelection();
  }

  /** Warum die Armee nicht waehlbar ist, oder null. */
  reason(army: ArmyListEntry): string | null {
    if (army.unit_count === 0) {
      return 'noch keine Einheiten';
    }
    if (this.pointsLimit !== null && army.total_cost > this.pointsLimit) {
      return `mehr als ${this.pointsLimit} Punkte`;
    }
    return null;
  }

  /** Text eines Eintrags im Dropdown: Name, dann die Angaben wie in .entry-meta der Listen. */
  label(army: ArmyListEntry): string {
    const units = `${army.unit_count} ${army.unit_count === 1 ? 'Einheit' : 'Einheiten'}`;
    const text = `${army.name} · ${army.total_cost} Punkte · ${army.species_name} · ${units}`;
    const reason = this.reason(army);
    return reason === null ? text : `${text} (${reason})`;
  }

  onChange(event: Event): void {
    const value = (event.target as HTMLSelectElement).value;
    this.select(Number(value));
  }

  select(id: number): void {
    this.selectedId = id;
    this.selectedIdChange.emit(id);
  }

  private dropInvalidSelection(): void {
    if (this.loading() || this.selectedId === null) {
      return;
    }
    const selected = this.armies().find((army) => army.id === this.selectedId);
    if (!selected || this.reason(selected) !== null) {
      this.selectedId = null;
      // Nicht synchron aus ngOnChanges heraus in die Elternkomponente
      // schreiben -- das waere eine Aenderung waehrend ihrer eigenen
      // Change Detection.
      queueMicrotask(() => this.selectedIdChange.emit(null));
    }
  }
}
