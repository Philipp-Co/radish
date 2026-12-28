import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from '../../../core/auth.service';

/**
 * Rahmen um den Adminbereich: "Game-Server" (servers/, siehe
 * AdminComponent), "Armee-Katalog" (catalog/, siehe
 * CatalogAdminComponent), "Gelände" (terrain/, siehe
 * TerrainListComponent, TerrainDetailComponent), "Karten" (maps/, siehe
 * MapListComponent und MapEditComponent), "Einheitenbilder" (sprites/, siehe
 * SpriteListComponent und SpriteEditComponent), "Effekte" (effects/, siehe
 * EffectListComponent und EffectEditComponent) und "Chats" (chats/, siehe
 * ChatAdminComponent). Eine Unternavigation statt weiterer Tabs im
 * Hauptmenue -- dort ist neben den Spieler-Tabs kein Platz mehr.
 *
 * Der Armee-Katalog steht nur mit der Rolle "Admin-Armee" da, alles andere nur
 * mit "Radish-Admin" (dieselben Rollen wie die Guards in app.routes.ts).
 */
@Component({
  selector: 'app-admin-shell',
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  template: `
    <nav class="subnav">
      @if (auth.isArmyAdmin()) {
        <a routerLink="catalog" routerLinkActive="active">Armee-Katalog</a>
      }
      @if (auth.isAdmin()) {
        <a routerLink="servers" routerLinkActive="active">Game-Server</a>
        <a routerLink="terrain" routerLinkActive="active">Gelände</a>
        <a routerLink="maps" routerLinkActive="active">Karten</a>
        <a routerLink="sprites" routerLinkActive="active">Einheitenbilder</a>
        <a routerLink="effects" routerLinkActive="active">Effekte</a>
        <a routerLink="chats" routerLinkActive="active">Chats</a>
      }
    </nav>
    <router-outlet />
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }
      /* Bricht auf schmalen Displays um, statt rechts abgeschnitten zu
         werden. */
      .subnav {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem 1rem;
      }
      .subnav a {
        color: var(--text-dim, #8a8a92);
        text-decoration: none;
        font-weight: 600;
        font-size: 0.9rem;
      }
      .subnav a.active {
        color: var(--accent, #5fb9a3);
      }
    `,
  ],
})
export class AdminShellComponent {
  protected readonly auth = inject(AuthService);
}
