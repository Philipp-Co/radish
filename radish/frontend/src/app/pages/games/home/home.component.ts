import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService, GameDetail } from '../../../core/api.service';
import { AuthService } from '../../../core/auth.service';
import { NewestNewsComponent } from './newest-news.component';
import { NewestThreadsComponent } from './newest-threads.component';

/**
 * Startseite nach dem Login (siehe app.routes.ts, "games" leitet hierher
 * um) und Hub zu allen Bereichen unter /games. Begruesst den Spieler mit
 * seinem Namen aus dem Access-Token (siehe AuthService.displayName) und
 * hebt ein eigenes Spiel hervor, falls es eins gibt (siehe
 * api/client/game/current/) -- laufend geht es von dort zu "current", in
 * der Lobby zu "lobby". Ohne Spiel steht an derselben Stelle ein gleich
 * aufgebauter Platzhalter, damit die Kacheln darunter nicht springen.
 *
 * Darunter die neuesten News, die Kacheln und, nur mit Zugang zum Forum, die
 * neuesten Threads. Die Kacheln sind die einzige Navigation zwischen den
 * Bereichen (GamesShellComponent hat kein Menue): "Spielen" (PlayComponent),
 * "Community" und, nur mit der Rolle "Radish-Admin" oder "Admin-Armee", "Admin".
 */
@Component({
  selector: 'app-home',
  imports: [NewestNewsComponent, NewestThreadsComponent, RouterLink],
  template: `
    <section class="welcome">
      <h2>
        @if (auth.displayName(); as name) {
          Willkommen zurueck, {{ name }}
        } @else {
          Willkommen zurueck
        }
      </h2>
      <p class="muted">Was moechtest du als Naechstes tun?</p>
    </section>

    @if (game(); as current) {
      <section class="card current">
        <div class="entry-info">
          <p class="label muted">
            {{ current.status === 'running' ? 'Laufendes Spiel' : 'Wartet in der Lobby' }}
          </p>
          <p class="name entry-title" [title]="current.name">{{ current.name }}</p>
          <p class="entry-meta">
            {{ current.points_limit }} Punkte ·
            {{ current.host_army_name ?? '–' }} gegen
            {{ current.second_player_army_name ?? 'noch offen' }}
          </p>
        </div>
        <a class="button" [routerLink]="current.status === 'running' ? '/games/current' : '/games/lobby'">
          {{ current.status === 'running' ? 'Weiterspielen' : 'Zur Lobby' }}
        </a>
      </section>
    } @else {
      <!-- Gleich aufgebauter Platzhalter, damit die Kacheln darunter nicht
           springen, wenn ein Spiel dazukommt oder wegfaellt. Steht auch
           waehrend des Ladens da. -->
      <section class="card current placeholder">
        <div class="entry-info">
          <p class="label muted">Kein aktives Spiel</p>
          <p class="name entry-title">Gerade keine Partie</p>
          <p class="entry-meta">Erstelle ein Spiel oder tritt einem offenen bei.</p>
        </div>
        <a class="button" routerLink="/games/list">Spiel suchen</a>
      </section>
    }

    <app-newest-news />

    <section>
      <h2 class="tiles-heading">Persönlicher Bereich</h2>
      <nav class="tiles" aria-label="Persönlicher Bereich">
        <a class="card tile" routerLink="/games/play">
          <strong>Spielen</strong>
          <span class="muted">Spiele finden und erstellen, Armeen aufstellen, Regeln nachlesen.</span>
        </a>
        <a class="card tile" routerLink="/games/community">
          <strong>Community</strong>
          <span class="muted">Neues rund um radish und wie man mitmachen kann.</span>
        </a>
        @if (auth.canOpenAdmin()) {
          <a class="card tile" routerLink="/games/admin">
            <strong>Admin</strong>
            <span class="muted">{{ adminTasks() }}</span>
          </a>
        }
      </nav>
    </section>

    @if (auth.canUseForum()) {
      <app-newest-threads />
    }
  `,
  styles: [
    `
      /* Ein Abstand fuer alles: zwischen Begruessung, Spielkasten und
         Kacheln derselbe wie zwischen den Kacheln selbst (.tiles in styles.css). */
      :host {
        display: flex;
        flex-direction: column;
        gap: var(--tile-gap);
      }
      .welcome h2 {
        margin: 0 0 0.25rem;
        font-size: 1.5rem;
      }
      .welcome p {
        margin: 0;
      }
      /* Wie jeder Eintrag (.entry-* in styles.css): links Spiel und
         Infos, rechts der Button -- auch auf Handys. */
      .current {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        border-color: var(--tile-hover);
      }
      .current p {
        margin: 0;
      }
      .current .label {
        font-size: 0.8rem;
        text-transform: uppercase;
        /* zusaetzlich zum globalen Abstand (siehe styles.css) */
        letter-spacing: calc(var(--letter-spacing) + 0.05em);
      }
      .current .name {
        margin: 0.25rem 0;
        font-size: 1.125rem;
      }
      .current.placeholder {
        border-style: dashed;
      }
      /* Link im Look der globalen Buttons (siehe styles.css). */
      .button {
        flex: none;
        padding: 0.6rem 1.1rem;
        border: 1px solid var(--button-hover);
        border-radius: 6px;
        background: var(--button-bg);
        color: var(--button-text);
        font-weight: 600;
        text-decoration: none;
        transition: background 0.15s ease;
      }
      .button:hover {
        background: var(--button-hover);
      }
    `,
  ],
})
export class HomeComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  readonly game = signal<GameDetail | null>(null);

  protected readonly adminTasks = computed(() =>
    [
      this.auth.isAdmin() ? 'Game-Server, Karten und Gelände pflegen.' : '',
      this.auth.isArmyAdmin() ? 'Den Armeekatalog pflegen.' : '',
    ]
      .join(' ')
      .trim(),
  );

  ngOnInit(): void {
    // Schlaegt die Abfrage fehl, bleibt der Hinweis einfach weg -- die
    // Kacheln funktionieren auch ohne, und "Aktuelles Spiel" zeigt den
    // Fehler dann selbst an.
    this.api.getCurrentGame().subscribe({
      next: (response) => this.game.set(response.game),
      error: () => this.game.set(null),
    });
  }
}
