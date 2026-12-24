import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { chat, friendLists, memoryStorage, player } from '../../testing/social';
import { ApiService } from './api.service';
import { SocialService } from './social.service';

describe('SocialService', () => {
  let api: Record<'getFriends' | 'getInvitations' | 'getChats', ReturnType<typeof vi.fn>>;
  let social: SocialService;

  function create(): SocialService {
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({ providers: [{ provide: ApiService, useValue: api }] });
    social = TestBed.inject(SocialService);
    social.start();
    return social;
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    vi.stubGlobal('localStorage', memoryStorage());
    api = {
      getFriends: vi.fn(() => of(friendLists({ incoming: [player('dora')], ignored: [player('emil')] }))),
      getInvitations: vi.fn(() => of([player('carl')])),
      getChats: vi.fn(() => of([chat('bert', 7), chat('fritz', 6, 'ich'), chat('emil', 5)])),
    };
  });

  afterEach(() => {
    social.stop();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it('zaehlt Einladungen, Anfragen und neue Nachrichten, aber keine eigenen oder ignorierten', () => {
    create();
    expect(Array.from(social.newsFrom())).toEqual(['id-bert']);
    expect(social.attentionCount()).toBe(3);
  });

  it('merkt sich Gesehenes auch nach dem Neuladen, bis etwas Neues kommt', () => {
    create().markSeen('id-bert', 7);
    expect(social.newsFrom().size).toBe(0);
    social.stop();

    create();
    expect(social.newsFrom().size).toBe(0);

    api.getChats.mockReturnValue(of([chat('bert', 8)]));
    vi.advanceTimersByTime(10_000);
    expect(social.newsFrom().has('id-bert')).toBe(true);
  });

  it('behaelt den letzten Stand, wenn eine Abfrage scheitert', () => {
    create();
    api.getInvitations.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 502 })));
    vi.advanceTimersByTime(10_000);
    expect(social.invitations()).toEqual([player('carl')]);
  });

  it('fragt nach einer Aktion sofort neu ab, auch wenn sie scheitert', () => {
    create();
    const done = vi.fn();

    social.perform(of('ok'), 'Ging nicht.', done);
    expect(done).toHaveBeenCalledWith('ok');
    expect(api.getFriends).toHaveBeenCalledTimes(2);

    social.perform(throwError(() => new HttpErrorResponse({ status: 500 })), 'Ging nicht.', done);
    expect(social.errorMessage()).toBe('Ging nicht.');
    expect(social.busy()).toBe(false);
    expect(done).toHaveBeenCalledTimes(1);
    expect(api.getFriends).toHaveBeenCalledTimes(3);
  });
});
