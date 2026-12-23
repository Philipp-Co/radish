import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { apiErrorMessage } from '../../../core/api-error';
import { ApiService, GameDetail } from '../../../core/api.service';
import { poll } from '../../../core/polling';
import { LobbySetupComponent } from './lobby-setup.component';
import { lobbyStatus } from './lobby-status';

/**
 * Wie oft die Lobby den Zustand des eigenen Spiels abfragt. Bewusst Polling
 * statt WebSocket: die Lobby braucht nur wenige, seltene Zustandswechsel
 * (Gegner da, Gegner weg, gestartet) -- so erfaehrt vor allem der zweite
 * Spieler, dass der Host gestartet hat.
 */
const POLL_INTERVAL_MS = 2000;

/**
 * Wartebereich nach dem Erstellen bzw. Beitreten (siehe radish/backend/api/
 * models/game_status.py, GameStatus): zeigt beide Spieler, laesst beide ihre
 * Armee und den Host das Punktelimit waehlen (LobbySetupComponent), dazu den
 * Host die Karte (aus api/client/maps/), und das Spiel starten, sobald ein
 * Gegner da ist. Fuehrt auf "Aktuelles Spiel" (CurrentGameComponent), sobald die
 * Spielinstanz bereit ist.
 *
 * Fragt auch ohne Spiel weiter ab: Wer hier steht und eine Einladung annimmt
 * oder verschickt, sieht das neue Spiel, ohne dass die Route wechselt.
 */
@Component({
  selector: 'app-lobby',
  imports: [FormsModule, LobbySetupComponent, RouterLink],
  template: `
    <section class="card">
      <h2>Lobby</h2>

      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }
      @if (pollFailed()) {
        <p class="error">Spielzustand konnte nicht geladen werden -- versuche es weiter...</p>
      }

      @if (loading()) {
        <p class="muted">Lade...</p>
      } @else {
        @if (game(); as current) {
          <div class="entry-info game">
            <span class="entry-title" [title]="current.name">{{ current.name }}</span>
            <span class="entry-meta">{{ current.points_limit }} Punkte</span>
          </div>
          <ul class="entry-list players">
            <li class="entry">
              <div class="entry-info">
                <span class="entry-title">{{ current.host_identifier }}</span>
                <span class="entry-meta">Host · {{ current.host_army_name ?? 'noch keine Armee' }}</span>
              </div>
            </li>
            <li class="entry">
              <div class="entry-info">
                @if (current.second_player_identifier) {
                  <span class="entry-title">{{ current.second_player_identifier }}</span>
                  <span class="entry-meta">{{ current.second_player_army_name ?? 'noch keine Armee' }}</span>
                } @else {
                  <span class="entry-meta">Freier Platz</span>
                }
              </div>
            </li>
          </ul>

          @if (current.status === 'lobby') {
            <app-lobby-setup [game]="current" (gameChange)="showGame($event)" />
          }
          @if (current.is_host && current.status === 'lobby') {
            <label class="map">
              Karte
              <select
                name="map"
                [disabled]="busy()"
                [ngModel]="selectedMap()"
                (ngModelChange)="selectedMap.set($event)"
              >
                <option value="" disabled>– Karte wählen –</option>
                @for (name of maps() ?? []; track name) {
                  <option [value]="name">{{ name }}</option>
                }
              </select>
            </label>
            @if (mapsError(); as message) {
              <p class="error">{{ message }}</p>
            } @else if (maps()?.length === 0) {
              <p class="muted">Es gibt noch keine Karte – ein Admin muss zuerst eine anlegen.</p>
            }
          }

          <p class="status">{{ status() }}</p>

          <div class="actions">
            @if (current.is_host && current.status === 'lobby') {
              <button
                type="button"
                [disabled]="!current.second_player_identifier || !selectedMap() || busy()"
                (click)="startGame()"
              >
                Spiel starten
              </button>
            }
            <button type="button" class="secondary" [disabled]="busy()" (click)="leaveGame()">
              Verlassen
            </button>
          </div>
        } @else {
          <p class="muted">
            {{ hadGame ? 'Das Spiel wurde beendet.' : 'Du bist gerade in keinem Spiel.' }}
          </p>
          <p><a routerLink="/games/list">Zu den offenen Spielen</a></p>
        }
      }
    </section>
  `,
  styles: [
    `
      /* Spiel und Spieler als Eintraege (.entry-* in styles.css). */
      .game {
        margin-bottom: 0.5rem;
      }
      .players {
        margin-bottom: 0.75rem;
      }
      .map {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .map select {
        max-width: 100%;
      }
      /* Aktionen wie ueberall rechts. */
      .actions {
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: 0.75rem;
        margin-top: 0.75rem;
      }
    `,
  ],
})
export class LobbyComponent implements OnInit, OnDestroy {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly game = signal<GameDetail | null>(null);
  readonly loading = signal(true);
  readonly busy = signal(false);
  /** Der Start-Aufruf laeuft -- die Spielinstanz setzt das Spiel gerade auf. */
  readonly starting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  /** Der letzte Abruf des Pollings ist fehlgeschlagen; der naechste versucht es erneut. */
  readonly pollFailed = signal(false);
  /** Die Karten zur Auswahl (nur der Host waehlt); null, solange sie laden. */
  readonly maps = signal<string[] | null>(null);
  readonly mapsError = signal<string | null>(null);
  /** Die gewaehlte Karte; leer, solange keine gewaehlt ist -- dann bleibt der Start gesperrt. */
  readonly selectedMap = signal('');

  protected readonly status = computed(() => {
    const game = this.game();
    return game === null ? '' : lobbyStatus(game, this.starting());
  });

  /** Ob diese Ansicht schon ein Spiel gesehen hat -- fuer "Das Spiel wurde beendet". */
  hadGame = false;

  private pollSubscription: Subscription | null = null;

  ngOnInit(): void {
    this.api.getMapNames().subscribe({
      next: (names) => this.maps.set(names),
      error: (err: HttpErrorResponse) =>
        this.mapsError.set(apiErrorMessage(err, 'Karten konnten nicht geladen werden.')),
    });

    this.pollSubscription = poll(POLL_INTERVAL_MS, () => this.api.getCurrentGame()).subscribe((response) => {
      this.loading.set(false);
      this.pollFailed.set(response === null);
      if (response !== null) {
        this.showGame(response.game);
      }
    });
  }

  ngOnDestroy(): void {
    this.stopPolling();
  }

  startGame(): void {
    this.busy.set(true);
    this.starting.set(true);
    this.errorMessage.set(null);
    this.api.startGame(this.selectedMap()).subscribe({
      next: (game) => {
        this.busy.set(false);
        this.starting.set(false);
        this.showGame(game);
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        this.starting.set(false);
        this.errorMessage.set(apiErrorMessage(err, 'Spiel konnte nicht gestartet werden.', { map: 'Karte' }));
      },
    });
  }

  leaveGame(): void {
    const started = this.game()?.status === 'running';
    const question = started
      ? 'Das Spiel ist schon gestartet und wird damit für beide Spieler beendet. Wirklich verlassen?'
      : 'Lobby wirklich verlassen?';
    if (!window.confirm(question)) {
      return;
    }
    this.busy.set(true);
    this.errorMessage.set(null);
    this.api.leaveGame().subscribe({
      next: () => {
        this.busy.set(false);
        this.stopPolling();
        void this.router.navigate(['/games/list']);
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        this.errorMessage.set(apiErrorMessage(err, 'Spiel konnte nicht verlassen werden.'));
      },
    });
  }

  protected showGame(game: GameDetail | null): void {
    this.game.set(game);
    if (game === null) {
      return;
    }
    this.hadGame = true;
    if (game.status === 'running') {
      this.stopPolling();
      void this.router.navigate(['/games/current']);
    }
  }

  private stopPolling(): void {
    this.pollSubscription?.unsubscribe();
    this.pollSubscription = null;
  }
}
