import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { newsPage } from '../testing/news';
import { routes } from './app.routes';
import { ApiService } from './core/api.service';
import { AuthService } from './core/auth.service';

const CATALOG_START = '/games/admin/catalog/unit-types/edit';
const OTHER_ADMIN_PAGES = ['servers', 'chats', 'terrain', 'maps', 'sprites', 'effects'];

describe('Adminbereich in app.routes', () => {
  async function open(url: string, { isAdmin = false, isArmyAdmin = false, loggedIn = true }): Promise<HTMLElement> {
    const api = {
      getCurrentGame: () => of({ game: null }),
      listNews: () => of(newsPage([])),
      listServers: () => of({ servers: [] }),
      listCatalogEntries: () => of([]),
    };
    const auth = {
      isAuthenticated: signal(loggedIn),
      displayName: signal('Anna'),
      isPlayer: signal(false),
      canUseForum: signal(false),
      isAdmin: signal(isAdmin),
      isArmyAdmin: signal(isArmyAdmin),
      canOpenAdmin: signal(isAdmin || isArmyAdmin),
    };
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: auth },
      ],
    });
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl(url);
    return harness.fixture.nativeElement;
  }

  const menu = (el: HTMLElement) => Array.from(el.querySelectorAll('.subnav a')).map((link) => link.textContent);
  const currentUrl = () => TestBed.inject(Router).url;

  it('zeigt "Admin-Armee" nur den Armee-Katalog', async () => {
    const el = await open('/games/admin', { isArmyAdmin: true });

    expect(currentUrl()).toBe(CATALOG_START);
    expect(menu(el)).toEqual(['Armee-Katalog']);
  });

  it('zeigt "Radish-Admin" alles ausser dem Armee-Katalog', async () => {
    const el = await open('/games/admin', { isAdmin: true });

    expect(currentUrl()).toBe('/games/admin/servers');
    expect(menu(el)).toEqual(['Game-Server', 'Gelände', 'Karten', 'Einheitenbilder', 'Effekte', 'Chats']);
  });

  it('schickt "Radish-Admin" vom Armee-Katalog zum Hub', async () => {
    await open('/games/admin/catalog/weapons/edit', { isAdmin: true });
    expect(currentUrl()).toBe('/games/home');
  });

  it.each(OTHER_ADMIN_PAGES)('schickt "Admin-Armee" von admin/%s zum Hub', async (page) => {
    await open(`/games/admin/${page}`, { isArmyAdmin: true });
    expect(currentUrl()).toBe('/games/home');
  });

  it('merkt sich ohne Anmeldung /games/admin als Ziel, nicht den Teil einer Rolle', async () => {
    await open('/games/admin', { loggedIn: false });
    expect(currentUrl()).toBe('/login?redirect=%2Fgames%2Fadmin');
  });
});
