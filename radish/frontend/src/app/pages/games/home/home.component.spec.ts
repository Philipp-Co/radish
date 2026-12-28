import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { forumThread } from '../../../../testing/forum';
import { newsEntry, newsPage } from '../../../../testing/news';
import { ApiService } from '../../../core/api.service';
import { AuthService } from '../../../core/auth.service';
import { HomeComponent } from './home.component';

describe('HomeComponent', () => {
  const api = {
    getCurrentGame: () => of({ game: null }),
    listNews: () => of(newsPage([newsEntry(1)])),
    listNewestForumThreads: vi.fn(() => of([forumThread(5)])),
  };

  async function render({ isAdmin = false, isArmyAdmin = false, canUseForum = true } = {}): Promise<HTMLElement> {
    api.listNewestForumThreads.mockClear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        {
          provide: AuthService,
          useValue: {
            displayName: signal('Anna'),
            isAdmin: signal(isAdmin),
            isArmyAdmin: signal(isArmyAdmin),
            canOpenAdmin: signal(isAdmin || isArmyAdmin),
            canUseForum: signal(canUseForum),
          },
        },
      ],
    });
    const fixture = TestBed.createComponent(HomeComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  const areas = (hub: HTMLElement) =>
    Array.from(hub.querySelectorAll('nav[aria-label="Persönlicher Bereich"] a')).map((tile) => tile.getAttribute('href'));

  it('zeigt Spiel, News, Bereiche und neueste Threads in dieser Reihenfolge', async () => {
    const hub = await render();

    const sections = Array.from(hub.querySelectorAll('.current, nav'));
    expect(sections.map((section) => section.getAttribute('aria-label') ?? section.tagName)).toEqual([
      'SECTION',
      'News',
      'Persönlicher Bereich',
      'Neueste Threads',
    ]);
    expect(areas(hub)).toEqual(['/games/play', '/games/community']);
  });

  it('zeigt die Kachel "Admin" nur Admins', async () => {
    expect(areas(await render({ isAdmin: true }))).toEqual(['/games/play', '/games/community', '/games/admin']);
  });

  it.each([
    [{ isAdmin: true }, 'Game-Server, Karten und Gelände pflegen.'],
    [{ isArmyAdmin: true }, 'Den Armeekatalog pflegen.'],
    [{ isAdmin: true, isArmyAdmin: true }, 'Game-Server, Karten und Gelände pflegen. Den Armeekatalog pflegen.'],
  ])('beschreibt mit %o auf der Kachel "Admin", was es dort zu tun gibt', async (roles, tasks) => {
    const hub = await render(roles);

    expect(hub.querySelector('a[href="/games/admin"] .muted')?.textContent).toBe(tasks);
  });

  it('fragt ohne Zugang zum Forum nicht nach Threads', async () => {
    const hub = await render({ canUseForum: false });

    expect(hub.querySelector('app-newest-threads')).toBeNull();
    expect(api.listNewestForumThreads).not.toHaveBeenCalled();
  });
});
