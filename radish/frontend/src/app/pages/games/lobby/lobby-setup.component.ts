import { HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';

import { apiErrorMessage } from '../../../core/api-error';
import { ApiService, GameDetail } from '../../../core/api.service';
import { ArmyPickerComponent } from '../army-picker.component';

/**
 * Punktegrenzen, zwischen denen der Host in der Lobby wählt.
 * Das Backend lässt nur dieselben zu (POINTS_LIMIT_CHOICES in
 * backend/api/models/game.py) -- beide zusammen ändern.
 */
export const POINTS_OPTIONS: readonly number[] = [500, 750, 1000];

/**
 * @brief Auswahl von Punktelimit (nur Host) und eigener Armee in der Lobby.
 *
 * Jede Wahl geht sofort ans Backend. Macht ein gesenktes Limit die Armee zu teuer,
 * zeigt die Auswahl keine mehr an; im Backend bleibt sie stehen, bis eine neue
 * gewaehlt ist.
 */
@Component({
  selector: 'app-lobby-setup',
  imports: [FormsModule, ArmyPickerComponent],
  template: `
    @if (errorMessage(); as message) {
      <p class="error">{{ message }}</p>
    }
    @if (game.is_host) {
      <label>
        Punkte
        <select name="pointsLimit" [ngModel]="game.points_limit" (ngModelChange)="choosePoints($event)">
          @for (points of pointsOptions; track points) {
            <option [ngValue]="points">{{ points }}</option>
          }
        </select>
        <span class="muted hint">Keine der beiden Armeen darf mehr Punkte kosten.</span>
      </label>
    }
    <app-army-picker
      [pointsLimit]="game.points_limit"
      [selectedId]="game.own_army_id ?? null"
      (selectedIdChange)="chooseArmy($event)"
    />
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
        margin-bottom: 0.75rem;
      }
      label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .hint {
        font-size: 0.8rem;
      }
      p {
        margin: 0;
      }
    `,
  ],
})
export class LobbySetupComponent {
  private readonly api = inject(ApiService);

  /** @brief Das eigene Spiel, noch in der Lobby. */
  @Input({ required: true }) game!: GameDetail;
  /** @brief Das Spiel, wie es das Backend nach einer Wahl liefert. */
  @Output() readonly gameChange = new EventEmitter<GameDetail>();

  protected readonly pointsOptions = POINTS_OPTIONS;
  protected readonly errorMessage = signal<string | null>(null);

  protected choosePoints(pointsLimit: number): void {
    this.save(this.api.choosePoints(pointsLimit), 'Punkte konnten nicht gewählt werden.');
  }

  protected chooseArmy(armyId: number | null): void {
    if (armyId !== null) {
      this.save(this.api.chooseArmy(armyId), 'Armee konnte nicht gewählt werden.');
    }
  }

  private save(choice: Observable<GameDetail>, fallback: string): void {
    this.errorMessage.set(null);
    choice.subscribe({
      next: (game) => this.gameChange.emit(game),
      error: (err: HttpErrorResponse) => this.errorMessage.set(apiErrorMessage(err, fallback)),
    });
  }
}
