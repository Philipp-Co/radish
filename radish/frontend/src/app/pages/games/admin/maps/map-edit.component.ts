import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import { AdminMap, AdminTerrainType, ApiService } from '../../../../core/api.service';
import {
  MAP_HEIGHT_MAX,
  MAP_NAME_MAX_LENGTH,
  MAP_WIDTH_MAX,
  MAP_Z_MAX,
  MapCell,
  MapDraft,
  MapTool,
  applyTool,
  blankDraft,
  draftFromMap,
  draftHeight,
  draftToInput,
  draftWidth,
  fillDraft,
  resizeDraft,
  sameMap,
  terrainColor,
} from './map-draft';

const FIELD_LABELS: Record<string, string> = {
  name: 'Name',
  rows: 'Gelände',
  heights: 'Höhen',
  victory_tiles: 'Siegfelder',
};

/** Womit eine neue Karte beginnt: so groß wie es geht, ganz Wiese. */
const NEW_MAP_TERRAIN = 'meadow';

/**
 * Der Editor einer Karte: new für eine neue, edit/<name> für eine bestehende
 * (erreicht über MapListComponent). Oben Name und Größe, darunter die Werkzeuge
 * -- ein Geländetyp, eine Höhe oder Siegfelder -- und die Karte selbst, Feld
 * für Feld in den Farben des Clients. Ein Klick wendet das Werkzeug auf ein
 * Feld an; mit gedrückter Maustaste lassen sich Gelände und Höhe über mehrere
 * Felder ziehen.
 *
 * Gespeichert wird die ganze Karte auf einmal (PUT ersetzt sie). Ob das Spiel
 * sie so laden würde -- Siegfelder nur auf Land etwa --, prüft das Backend;
 * seine Meldung erscheint unter dem Namen.
 */
@Component({
  selector: 'app-map-edit',
  imports: [FormsModule, RouterLink],
  template: `
    <p class="back"><a routerLink="/games/admin/maps">← Karten</a></p>

    @if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    }

    @if (draft(); as map) {
      <section class="card">
        <h2>{{ originalName() ?? 'Neue Karte' }}</h2>
        <form class="head" (ngSubmit)="save()">
          <label class="grow">
            Name
            <input
              type="text"
              name="name"
              [maxlength]="nameMax"
              placeholder="z.B. Lichtungen im Wald"
              [ngModel]="map.name"
              (ngModelChange)="setName($event)"
            />
          </label>
          <div class="actions">
            <button type="submit" [disabled]="!canSave()">
              {{ saving() ? 'Speichere...' : originalName() === null ? 'Anlegen' : 'Speichern' }}
            </button>
            @if (originalName() !== null) {
              @if (changed()) {
                <button type="button" class="secondary" [disabled]="saving()" (click)="discard()">Verwerfen</button>
              }
              <button type="button" class="secondary" [disabled]="saving()" (click)="remove()">Löschen</button>
            }
          </div>
        </form>
        <p class="muted hint">Eindeutig, höchstens {{ nameMax }} Zeichen, kein „/“.</p>
        @if (error(); as message) {
          <p class="error">{{ message }}</p>
        }
        @if (notice(); as message) {
          <p class="success">{{ message }}</p>
        }

        <form class="size" (ngSubmit)="resize()">
          <label>
            Breite
            <input type="number" name="width" min="1" [max]="widthMax" [(ngModel)]="width" />
          </label>
          <label>
            Höhe
            <input type="number" name="height" min="1" [max]="heightMax" [(ngModel)]="height" />
          </label>
          <button type="submit" class="secondary" [disabled]="!canResize()">Größe übernehmen</button>
          <span class="muted hint">
            Jetzt {{ mapWidth() }} × {{ mapHeight() }}. Neue Felder bekommen das gewählte Gelände, was
            außerhalb liegt, fällt weg.
          </span>
        </form>
      </section>

      <section class="card editor">
        <div class="tools">
          <h3>Gelände</h3>
          <div class="palette" role="group" aria-label="Gelände">
            @for (type of terrain(); track type.code) {
              <button
                type="button"
                class="tool"
                [class.active]="selectedTerrain() === type.code"
                [attr.aria-pressed]="selectedTerrain() === type.code"
                (click)="selectTool({ kind: 'terrain', terrain: type.code })"
              >
                <span class="swatch" [style.background]="color(type.code)"></span>
                {{ type.label }}
              </button>
            }
          </div>

          <h3>Höhe und Siegfelder</h3>
          <div class="row">
            <div class="heights" role="group" aria-label="Höhe">
              @for (z of zLevels; track z) {
                <button
                  type="button"
                  class="tool"
                  [class.active]="selectedZ() === z"
                  [attr.aria-pressed]="selectedZ() === z"
                  (click)="selectTool({ kind: 'height', z })"
                >
                  {{ z }}
                </button>
              }
            </div>
            <button
              type="button"
              class="tool"
              [class.active]="tool().kind === 'victory'"
              [attr.aria-pressed]="tool().kind === 'victory'"
              (click)="selectTool({ kind: 'victory' })"
            >
              ★ setzen / entfernen
            </button>
          </div>
          <p class="muted hint">
            Ein Klick wendet das Werkzeug auf ein Feld an, mit gedrückter Maustaste Gelände und Höhe auch
            über mehrere. Siegfelder müssen die Spieler halten, um zu gewinnen; sie liegen nur auf Land,
            nicht auf Wasser, Drachenzähnen oder Leere.
          </p>
          @if (selectedTerrain(); as code) {
            <button type="button" class="secondary fill" (click)="fill(code)">Alles mit {{ label(code) }} füllen</button>
          }
        </div>

        <div class="grid" role="group" aria-label="Karte" [style.grid-template-columns]="columns()">
          @for (row of map.cells; track y; let y = $index) {
            @for (cell of row; track x; let x = $index) {
              <button
                type="button"
                class="cell"
                [style.background]="color(cell.terrain)"
                [attr.aria-label]="cellLabel(cell, x, y)"
                [title]="cellLabel(cell, x, y)"
                (pointerdown)="paintStart($event, x, y)"
                (pointerenter)="paintOver($event, x, y)"
                (click)="paintByKey($event, x, y)"
              >
                @if (cell.victory) {
                  <span class="victory">★</span>
                }
                @if (cell.z > 0) {
                  <span class="z">{{ cell.z }}</span>
                }
              </button>
            }
          }
        </div>
      </section>
    } @else if (!loadError()) {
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
      .back {
        margin: 0;
        font-size: 0.9rem;
      }
      h2 {
        overflow-wrap: anywhere;
      }
      h3 {
        margin: 0.75rem 0 0.4rem;
        font-size: 0.95rem;
      }
      .hint {
        font-size: 0.85rem;
      }
      .head,
      .size {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-end;
        gap: 0.75rem;
      }
      .size {
        margin-top: 1rem;
      }
      .head label,
      .size label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .head label.grow {
        flex: 1;
        min-width: 14rem;
      }
      .size input {
        width: 5rem;
      }
      .actions {
        display: flex;
        gap: 0.5rem;
      }
      .success {
        color: var(--accent, #5fb9a3);
      }
      /* Der Rahmen der Spielseiten ist hoechstens 640px breit: die Werkzeuge
         stehen deshalb als knappe Leiste ueber der Karte statt daneben. */
      .editor {
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }
      .tools h3:first-child {
        margin-top: 0;
      }
      .palette,
      .heights,
      .row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.25rem;
      }
      .row {
        gap: 0.75rem;
      }
      .tool {
        display: flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.25rem 0.5rem;
        font-size: 0.8rem;
        font-weight: 400;
      }
      .tool.active {
        border-color: var(--accent, #5fb9a3);
        color: var(--accent, #5fb9a3);
      }
      .swatch {
        display: inline-block;
        width: 1rem;
        height: 1rem;
        border-radius: 3px;
        border: 1px solid rgba(255, 255, 255, 0.3);
      }
      .fill {
        margin-top: 0.5rem;
        font-size: 0.85rem;
        padding: 0.3rem 0.6rem;
      }
      .grid {
        display: grid;
        gap: 2px;
        user-select: none;
        touch-action: none;
      }
      /* Hoechstens 2rem gross; auf schmalen Displays schrumpfen die Felder
         mit, damit die ganze Karte in die Karte (.card) passt. */
      .cell {
        position: relative;
        width: 100%;
        aspect-ratio: 1;
        padding: 0;
        border: 1px solid rgba(0, 0, 0, 0.35);
        border-radius: 3px;
        color: #fff;
        text-shadow: 0 0 2px #000;
        font-size: 0.75rem;
      }
      .cell:hover:not(:disabled) {
        outline: 2px solid var(--heading, #cca300);
        outline-offset: -2px;
      }
      .victory {
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #ffd400;
        font-size: 1rem;
      }
      .z {
        position: absolute;
        right: 2px;
        bottom: 0;
      }
    `,
  ],
})
export class MapEditComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly nameMax = MAP_NAME_MAX_LENGTH;
  readonly widthMax = MAP_WIDTH_MAX;
  readonly heightMax = MAP_HEIGHT_MAX;
  readonly zLevels = Array.from({ length: MAP_Z_MAX + 1 }, (_, z) => z);
  readonly color = terrainColor;

  /** Die Tile-Typen für die Palette, in der Reihenfolge des Spiels. */
  readonly terrain = signal<AdminTerrainType[]>([]);
  /** Der Name, unter dem die Karte gespeichert ist; null für eine neue. */
  readonly originalName = signal<string | null>(null);
  /** Der gespeicherte Stand; null für eine neue Karte. */
  readonly saved = signal<MapDraft | null>(null);
  readonly draft = signal<MapDraft | null>(null);
  readonly tool = signal<MapTool>({ kind: 'terrain', terrain: NEW_MAP_TERRAIN });

  readonly loadError = signal<string | null>(null);
  readonly error = signal<string | null>(null);
  readonly notice = signal<string | null>(null);
  readonly saving = signal(false);

  /** Was in den Feldern der Größe steht -- gilt erst mit "Größe übernehmen". */
  width = MAP_WIDTH_MAX;
  height = MAP_HEIGHT_MAX;

  readonly mapWidth = computed(() => {
    const draft = this.draft();
    return draft ? draftWidth(draft) : 0;
  });
  readonly mapHeight = computed(() => {
    const draft = this.draft();
    return draft ? draftHeight(draft) : 0;
  });
  readonly columns = computed(() => `repeat(${this.mapWidth()}, minmax(0, 2rem))`);
  readonly changed = computed(() => {
    const draft = this.draft();
    const saved = this.saved();
    return draft !== null && (saved === null || !sameMap(draft, saved));
  });
  readonly canSave = computed(
    () => !this.saving() && this.changed() && (this.draft()?.name.trim() ?? '') !== '',
  );
  readonly selectedTerrain = computed(() => {
    const tool = this.tool();
    return tool.kind === 'terrain' ? tool.terrain : null;
  });
  readonly selectedZ = computed(() => {
    const tool = this.tool();
    return tool.kind === 'height' ? tool.z : null;
  });

  ngOnInit(): void {
    this.api.listTerrainTypes().subscribe({
      next: (types) => this.terrain.set(types),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Geländetypen konnten nicht geladen werden.')),
    });

    const name = this.route.snapshot.paramMap.get('name');
    if (name === null) {
      this.draft.set(blankDraft(MAP_WIDTH_MAX, MAP_HEIGHT_MAX, NEW_MAP_TERRAIN));
      return;
    }
    // Nach dem Anlegen kommt man von "new" hierher (siehe save()) -- die
    // Bestaetigung reist im History-State mit, wie bei ArmyEditComponent.
    if ((history.state as { created?: boolean } | null)?.created) {
      this.notice.set('Karte angelegt.');
    }
    this.api.getMap(name).subscribe({
      next: (map) => this.loaded(map),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, `Karte „${name}“ konnte nicht geladen werden.`)),
    });
  }

  label(code: string): string {
    return this.terrain().find((type) => type.code === code)?.label ?? code;
  }

  cellLabel(cell: MapCell, x: number, y: number): string {
    const parts = [`Feld (${x}, ${y}): ${this.label(cell.terrain)}`];
    if (cell.z > 0) {
      parts.push(`Höhe ${cell.z}`);
    }
    if (cell.victory) {
      parts.push('Siegfeld');
    }
    return parts.join(', ');
  }

  setName(name: string): void {
    this.draft.update((draft) => (draft ? { ...draft, name } : draft));
  }

  selectTool(tool: MapTool): void {
    this.tool.set(tool);
  }

  /** Maustaste gedrückt: das Werkzeug auf dieses Feld -- der Beginn eines Strichs. */
  paintStart(event: PointerEvent, x: number, y: number): void {
    if (event.button === 0) {
      this.apply(x, y);
    }
  }

  /** Mit gedrückter Maustaste auf ein weiteres Feld: Gelände und Höhe malen weiter, Siegfelder nicht. */
  paintOver(event: PointerEvent, x: number, y: number): void {
    if ((event.buttons & 1) === 1 && this.tool().kind !== 'victory') {
      this.apply(x, y);
    }
  }

  /**
   * Ein Klick über die Tastatur (Enter, Leertaste) hat detail 0; einen mit der
   * Maus hat paintStart schon erledigt.
   */
  paintByKey(event: MouseEvent, x: number, y: number): void {
    if (event.detail === 0) {
      this.apply(x, y);
    }
  }

  canResize(): boolean {
    const draft = this.draft();
    return (
      draft !== null &&
      isSize(this.width, MAP_WIDTH_MAX) &&
      isSize(this.height, MAP_HEIGHT_MAX) &&
      (Number(this.width) !== draftWidth(draft) || Number(this.height) !== draftHeight(draft))
    );
  }

  resize(): void {
    if (!this.canResize()) {
      return;
    }
    const terrain = this.selectedTerrain() ?? NEW_MAP_TERRAIN;
    this.draft.update((draft) =>
      draft ? resizeDraft(draft, Number(this.width), Number(this.height), terrain) : draft,
    );
  }

  fill(terrain: string): void {
    if (!confirm(`Alle Felder mit ${this.label(terrain)} füllen? Höhen und Siegfelder gehen dabei verloren.`)) {
      return;
    }
    this.draft.update((draft) => (draft ? fillDraft(draft, terrain) : draft));
  }

  discard(): void {
    const saved = this.saved();
    if (saved) {
      this.show(saved);
    }
  }

  save(): void {
    const draft = this.draft();
    if (!draft || !this.canSave()) {
      return;
    }
    const originalName = this.originalName();
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    const input = draftToInput(draft);
    const request = originalName === null ? this.api.createMap(input) : this.api.updateMap(originalName, input);
    request.subscribe({
      next: (map) => {
        this.saving.set(false);
        this.loaded(map);
        if (originalName === null) {
          // Von "new" nach edit/<name>: dort entsteht eine neue Instanz, die die
          // Karte selbst laedt.
          void this.router.navigate(['/games/admin/maps/edit', map.name], {
            replaceUrl: true,
            state: { created: true },
          });
          return;
        }
        this.notice.set('Karte gespeichert.');
        if (map.name !== originalName) {
          // Umbenannt: dieselbe Route mit anderem Namen, die Instanz bleibt.
          void this.router.navigate(['/games/admin/maps/edit', map.name], { replaceUrl: true });
        }
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.error.set(apiErrorMessage(err, 'Karte nicht gespeichert.', FIELD_LABELS));
      },
    });
  }

  remove(): void {
    const name = this.originalName();
    if (name === null || !confirm(`Karte „${name}“ wirklich löschen?`)) {
      return;
    }
    this.saving.set(true);
    this.error.set(null);
    this.api.deleteMap(name).subscribe({
      next: () => {
        this.saving.set(false);
        void this.router.navigate(['/games/admin/maps']);
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.error.set(apiErrorMessage(err, `Karte „${name}“ nicht gelöscht.`));
      },
    });
  }

  private apply(x: number, y: number): void {
    const tool = this.tool();
    this.draft.update((draft) => (draft ? applyTool(draft, x, y, tool) : draft));
  }

  private loaded(map: AdminMap): void {
    const draft = draftFromMap(map);
    this.originalName.set(map.name);
    this.saved.set(draft);
    this.show(draft);
  }

  /** Setzt den Editor auf "draft", die Felder der Größe mit. */
  private show(draft: MapDraft): void {
    this.draft.set(draft);
    this.width = draftWidth(draft);
    this.height = draftHeight(draft);
  }
}

/** Eine ganze Zahl von 1 bis "max" -- aus einem Zahlenfeld kann auch Text oder null kommen. */
function isSize(value: unknown, max: number): boolean {
  const number = Number(value);
  return value !== null && value !== '' && Number.isInteger(number) && number >= 1 && number <= max;
}
