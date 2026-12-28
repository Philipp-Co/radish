import { TestBed } from '@angular/core/testing';

import { AuthService } from './auth.service';
import { MAX_NOTIFICATIONS, NotificationService } from './notification.service';

const RECONNECT_DELAY_MS = 10_000;

function payloadFrom(player: string): string {
  return JSON.stringify({ events: [{ event: 'message', player, count: 1 }], omitted: 0 });
}

class FakeSocket {
  static opened: FakeSocket[] = [];

  readyState = 1;
  onopen: ((event: object) => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onclose: ((event: { wasClean: boolean; code: number }) => void) | null = null;

  constructor(readonly url: string) {
    FakeSocket.opened.push(this);
  }

  close(): void {
    this.readyState = 3;
  }

  deliver(sender: string, player = 'Anna'): void {
    this.onmessage?.({ data: JSON.stringify({ sender, payload: payloadFrom(player) }) });
  }

  drop(wasClean: boolean): void {
    this.readyState = 3;
    this.onclose?.({ wasClean, code: wasClean ? 1011 : 1006 });
  }
}

describe('NotificationService', () => {
  let service: NotificationService;
  let getValidAccessToken: ReturnType<typeof vi.fn<() => Promise<string | null>>>;

  const settle = () => vi.advanceTimersByTimeAsync(0);
  const senders = () => service.notifications().map((notification) => notification.sender);

  async function connected(): Promise<FakeSocket> {
    service.start();
    await settle();
    return FakeSocket.opened[0];
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] });
    FakeSocket.opened = [];
    vi.stubGlobal('WebSocket', FakeSocket);
    getValidAccessToken = vi.fn<() => Promise<string | null>>(async () => 'access-token');
    TestBed.configureTestingModule({
      providers: [{ provide: AuthService, useValue: { getValidAccessToken } }],
    });
    service = TestBed.inject(NotificationService);
  });

  afterEach(() => {
    service.stop();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it('sammelt Hinweise, der neueste zuerst, bis der Spieler sie schliesst', async () => {
    const socket = await connected();
    ['eins', 'zwei', 'drei'].forEach((sender) => socket.deliver(sender));

    expect(socket.url).toContain('/ws/notifications/?token=access-token');
    expect(service.notifications()[0]).toMatchObject({
      sender: 'drei',
      summary: { events: [{ event: 'message', player: 'Anna', count: 1 }], omitted: 0 },
    });
    expect(senders()).toEqual(['drei', 'zwei', 'eins']);

    service.dismiss(service.notifications()[1].id);
    expect(senders()).toEqual(['drei', 'eins']);

    service.dismissAll();
    expect(senders()).toEqual([]);
  });

  it('ergaenzt den offenen Hinweis desselben Absenders und beginnt nach dem Schliessen neu', async () => {
    const socket = await connected();
    socket.deliver('social.chat');
    socket.deliver('social.friends');
    const chatId = service.notifications()[1].id;
    socket.deliver('social.chat');
    socket.deliver('social.chat', 'Bert');

    expect(senders()).toEqual(['social.chat', 'social.friends']);
    expect(service.notifications()[0]).toEqual({
      id: chatId,
      sender: 'social.chat',
      summary: {
        events: [
          { event: 'message', player: 'Bert', count: 1 },
          { event: 'message', player: 'Anna', count: 2 },
        ],
        omitted: 0,
      },
    });

    service.dismiss(chatId);
    socket.deliver('social.chat');
    expect(service.notifications()[0].summary.events).toEqual([{ event: 'message', player: 'Anna', count: 1 }]);
  });

  it('ueberschreibt den aeltesten Hinweis, wenn der Ringpuffer voll ist', async () => {
    const socket = await connected();
    for (let number = 0; number <= MAX_NOTIFICATIONS; number++) {
      socket.deliver(String(number));
    }

    expect(senders()).toHaveLength(MAX_NOTIFICATIONS);
    expect(senders()[0]).toBe(String(MAX_NOTIFICATIONS));
    expect(senders().at(-1)).toBe('1');
  });

  it.each([true, false])('verbindet nach dem Ende mit frischem Token neu (sauber: %s)', async (wasClean) => {
    const first = await connected();
    first.deliver('vorher');
    getValidAccessToken.mockResolvedValue('neues-token');

    first.drop(wasClean);
    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS - 1);
    expect(FakeSocket.opened).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(1);

    expect(FakeSocket.opened).toHaveLength(2);
    expect(FakeSocket.opened[1].url).toContain('token=neues-token');
    FakeSocket.opened[1].deliver('nachher');
    expect(senders()).toEqual(['nachher', 'vorher']);
  });

  it('meldet jede geoeffnete Verbindung und jeden Hinweis', async () => {
    const reports: unknown[] = [];
    service.connected.subscribe(() => reports.push('verbunden'));
    service.arrived.subscribe((message) => reports.push(message));

    const first = await connected();
    first.onopen!({});
    first.deliver('social.chat');
    first.deliver('social.chat');
    first.drop(false);
    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS);
    FakeSocket.opened[1].onopen!({});

    const message = { sender: 'social.chat', payload: payloadFrom('Anna') };
    expect(reports).toEqual(['verbunden', message, message, 'verbunden']);
  });

  it('versucht es ohne Token spaeter wieder', async () => {
    getValidAccessToken.mockResolvedValueOnce(null);
    service.start();
    await settle();
    expect(FakeSocket.opened).toHaveLength(0);

    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS);
    expect(FakeSocket.opened).toHaveLength(1);
  });

  it('trennt mit stop() und verbindet danach nicht neu', async () => {
    const socket = await connected();
    service.stop();
    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS * 2);

    expect(socket.readyState).toBe(3);
    expect(FakeSocket.opened).toHaveLength(1);
  });

  it('oeffnet nichts, wenn stop() kommt, waehrend das Token noch fehlt', async () => {
    service.start();
    service.stop();
    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS * 2);

    expect(FakeSocket.opened).toHaveLength(0);
  });
});
