import { Component, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { EMPTY, Subject, Subscription, catchError, interval, merge, startWith, switchMap } from 'rxjs';

import { ApiService, GameServerEntry } from '../../../core/api.service';

/**
 * Adminseite: listet alle aktuell angemeldeten Game-Server auf (siehe
 * radish/backend/api/interfaces/admin/views/admin_views.py, AdminServerListView). Nur erreichbar
 * mit der Keycloak-Realm-Rolle "Radish-Admin" -- der Tab dorthin ist in
 * games-shell.component.ts an AuthService.isAdmin() geknuepft, die Route
 * selbst zusaetzlich an adminGuard (siehe app.routes.ts, core/auth.guard.ts),
 * und serverseitig durchgesetzt ueber has_admin_role.HasAdminRole. Ohne
 * Server-Push (siehe Docstring von GamesListComponent) deshalb, wie dort,
 * einfaches Polling alle 5s statt eines Live-Updates.
 */
@Component({
  selector: 'app-admin',
  template: `
    <section class="card">
      <div class="list-header">
        <h2>Angemeldete Game-Server</h2>
        <button class="secondary" (click)="refresh()">Aktualisieren</button>
      </div>

      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }

      @if (loading()) {
        <p class="muted">Lade...</p>
      } @else if (servers().length === 0) {
        <p class="muted">Aktuell kein angemeldeter Game-Server.</p>
      } @else {
        <ul class="entry-list">
          @for (server of servers(); track server.id) {
            <li class="entry">
              <div class="entry-info">
                <span class="entry-title" [title]="server.name">{{ server.name }}</span>
                <span class="entry-meta">{{ server.address }}:{{ server.port }}</span>
              </div>
              <div class="entry-actions">
                <span class="status" [class.occupied]="server.is_occupied">
                  {{ server.is_occupied ? 'belegt' : 'frei' }}
                </span>
              </div>
            </li>
          }
        </ul>
      }
    </section>
  `,
  styles: [
    `
      /* Aufbau der Kopfzeile global in styles.css. */
      .list-header {
        margin-bottom: 0.75rem;
      }
      /* Server als Eintraege (.entry-* in styles.css), rechts der Status. */
      .status {
        font-size: 0.875rem;
        color: var(--accent, #5fb9a3);
      }
      .status.occupied {
        color: var(--text-dim, #8a8a92);
      }
    `,
  ],
})
export class AdminComponent implements OnInit, OnDestroy {
  private readonly api = inject(ApiService);

  readonly servers = signal<GameServerEntry[]>([]);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  /** "Aktualisieren" -- laedt sofort statt erst beim naechsten Poll. */
  private readonly refreshes = new Subject<void>();
  private pollSubscription: Subscription | null = null;

  ngOnInit(): void {
    // Wie in GamesListComponent: Fehler je Abfrage abfangen -- im aeusseren
    // Stream wuerde einer das Polling fuer den Rest der Seite beenden.
    // switchMap verwirft dabei eine noch laufende, aeltere Abfrage.
    this.pollSubscription = merge(interval(5000).pipe(startWith(0)), this.refreshes)
      .pipe(
        switchMap(() =>
          this.api.listServers().pipe(
            catchError(() => {
              this.errorMessage.set('Serverliste konnte nicht geladen werden.');
              this.loading.set(false);
              return EMPTY;
            }),
          ),
        ),
      )
      .subscribe((response) => {
        this.servers.set(response.servers);
        this.errorMessage.set(null);
        this.loading.set(false);
      });
  }

  ngOnDestroy(): void {
    this.pollSubscription?.unsubscribe();
  }

  refresh(): void {
    this.loading.set(true);
    this.refreshes.next();
  }
}
