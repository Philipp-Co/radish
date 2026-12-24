import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { routes } from '../../../app.routes';
import { ApiService } from '../../../core/api.service';
import { AuthService } from '../../../core/auth.service';

describe('CommunityHomeComponent', () => {
  let harness: RouterTestingHarness;
  let isAuthenticated: boolean;

  async function open(url: string): Promise<HTMLElement> {
    await harness.navigateByUrl(url);
    await harness.fixture.whenStable();
    return harness.fixture.nativeElement;
  }

  const textOfLink = (page: HTMLElement, href: string) =>
    page.querySelector(`main a[href="${href}"]`)!.textContent;
  const backLink = (page: HTMLElement) => page.querySelector<HTMLAnchorElement>('.site-topbar-link')!;

  beforeEach(async () => {
    isAuthenticated = true;
    const auth = {
      isAuthenticated: () => isAuthenticated,
      isPlayer: signal(false),
      isAdmin: signal(false),
      displayName: signal('Anna'),
    };
    const api = { getCurrentGame: () => of({ game: null }), listWantedPosts: () => of([]) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        { provide: AuthService, useValue: auth },
        { provide: ApiService, useValue: api },
      ],
    });
    harness = await RouterTestingHarness.create();
  });

  it('fuehrt vom Hub ueber die Kacheln zu "Radish sucht"', async () => {
    const hub = await open('/games/home');
    expect(textOfLink(hub, '/games/community')).toContain('Community');

    const community = await open('/games/community');
    expect(textOfLink(community, '/games/community/radish-sucht')).toContain('Radish sucht');
    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Community');
  });

  it.each([
    ['/games/community/radish-sucht', '/games/community', 'Community'],
    ['/games/community', '/games/home', 'Zum Hub'],
  ])('fuehrt von %s zurueck zu %s', async (url, href, label) => {
    const back = backLink(await open(url));

    expect(back.getAttribute('href')).toBe(href);
    expect(back.textContent).toContain(label);
  });

  it('verlangt eine Anmeldung', async () => {
    isAuthenticated = false;

    const page = await open('/games/community');

    expect(page.querySelector('app-login')).not.toBeNull();
  });
});
