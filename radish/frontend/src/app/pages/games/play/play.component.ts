import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

/** @brief Seite "Spielen" unter /games/play: die Kacheln zu allem, was mit dem Spielen zu tun hat. */
@Component({
  selector: 'app-play',
  imports: [RouterLink],
  template: `
    <h2 class="tiles-heading">Spielen</h2>
    <nav class="tiles" aria-label="Spielen">
      <a class="card tile" routerLink="/games/current">
        <strong>Aktuelles Spiel</strong>
        <span class="muted">Zurück ins eigene laufende Spiel.</span>
      </a>
      <a class="card tile" routerLink="/games/list">
        <strong>Laufende Spiele</strong>
        <span class="muted">Offene Partien im Überblick – und dort einer beitreten.</span>
      </a>
      <a class="card tile" routerLink="/games/create">
        <strong>Spiel erstellen</strong>
        <span class="muted">Eine neue Lobby eröffnen und auf einen Gegner warten.</span>
      </a>
      <a class="card tile" routerLink="/games/armies">
        <strong>Armee</strong>
        <span class="muted">Armeen zusammenstellen und ausrüsten.</span>
      </a>
      <a class="card tile" routerLink="/games/how-to">
        <strong>How To</strong>
        <span class="muted">Wie das Spiel funktioniert und wie man es steuert.</span>
      </a>
    </nav>
  `,
})
export class PlayComponent {}
