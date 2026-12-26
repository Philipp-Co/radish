import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { AuthService } from '../../../core/auth.service';

/** @brief Seite "Community" unter /games/community: die Kacheln zu ihren Seiten, das Forum nur mit Zugang. */
@Component({
  selector: 'app-community-home',
  imports: [RouterLink],
  template: `
    <h2>Community</h2>
    <nav class="tiles" aria-label="Community">
      <a class="card tile" routerLink="/games/community/news">
        <strong>News</strong>
        <span class="muted">Ankündigungen und Patchnotes.</span>
      </a>
      <a class="card tile" routerLink="/games/community/radish-sucht">
        <strong>Radish sucht</strong>
        <span class="muted">Wofür wir gerade Leute suchen.</span>
      </a>
      @if (auth.canUseForum()) {
        <a class="card tile" routerLink="/games/community/forum">
          <strong>Forum</strong>
          <span class="muted">Fragen, Ideen und Gespräche rund um radish.</span>
        </a>
      }
    </nav>
  `,
  styles: [
    `
      h2 {
        margin: 0 0 0.75rem;
        font-size: 1.5rem;
      }
    `,
  ],
})
export class CommunityHomeComponent {
  protected readonly auth = inject(AuthService);
}
