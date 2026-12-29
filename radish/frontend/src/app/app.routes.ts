import { Routes } from '@angular/router';

import {
  adminAreaGuard,
  adminGuard,
  adminStartGuard,
  armyAdminGuard,
  authGuard,
  factionGuard,
  forumGuard,
} from './core/auth.guard';
import { CATALOG_MODELS } from './pages/games/admin/catalog/catalog-config';

export const routes: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login.component').then((m) => m.LoginComponent),
    title: 'radish -- Login',
  },
  {
    // Redirect-Ziel von Keycloak nach dem Login (siehe environment.keycloak.redirectUri
    // und docker/keycloak/realm-radish.json, Client "radish-web").
    path: 'callback',
    loadComponent: () =>
      import('./pages/callback/callback.component').then((m) => m.CallbackComponent),
    title: 'radish -- Anmeldung...',
  },
  {
    // authGuard steht hier an der Elternroute und gilt damit fuer alle
    // Unterseiten (home/play/current/lobby/list/create/join/armies/admin) mit -- siehe
    // GamesShellComponent, das das Menue zwischen ihnen rendert. admin/ hat
    // zusaetzlich noch adminGuard (siehe dort).
    path: 'games',
    loadComponent: () =>
      import('./pages/games/games-shell.component').then((m) => m.GamesShellComponent),
    canActivate: [authGuard],
    children: [
      // Nach dem Login landet man ueber "/games" hier (siehe AuthService.login,
      // LoginComponent) -- der Hub mit Begruessung und Kacheln zu allen Bereichen.
      { path: '', pathMatch: 'full', redirectTo: 'home' },
      {
        path: 'home',
        loadComponent: () =>
          import('./pages/games/home/home.component').then((m) => m.HomeComponent),
        title: 'radish -- Start',
      },
      {
        path: 'play',
        loadComponent: () => import('./pages/games/play/play.component').then((m) => m.PlayComponent),
        title: 'radish -- Spielen',
      },
      {
        path: 'current',
        loadComponent: () =>
          import('./pages/games/current/current-game.component').then(
            (m) => m.CurrentGameComponent,
          ),
        title: 'radish -- Aktuelles Spiel',
      },
      {
        // Wartebereich nach Erstellen/Beitreten, bis die Spielinstanz bereit
        // ist -- danach geht es weiter auf "current" (siehe LobbyComponent).
        path: 'lobby',
        loadComponent: () =>
          import('./pages/games/lobby/lobby.component').then((m) => m.LobbyComponent),
        title: 'radish -- Lobby',
      },
      {
        path: 'list',
        loadComponent: () =>
          import('./pages/games/list/games-list.component').then((m) => m.GamesListComponent),
        title: 'radish -- Laufende Spiele',
      },
      {
        path: 'create',
        loadComponent: () =>
          import('./pages/games/create/game-create.component').then((m) => m.GameCreateComponent),
        title: 'radish -- Spiel erstellen',
      },
      {
        path: 'join',
        loadComponent: () =>
          import('./pages/games/join/game-join.component').then((m) => m.GameJoinComponent),
        title: 'radish -- Spiel beitreten',
      },
      {
        path: 'how-to',
        loadComponent: () =>
          import('./pages/games/how-to/how-to.component').then((m) => m.HowToComponent),
        title: 'radish -- How To',
      },
      {
        path: 'armies',
        loadComponent: () =>
          import('./pages/games/armies/list/army-list.component').then(
            (m) => m.ArmyListComponent,
          ),
        title: 'radish -- Armeen',
      },
      {
        // Vor armies/:id, sonst wuerde "new" als id gelesen.
        path: 'armies/new',
        loadComponent: () =>
          import('./pages/games/armies/edit/army-edit.component').then(
            (m) => m.ArmyEditComponent,
          ),
        title: 'radish -- Neue Armee',
      },
      {
        path: 'armies/:id',
        loadComponent: () =>
          import('./pages/games/armies/edit/army-edit.component').then(
            (m) => m.ArmyEditComponent,
          ),
        title: 'radish -- Armee bearbeiten',
      },
      {
        path: 'community',
        loadComponent: () =>
          import('./pages/games/community/community-home.component').then((m) => m.CommunityHomeComponent),
        title: 'radish -- Community',
      },
      {
        path: 'community/news',
        loadComponent: () => import('./pages/games/community/news/news.component').then((m) => m.NewsComponent),
        title: 'radish -- News',
      },
      {
        path: 'community/radish-sucht',
        loadComponent: () =>
          import('./pages/games/community/wanted/wanted.component').then((m) => m.WantedComponent),
        title: 'radish -- Radish sucht',
      },
      {
        // forumGuard sitzt hier und gilt damit fuer Uebersicht, Regeln, Topics und Threads.
        path: 'community/forum',
        canActivate: [forumGuard],
        children: [
          {
            path: '',
            loadComponent: () =>
              import('./pages/games/community/forum/forum.component').then((m) => m.ForumComponent),
            title: 'radish -- Forum',
          },
          {
            // Vor ":topicId", sonst gaelte "regeln" als Id eines Topics.
            path: 'regeln',
            loadComponent: () =>
              import('./pages/games/community/forum/rules.component').then((m) => m.RulesComponent),
            title: 'radish -- Forum: Regeln',
          },
          {
            path: ':topicId',
            loadComponent: () =>
              import('./pages/games/community/forum/topic.component').then((m) => m.TopicComponent),
            title: 'radish -- Forum: Topic',
          },
          {
            path: ':topicId/:threadId',
            loadComponent: () =>
              import('./pages/games/community/forum/thread.component').then((m) => m.ThreadComponent),
            title: 'radish -- Forum: Thread',
          },
        ],
      },
      {
        // factionGuard sitzt hier und gilt damit fuer die Liste und jede Fraktion.
        path: 'community/fraktionen',
        canActivate: [factionGuard],
        children: [
          {
            path: '',
            loadComponent: () =>
              import('./pages/games/community/fraktionen/faction-list.component').then((m) => m.FactionListComponent),
            title: 'radish -- Fraktionen',
          },
          {
            path: ':name',
            loadComponent: () =>
              import('./pages/games/community/fraktionen/faction.component').then((m) => m.FactionComponent),
            title: 'radish -- Fraktion',
          },
        ],
      },
      {
        // Zusaetzlich zu authGuard an der Elternroute "games" noch adminAreaGuard:
        // nur mit "Radish-Admin" oder "Admin-Armee" erreichbar. Jede der beiden
        // Rollen hat ihren Teil: catalog/ gehoert "Admin-Armee", alles andere
        // steht in einer Gruppe hinter adminGuard ("Radish-Admin"); eine neue
        // Seite kommt in diese Gruppe. Die Kachel im Hub und das Untermenue
        // (AdminShellComponent) richten sich nach denselben Rollen.
        path: 'admin',
        loadComponent: () =>
          import('./pages/games/admin/admin-shell.component').then((m) => m.AdminShellComponent),
        canActivate: [adminAreaGuard],
        children: [
          { path: '', pathMatch: 'full', canActivate: [adminStartGuard], children: [] },
          {
            path: '',
            canActivate: [adminGuard],
            children: [
              {
                path: 'servers',
                loadComponent: () =>
                  import('./pages/games/admin/admin.component').then((m) => m.AdminComponent),
                title: 'radish -- Admin: Game-Server',
              },
              {
                path: 'chats',
                loadComponent: () =>
                  import('./pages/games/admin/chats/chat-admin.component').then((m) => m.ChatAdminComponent),
                title: 'radish -- Admin: Chats',
              },
              {
                // Gelaende: die Tabelle aller Tile-Typen mit Suche und je Typ eine
                // Seite fuer Werte und Aussehen.
                path: 'terrain',
                children: [
                  {
                    path: '',
                    loadComponent: () =>
                      import('./pages/games/admin/terrain/terrain-list.component').then(
                        (m) => m.TerrainListComponent,
                      ),
                    title: 'radish -- Admin: Gelände',
                  },
                  {
                    path: ':code',
                    loadComponent: () =>
                      import('./pages/games/admin/terrain/terrain-detail.component').then(
                        (m) => m.TerrainDetailComponent,
                      ),
                    title: 'radish -- Admin: Geländetyp',
                  },
                ],
              },
              {
                // Karten: die Liste der Namen, der Editor fuer eine neue und je
                // Karte derselbe Editor unter edit/<name>. "edit/" davor, weil der
                // Name frei ist -- eine Karte namens "new" saehe sonst aus wie die
                // Route fuer eine neue.
                path: 'maps',
                children: [
                  {
                    path: '',
                    loadComponent: () =>
                      import('./pages/games/admin/maps/map-list.component').then((m) => m.MapListComponent),
                    title: 'radish -- Admin: Karten',
                  },
                  {
                    path: 'new',
                    loadComponent: () =>
                      import('./pages/games/admin/maps/map-edit.component').then((m) => m.MapEditComponent),
                    title: 'radish -- Admin: Neue Karte',
                  },
                  {
                    path: 'edit/:name',
                    loadComponent: () =>
                      import('./pages/games/admin/maps/map-edit.component').then((m) => m.MapEditComponent),
                    title: 'radish -- Admin: Karte',
                  },
                ],
              },
              {
                // Hochgeladene Einheitenbilder: die Liste samt "neues Bild" und je
                // Bild eine Seite fuer Werte, PNGs und Atlanten.
                path: 'sprites',
                children: [
                  {
                    path: '',
                    loadComponent: () =>
                      import('./pages/games/admin/sprites/sprite-list.component').then(
                        (m) => m.SpriteListComponent,
                      ),
                    title: 'radish -- Admin: Einheitenbilder',
                  },
                  {
                    path: ':id',
                    loadComponent: () =>
                      import('./pages/games/admin/sprites/sprite-edit.component').then(
                        (m) => m.SpriteEditComponent,
                      ),
                    title: 'radish -- Admin: Einheitenbild',
                  },
                ],
              },
              {
                // Effekte wie Explosionen: die Liste samt "neuer Effekt" und je
                // Effekt eine Seite fuer Werte, PNGs und Atlanten.
                path: 'effects',
                children: [
                  {
                    path: '',
                    loadComponent: () =>
                      import('./pages/games/admin/effects/effect-list.component').then(
                        (m) => m.EffectListComponent,
                      ),
                    title: 'radish -- Admin: Effekte',
                  },
                  {
                    path: ':id',
                    loadComponent: () =>
                      import('./pages/games/admin/effects/effect-edit.component').then(
                        (m) => m.EffectEditComponent,
                      ),
                    title: 'radish -- Admin: Effekt',
                  },
                ],
              },
            ],
          },
          {
            // Je Katalog-Modell (siehe catalog-config.ts) eine Seite zum
            // Anlegen und eine zum Aendern; welches Modell, steht in den
            // Routendaten (von der komponentenlosen Elternroute geerbt).
            path: 'catalog',
            canActivate: [armyAdminGuard],
            loadComponent: () =>
              import('./pages/games/admin/catalog/catalog-shell.component').then(
                (m) => m.CatalogShellComponent,
              ),
            children: [
              { path: '', pathMatch: 'full', redirectTo: 'unit-types' },
              ...CATALOG_MODELS.map((model) => ({
                path: model.resource,
                data: { resource: model.resource },
                children: [
                  { path: '', pathMatch: 'full' as const, redirectTo: 'edit' },
                  {
                    path: 'new',
                    loadComponent: () =>
                      import('./pages/games/admin/catalog/catalog-create.component').then(
                        (m) => m.CatalogCreateComponent,
                      ),
                    title: `radish -- Katalog: ${model.singular} anlegen`,
                  },
                  {
                    path: 'edit',
                    loadComponent: () =>
                      import('./pages/games/admin/catalog/catalog-edit.component').then(
                        (m) => m.CatalogEditComponent,
                      ),
                    title: `radish -- Katalog: ${model.title} ändern`,
                  },
                ],
              })),
            ],
          },
        ],
      },
    ],
  },
  {
    path: 'game/:name',
    loadComponent: () => import('./pages/game/game.component').then((m) => m.GameComponent),
    canActivate: [authGuard],
    title: 'radish -- Spiel',
  },
  {
    // Muss vor den Rechtsseiten stehen: deren leere Elternroute naehme sonst auch "/"
    // und zeigte die Kopfleiste mit leerem Inhalt (legal-shell.component.spec.ts).
    path: '',
    pathMatch: 'full',
    loadComponent: () => import('./pages/landing/landing.component').then((m) => m.LandingComponent),
    title: 'radish',
  },
  {
    // Rechtsseiten mit eigener Kopfleiste (LegalShellComponent), ohne Guard. Erst nach
    // der Landing (siehe dort); unbekannte Pfade fallen hier durch und gehen an "**".
    path: '',
    loadComponent: () => import('./pages/legal/legal-shell.component').then((m) => m.LegalShellComponent),
    children: [
      {
        path: 'impressum',
        loadComponent: () => import('./pages/impressum/impressum.component').then((m) => m.ImpressumComponent),
        title: 'radish -- Impressum',
      },
      {
        path: 'datenschutz',
        loadComponent: () => import('./pages/datenschutz/datenschutz.component').then((m) => m.DatenschutzComponent),
        title: 'radish -- Datenschutz',
      },
      {
        path: 'lizenzen',
        loadComponent: () => import('./pages/lizenzen/lizenzen.component').then((m) => m.LizenzenComponent),
        title: 'radish -- Lizenzen',
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
