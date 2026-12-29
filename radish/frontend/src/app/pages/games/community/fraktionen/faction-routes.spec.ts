import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { factionPage } from '../../../../../testing/fraktionen';
import { routes } from '../../../../app.routes';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';

describe('Routen der Fraktionen', () => {
  let harness: RouterTestingHarness;

  async function open(url: string, canReadFactions = true): Promise<HTMLElement> {
    const no = signal(false);
    const roles = { isPlayer: no, isAdmin: no, canOpenAdmin: no, canUseForum: no, isFluffAdmin: no };
    const api = { listFactions: () => of([]), getFaction: (name: string) => of(factionPage({ name })) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        {
          provide: AuthService,
          useValue: { ...roles, isAuthenticated: () => true, canReadFactions: signal(canReadFactions) },
        },
        { provide: ApiService, useValue: api },
      ],
    });
    harness = await RouterTestingHarness.create(url);
    await harness.fixture.whenStable();
    return harness.fixture.nativeElement;
  }

  const tile = (page: HTMLElement) => page.querySelector('a.tile[href="/games/community/fraktionen"]');

  it.each([
    ['/games/community/fraktionen', '/games/community', 'Community', 'Fraktionen'],
    ['/games/community/fraktionen/Sp%C3%A4her%2FS%C3%BCd', '/games/community/fraktionen', 'Fraktionen', 'Späher/Süd'],
  ])('zeigt %s und fuehrt zurueck zu %s', async (url, href, label, heading) => {
    const page = await open(url);

    const back = page.querySelector('.site-topbar-link')!;
    expect(back.getAttribute('href')).toBe(href);
    expect(back.textContent).toContain(label);
    expect(page.querySelector('main h2')!.textContent).toBe(heading);
  });

  it('zeigt die Kachel unter "Community" nur mit Zugang und fuehrt sonst dorthin zurueck', async () => {
    expect(tile(await open('/games/community'))!.textContent).toContain('Fraktionen');

    TestBed.resetTestingModule();
    const page = await open('/games/community/fraktionen/Menschen', false);

    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Community');
    expect(tile(page)).toBeNull();
  });
});
