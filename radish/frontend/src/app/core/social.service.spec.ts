import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { chat, friendLists, memoryStorage, player } from '../../testing/social';
import { ApiService } from './api.service';
import { NotificationMessage, NotificationService } from './notification.service';
import { SocialService } from './social.service';

describe('SocialService', () => {
  let api: Record<'getFriends' | 'getInvitations' | 'getChats', ReturnType<typeof vi.fn>>;
  let social: SocialService;
  let notifications: { connected: Subject<void>; arrived: Subject<NotificationMessage> };

  function create(): SocialService {
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: NotificationService, useValue: notifications },
      ],
    });
    social = TestBed.inject(SocialService);
    social.start();
    return social;
  }

  const arriveFrom = (sender: string) =>
    notifications.arrived.next({ sender, created_at: '2026-12-26T10:15:00+00:00', payload: 'Text' });

  beforeEach(() => {
    notifications = { connected: new Subject(), arrived: new Subject() };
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
    vi.advanceTimersByTime(60_000);
    expect(social.newsFrom().has('id-bert')).toBe(true);
  });

  it('behaelt den letzten Stand, wenn eine Abfrage scheitert', () => {
    create();
    api.getInvitations.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 502 })));
    vi.advanceTimersByTime(60_000);
    expect(social.invitations()).toEqual([player('carl')]);
  });

  it('laedt bei Hinweisen von social gebuendelt nach, bei anderen nicht', () => {
    create();
    arriveFrom('community.news');
    vi.advanceTimersByTime(1000);
    expect(api.getFriends).toHaveBeenCalledTimes(1);

    arriveFrom('social.chat');
    arriveFrom('social.friends');
    vi.advanceTimersByTime(1000);
    expect(api.getFriends).toHaveBeenCalledTimes(2);

    social.stop();
    arriveFrom('social.chat');
    vi.advanceTimersByTime(60_000);
    expect(api.getFriends).toHaveBeenCalledTimes(2);
  });

  it('laedt nach jedem Verbinden nach, sonst nur einmal je Minute', () => {
    create();
    notifications.connected.next();
    vi.advanceTimersByTime(500);
    expect(api.getChats).toHaveBeenCalledTimes(2);

    vi.advanceTimersByTime(59_999);
    expect(api.getChats).toHaveBeenCalledTimes(2);
    vi.advanceTimersByTime(1);
    expect(api.getChats).toHaveBeenCalledTimes(3);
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
