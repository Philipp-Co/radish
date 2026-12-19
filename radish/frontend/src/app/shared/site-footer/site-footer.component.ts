import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

/**
 * @brief Fusszeile jeder Seite mit den Links zu Impressum, Datenschutz und Lizenzen.
 *
 * Optik wie der fruehere Footer der Landing-Seite: Linie oben, kleine, gedaempfte Schrift.
 */
@Component({
  selector: 'app-site-footer',
  imports: [RouterLink],
  template: `
    <footer class="site-footer muted">
      <nav aria-label="Rechtliches">
        <a routerLink="/impressum">Impressum</a>
        <a routerLink="/datenschutz">Datenschutz</a>
        <a routerLink="/lizenzen">Lizenzen</a>
      </nav>
    </footer>
  `,
  styles: [
    `
      .site-footer {
        max-width: 1040px;
        margin: 0 auto;
        padding: 1.25rem 1rem;
        border-top: 1px solid var(--border);
        font-size: 0.875rem;
      }
      nav {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem 1.5rem;
      }
      a {
        color: inherit;
      }
    `,
  ],
})
export class SiteFooterComponent {}
