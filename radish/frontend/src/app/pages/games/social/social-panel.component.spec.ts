import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { NEVER, Subject, of, throwError } from 'rxjs';
import type { MockInstance } from 'vitest';

import { gameDetail } from '../../../../testing/games';
import { chat, chatMessage, friendLists, player } from '../../../../testing/social';
import { ApiService } from '../../../core/api.service';
import { CHAT_HISTORY_KEY } from '../../../core/chat-history';
import { NotificationMessage, NotificationService } from '../../../core/notification.service';
import { SocialPanelComponent } from './social-panel.component';

type ApiMethod =
  | 'getFriends' | 'getInvitations' | 'getChats' | 'findPlayer' | 'befriend' | 'endFriendship' | 'stopIgnoring'
  | 'ignorePlayer' | 'invite' | 'acceptInvitation' | 'declineInvitation' | 'getMessages'
  | 'confirmMessages' | 'sendMessage';

describe('SocialPanelComponent', () => {
  let api: Record<ApiMethod, ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<SocialPanelComponent>;
  let arrived: Subject<NotificationMessage>;
  let navigate: MockInstance<Router['navigate']>;
  let el: HTMLElement;

  async function open(): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: NotificationService, useValue: { connected: NEVER, arrived } },
      ],
    });
    navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    fixture = TestBed.createComponent(SocialPanelComponent);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
    await click('Freunde');
  }

  const text = (root: Element = el) => root.textContent?.replace(/\s+/g, ' ').trim() ?? '';
  const button = (label: string, root: Element = el) =>
    Array.from(root.querySelectorAll('button')).find((b) => (b.ariaLabel ?? text(b)).startsWith(label));
  const texts = () => Array.from(el.querySelectorAll('.message .text')).map((span) => span.textContent);

  async function click(label: string, section?: string): Promise<void> {
    button(label, section ? el.querySelector(section)! : el)!.click();
    await fixture.whenStable();
  }

  async function type(name: string, value: string): Promise<void> {
    const input = el.querySelector<HTMLInputElement>(`input[name=${name}]`)!;
    input.value = value;
    input.dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  async function tick(ms: number): Promise<void> {
    vi.advanceTimersByTime(ms);
    await fixture.whenStable();
  }

  beforeEach(() => {
    arrived = new Subject();
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    const done = () => vi.fn(() => of(undefined));
    api = {
      getFriends: vi.fn(() => of(friendLists({ friends: [player('bert')], incoming: [player('dora')] }))),
      getInvitations: vi.fn(() => of([player('carl')])),
      getChats: vi.fn(() => of([chat('bert', 1), chat('fritz', 2)])),
      findPlayer: vi.fn(() => of(player('gina'))),
      befriend: vi.fn(() => of({ status: 'requested' })),
      endFriendship: done(),
      stopIgnoring: done(),
      ignorePlayer: done(),
      invite: vi.fn(() => of(gameDetail())),
      acceptInvitation: vi.fn(() => of(gameDetail())),
      declineInvitation: done(),
      getMessages: vi.fn(() => of([chatMessage(1, 'bert'), chatMessage(2, 'bert')])),
      confirmMessages: vi.fn(() => of(null)),
      sendMessage: vi.fn(() => of(chatMessage(3, 'ich'))),
    };
  });

  afterEach(() => {
    fixture.destroy();
    sessionStorage.clear();
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it('zeigt eingeklappt, wie vieles wartet, und fragt nach dem Verschwinden nicht weiter', async () => {
    await open();
    await click('Einklappen');
    expect(text()).toBe('Freunde (4)');

    fixture.destroy();
    vi.advanceTimersByTime(60_000);
    expect(api.getFriends).toHaveBeenCalledTimes(1);
  });

  describe('Liste', () => {
    it('zeigt nur Abschnitte mit Inhalt und markiert neue Nachrichten', async () => {
      await open();
      expect(Array.from(el.querySelectorAll('h3')).map((h) => h.textContent)).toEqual([
        'Einladungen', 'Anfragen', 'Freunde', 'Andere Gespräche',
      ]);
      expect(el.querySelector('.friends .news')).not.toBeNull();
      expect(el.querySelector('.others .news')).not.toBeNull();
      expect(el.querySelector('details')).toBeNull();
    });

    it('sucht einen Spieler und schickt ihm eine Anfrage', async () => {
      await open();
      await type('playerName', ' gina ');
      await click('Suchen');
      expect(api.findPlayer).toHaveBeenCalledWith('gina');

      await click('Anfrage senden');
      expect(api.befriend).toHaveBeenCalledWith('id-gina');
    });

    it('bietet einem Freund keine Anfrage an', async () => {
      api.findPlayer.mockReturnValue(of(player('bert')));
      await open();
      await type('playerName', 'bert');
      await click('Suchen');
      expect(text(el.querySelector('.found')!)).toBe('bert');
    });

    it('zeigt die Fehlermeldung des Backends', async () => {
      api.findPlayer.mockReturnValue(
        throwError(
          () => new HttpErrorResponse({ status: 404, error: { detail: 'Es gibt keinen Spieler mit diesem Namen.' } }),
        ),
      );
      await open();
      await type('playerName', 'niemand');
      await click('Suchen');
      expect(el.querySelector('.error')?.textContent).toBe('Es gibt keinen Spieler mit diesem Namen.');
    });

    it('nimmt Anfragen an oder lehnt sie ab', async () => {
      await open();
      await click('Annehmen', '.incoming');
      expect(api.befriend).toHaveBeenCalledWith('id-dora');
      await click('Nein', '.incoming');
      expect(api.endFriendship).toHaveBeenCalledWith('id-dora');
    });

    it('zieht Anfragen zurueck und hebt Ignorieren auf', async () => {
      api.getFriends.mockReturnValue(of(friendLists({ outgoing: [player('hans')], ignored: [player('ina')] })));
      await open();
      await click('Zurückziehen');
      expect(api.endFriendship).toHaveBeenCalledWith('id-hans');
      await click('Aufheben');
      expect(api.stopIgnoring).toHaveBeenCalledWith('id-ina');
    });
  });

  describe('Einladungen', () => {
    it.each([
      ['Einladen', '.friends', 'invite', 'id-bert'],
      ['Annehmen', '.invitations', 'acceptInvitation', 'id-carl'],
    ] as const)('%s fuehrt in die Lobby und klappt das Panel ein', async (label, section, method, identifier) => {
      await open();
      await click(label, section);
      expect(api[method]).toHaveBeenCalledWith(identifier);
      expect(navigate).toHaveBeenCalledWith(['/games/lobby']);
      expect(el.querySelector('.panel')).toBeNull();
    });

    it('bleibt nach einem Fehler offen und zeigt ihn', async () => {
      api.invite.mockReturnValue(
        throwError(
          () => new HttpErrorResponse({ status: 409, error: { detail: 'Spieler ist bereits in einem Spiel.' } }),
        ),
      );
      await open();
      await click('Einladen', '.friends');
      expect(el.querySelector('.error')?.textContent).toBe('Spieler ist bereits in einem Spiel.');
      expect(navigate).not.toHaveBeenCalled();
    });

    it('lehnt ab, ohne die Seite zu wechseln', async () => {
      await open();
      await click('Nein', '.invitations');
      expect(api.declineInvitation).toHaveBeenCalledWith('id-carl');
      expect(navigate).not.toHaveBeenCalled();
    });
  });

  describe('Gespraech', () => {
    async function openChat(): Promise<void> {
      await open();
      await click('bert', '.friends');
    }

    it('holt Nachrichten ab, bestaetigt sie und zeigt sie nach der Rueckkehr weiter', async () => {
      await openChat();
      expect(texts()).toEqual(['Text 1', 'Text 2']);
      expect(api.confirmMessages).toHaveBeenCalledWith('id-bert', [1, 2]);

      api.getMessages.mockReturnValue(of([]));
      api.getChats.mockReturnValue(of([]));
      await click('Zurück');
      await tick(60_000);
      expect(el.querySelector('.friends .news')).toBeNull();
      await click('bert', '.friends');
      expect(texts()).toEqual(['Text 1', 'Text 2']);
      expect(api.confirmMessages).toHaveBeenCalledTimes(1);
    });

    it('laesst ein abgeholtes Gespraech mit einem Fremden in der Liste', async () => {
      await open();
      api.getMessages.mockReturnValue(of([chatMessage(2, 'fritz')]));
      api.getChats.mockReturnValue(of([]));
      await click('fritz', '.others');
      await click('Zurück');
      expect(text(el.querySelector('.others')!)).toBe('fritz');
    });

    it('sendet hoechstens 128 Zeichen, leert das Feld und nimmt die Nachricht als eigene in den Verlauf', async () => {
      await openChat();
      expect(button('Senden')!.disabled).toBe(true);
      expect(el.querySelector<HTMLInputElement>('input[name=text]')!.maxLength).toBe(128);

      await type('text', ' Hallo ');
      await click('Senden');

      expect(api.sendMessage).toHaveBeenCalledWith('id-bert', 'Hallo');
      expect(texts()).toEqual(['Text 1', 'Text 2', 'Text 3']);
      const senders = Array.from(el.querySelectorAll('.message .entry-meta')).map((meta) => text(meta).split(' ·')[0]);
      expect(senders).toEqual(['bert', 'bert', 'Du']);
      expect(el.querySelector<HTMLInputElement>('input[name=text]')!.value).toBe('');
    });

    it.each([
      [403, 'Dieser Spieler ignoriert dich.'],
      [409, 'Das Postfach dieses Spielers ist voll. Versuche es später noch einmal.'],
    ])('behaelt den Text, wenn das Senden mit %i scheitert', async (status, detail) => {
      api.sendMessage.mockReturnValue(throwError(() => new HttpErrorResponse({ status, error: { detail } })));
      await openChat();
      await type('text', 'Hallo');
      await click('Senden');
      expect(el.querySelector('.error')?.textContent).toBe(detail);
      expect(el.querySelector<HTMLInputElement>('input[name=text]')!.value).toBe('Hallo');
      expect(texts()).toEqual(['Text 1', 'Text 2']);
    });

    it('zeigt eine neue Nachricht, sobald ein Hinweis von social eintrifft', async () => {
      await openChat();
      api.getMessages.mockReturnValue(of([chatMessage(3, 'bert')]));
      arrived.next({ sender: 'social.chat', created_at: '2026-12-26T10:15:00+00:00', payload: 'Text' });
      await tick(500);
      expect(texts()).toEqual(['Text 1', 'Text 2', 'Text 3']);
    });

    it('entfernt und ignoriert erst nach Rueckfrage', async () => {
      const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
      await openChat();
      await click('Entfernen');
      await click('Ignorieren');
      expect(api.endFriendship).not.toHaveBeenCalled();
      expect(api.ignorePlayer).not.toHaveBeenCalled();

      confirm.mockReturnValue(true);
      await click('Entfernen');
      expect(api.endFriendship).toHaveBeenCalledWith('id-bert');
      await click('Ignorieren');
      expect(api.ignorePlayer).toHaveBeenCalledWith('id-bert');
      expect(el.querySelector('app-friend-list')).not.toBeNull();
      expect(sessionStorage.getItem(CHAT_HISTORY_KEY)).toBe('[]');
    });
  });
});
