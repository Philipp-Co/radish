import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';

/** @brief Seite "Community" unter /games/community: die Kacheln zu ihren Seiten, Fraktionen und Forum nur mit Zugang. */
@Component({
  selector: 'app-community-home',
  imports: [RouterLink],
  template: `
    <h2 class="tiles-heading">Community</h2>
    <nav class="tiles" aria-label="Community">
      <a class="card tile" routerLink="/games/community/news">
        <strong>News</strong>
        <span class="muted">Ankündigungen und Patchnotes.</span>
      </a>
      <a class="card tile" routerLink="/games/community/radish-sucht">
        <strong>Radish sucht</strong>
        <span class="muted">Wofür wir gerade Leute suchen.</span>
      </a>
      @if (auth.canReadFactions()) {
        <a class="card tile" routerLink="/games/community/fraktionen">
          <strong>Fraktionen</strong>
          <span class="muted">Hintergrund und Arsenal aller Fraktionen.</span>
        </a>
      }
      @if (auth.canUseForum()) {
        <a class="card tile" routerLink="/games/community/forum">
          <strong>Forum</strong>
          <span class="muted">Fragen, Ideen und Gespräche rund um radish.</span>
        </a>
      }
    </nav>
  `,
})
export class CommunityHomeComponent {
  protected readonly auth = inject(AuthService);
}
