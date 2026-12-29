import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { forumRule, forumThread, forumTopic, postPage, threadPage } from '../../../../testing/forum';
import { newsPage } from '../../../../testing/news';
import { routes } from '../../../app.routes';
import { ApiService } from '../../../core/api.service';
import { AuthService } from '../../../core/auth.service';

describe('CommunityHomeComponent', () => {
  let harness: RouterTestingHarness;
  let isAuthenticated: boolean;
  const canUseForum = signal(true);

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
    canUseForum.set(true);
    const auth = {
      isAuthenticated: () => isAuthenticated,
      isPlayer: signal(false),
      isAdmin: signal(false),
      canOpenAdmin: signal(false),
      isForumAdmin: signal(false),
      canUseForum,
      canReadFactions: signal(true),
      displayName: signal('Anna'),
    };
    const api = {
      getCurrentGame: () => of({ game: null }),
      listNews: () => of(newsPage([])),
      listNewestForumThreads: () => of([]),
      listWantedPosts: () => of([]),
      listForumTopics: () => of([forumTopic(1)]),
      getForumTopic: () => of(forumTopic(1)),
      listForumRules: () => of([forumRule(1)]),
      listForumConsequences: () => of([]),
      getForumRulesIntro: () => of({ content: '' }),
      listForumThreads: () => of(threadPage([])),
      getForumThread: () => of(forumThread(5)),
      listForumPosts: () => of(postPage([])),
    };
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
    ['/games/community/forum', '/games/community', 'Community'],
    ['/games/community/forum/1', '/games/community/forum', 'Forum'],
    ['/games/community/forum/regeln', '/games/community/forum', 'Forum'],
    ['/games/community/forum/1/5', '/games/community/forum/1', 'Topic'],
    ['/games/community', '/games/home', 'Zum Hub'],
  ])('fuehrt von %s zurueck zu %s', async (url, href, label) => {
    const back = backLink(await open(url));

    expect(back.getAttribute('href')).toBe(href);
    expect(back.textContent).toContain(label);
  });

  it('zeigt die Kachel zum Forum nur mit Zugang und fuehrt sonst zurueck', async () => {
    expect(textOfLink(await open('/games/community'), '/games/community/forum')).toContain('Forum');

    canUseForum.set(false);
    const page = await open('/games/community/forum/1');

    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Community');
    expect(page.querySelector('a[href="/games/community/forum"]')).toBeNull();
  });

  it('verlangt eine Anmeldung', async () => {
    isAuthenticated = false;

    const page = await open('/games/community');

    expect(page.querySelector('app-login')).not.toBeNull();
  });
});
