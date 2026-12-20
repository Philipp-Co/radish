import { Component } from '@angular/core';
import { RouterLink, RouterOutlet } from '@angular/router';

/**
 * @brief Rahmen um die Rechtsseiten Impressum, Datenschutz und Lizenzen (siehe app.routes.ts).
 *
 * Oben die Kopfleiste im Look der uebrigen Seiten (.site-topbar in src/styles.css) mit
 * einem Link zur Startseite "/", darunter die Seite im Rahmen .site-page. Ohne Logout, weil die Seiten auch
 * ohne Anmeldung erreichbar sind; "radish" steht bewusst nicht als h1, die Ueberschrift
 * gehoert der Seite.
 */
@Component({
  selector: 'app-legal-shell',
  imports: [RouterLink, RouterOutlet],
  template: `
    <header class="site-topbar">
      <span class="site-topbar-title">radish</span>
      <a class="site-topbar-link" routerLink="/">← Zur Startseite</a>
    </header>

    <main class="site-page">
      <router-outlet />
    </main>
  `,
})
export class LegalShellComponent {}
