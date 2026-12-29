import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';

import { AuthService } from '../../core/auth.service';
import { NotificationListComponent } from './notifications/notification-list.component';
import { SocialPanelComponent } from './social/social-panel.component';

interface BackLink {
  link: string;
  label: string;
}

const HUB: BackLink = { link: 'home', label: 'Zum Hub' };

const PARENT_PAGES: (BackLink & { page: RegExp })[] = [
  { page: /^games\/(current|lobby|list|create|armies|how-to)$/, link: 'play', label: 'Spielen' },
  { page: /^games\/join$/, link: 'list', label: 'Laufende Spiele' },
  { page: /^games\/armies\//, link: 'armies', label: 'Armeen' },
  { page: /^games\/community\/forum\/(\d+)\/\d+$/, link: 'community/forum/:id', label: 'Topic' },
  { page: /^games\/community\/forum\/(?:\d+|regeln)$/, link: 'community/forum', label: 'Forum' },
  { page: /^games\/community\/fraktionen\//, link: 'community/fraktionen', label: 'Fraktionen' },
  { page: /^games\/community\//, link: 'community', label: 'Community' },
];

/**
 * Rahmen um die Unterseiten "Start" (home/, der Hub nach dem Login),
 * "Spielen" (play/, die Kacheln zu allem rund ums Spielen),
 * "Aktuelles Spiel" (current/), "Laufende Spiele"
 * (list/), "Spiel erstellen" (create/), "Spiel beitreten" (join/), "Armee"
 * (armies/, samt armies/new und armies/:id), "Community" (community/, samt
 * community/news und community/radish-sucht) und,
 * nur fuer Nutzer mit der Keycloak-Realm-Rolle "Radish-Admin" oder "Admin-Armee", "Admin"
 * (admin/) -- siehe app.routes.ts, dort als Kind-Routen von "games"
 * eingehaengt. Der authGuard sitzt an dieser Elternroute und gilt damit
 * fuer alle Unterseiten mit; admin/ hat zusaetzlich eigene Guards je Rolle.
 *
 * Ein eigenes Menue gibt es nicht: navigiert wird ueber die Kacheln im Hub
 * (siehe HomeComponent). In der Kopfleiste steht links der Logout, rechts
 * auf allen Unterseiten ausser dem Hub selbst ein Zurueck-Button: meist
 * "Zum Hub" (home/), auf Unterseiten zweiter Ebene dagegen zu ihrer Liste:
 * die Seiten rund ums Spielen (current/, lobby/, list/, create/, armies/, how-to/) zu "Spielen" (play/),
 * "Spiel beitreten" (join/) zu "Laufende Spiele" (list/), eine einzelne
 * Armee (armies/:id, armies/new) zu "Armeen" (armies/), "News" und
 * "Radish sucht" (community/...) zu "Community" (community/), ein Thread des Forums zu seinem
 * Topic, das und die Regeln (community/forum/regeln) zu "Forum" (community/forum), eine Fraktion
 * (community/fraktionen/<name>) zu "Fraktionen" (community/fraktionen) -- siehe backLink.
 *
 * Unten rechts steht fuer Nutzer mit der Rolle "Player" das Freunde-Panel
 * (SocialPanelComponent); ohne die Rolle antwortete das Backend mit 403. Ebenso die
 * Hinweise (NotificationListComponent): unten links, auf dem Handy unter der Kopfleiste.
 *
 * Das Aussehen der Kopfleiste steht global in src/styles.css (.site-topbar),
 * damit die Rechtsseiten (LegalShellComponent) dieselbe Leiste zeigen. Die
 * Login-Seiten von Keycloak bauen sie nach (ohne Buttons), in
 * docker/keycloak/themes/radish/login/resources/css/radish.css (#kc-header)
 * -- Aenderungen an .site-topbar dort nachziehen.
 */
@Component({
  selector: 'app-games-shell',
  imports: [NotificationListComponent, RouterLink, RouterOutlet, SocialPanelComponent],
  template: `
    <header class="site-topbar">
      <button class="secondary logout" type="button" (click)="logout()">Logout</button>
      <h1 class="site-topbar-title">radish</h1>
      @if (backLink(); as back) {
        <a class="site-topbar-link" [routerLink]="back.link">← {{ back.label }}</a>
      }
    </header>

    <main class="site-page">
      <router-outlet />
    </main>

    @if (auth.isPlayer()) {
      <app-social-panel />
      <app-notification-list />
    }
  `,
  styles: [
    `
      /* Kompakter als die globalen Buttons, gleich gross wie .site-topbar-link. */
      .logout {
        flex-shrink: 0;
        padding: 0.45rem 0.9rem;
      }
    `,
  ],
})
export class GamesShellComponent {
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  /**
   * Ziel des Zurueck-Buttons oben rechts: auf dem Hub (home/) keiner,
   * auf den Seiten rund ums Spielen zurueck zu "Spielen" (play/),
   * auf "Spiel beitreten" (join/) zurueck zur Spieleliste, in einer
   * einzelnen Armee (armies/...) zurueck zur Armeeliste und auf einer Seite
   * der Community (community/...) zurueck zu deren Kacheln -- jeweils dorthin,
   * von wo man die Seite geoeffnet hat --, sonst zum Hub.
   */
  protected readonly backLink = toSignal(
    this.router.events.pipe(
      filter((event): event is NavigationEnd => event instanceof NavigationEnd),
      map((event) => this.backLinkFor(event.urlAfterRedirects)),
    ),
    { initialValue: this.backLinkFor(this.router.url) },
  );

  private backLinkFor(url: string): BackLink | null {
    const path = this.router.parseUrl(url).root.children['primary']?.toString() ?? '';
    if (path === 'games/home') {
      return null;
    }
    const parent = PARENT_PAGES.find(({ page }) => page.test(path));
    if (!parent) {
      return HUB;
    }
    const [, id] = parent.page.exec(path) ?? [];
    return { label: parent.label, link: parent.link.replace(':id', id) };
  }

  logout(): void {
    this.auth.logout();
  }
}
