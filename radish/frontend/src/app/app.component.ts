import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { SiteFooterComponent } from './shared/site-footer/site-footer.component';

/**
 * @brief Rahmen der App: die Seite der aktuellen Route und darunter die Fusszeile.
 *
 * Mindestens so hoch wie das Fenster; die Fusszeile steht am unteren Rand, auch wenn
 * die Seite wenig Inhalt hat.
 */
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, SiteFooterComponent],
  template: `
    <router-outlet />
    <app-site-footer />
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        min-height: 100vh;
      }
      app-site-footer {
        margin-top: auto;
      }
    `,
  ],
})
export class AppComponent {}
