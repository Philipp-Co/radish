import { TestBed } from '@angular/core/testing';

import { AuthService } from './auth.service';
import { MAX_NOTIFICATIONS, NotificationService } from './notification.service';

const RECONNECT_DELAY_MS = 10_000;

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

  deliver(payload: string): void {
    const data = JSON.stringify({ sender: 'Anna', created_at: '2026-12-25T10:15:00+00:00', payload });
    this.onmessage?.({ data });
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
  const payloads = () => service.notifications().map((notification) => notification.payload);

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
    ['eins', 'zwei', 'drei'].forEach((payload) => socket.deliver(payload));

    expect(socket.url).toContain('/ws/notifications/?token=access-token');
    expect(service.notifications()[0]).toMatchObject({ sender: 'Anna', payload: 'drei' });
    expect(payloads()).toEqual(['drei', 'zwei', 'eins']);

    service.dismiss(service.notifications()[1].id);
    expect(payloads()).toEqual(['drei', 'eins']);

    service.dismissAll();
    expect(payloads()).toEqual([]);
  });

  it('ueberschreibt den aeltesten Hinweis, wenn der Ringpuffer voll ist', async () => {
    const socket = await connected();
    for (let number = 0; number <= MAX_NOTIFICATIONS; number++) {
      socket.deliver(String(number));
    }

    expect(payloads()).toHaveLength(MAX_NOTIFICATIONS);
    expect(payloads()[0]).toBe(String(MAX_NOTIFICATIONS));
    expect(payloads().at(-1)).toBe('1');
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
    expect(payloads()).toEqual(['nachher', 'vorher']);
  });

  it('meldet jede geoeffnete Verbindung und jeden Hinweis', async () => {
    const reports: string[] = [];
    service.connected.subscribe(() => reports.push('verbunden'));
    service.arrived.subscribe((message) => reports.push(message.payload));

    const first = await connected();
    first.onopen!({});
    first.deliver('eins');
    first.drop(false);
    await vi.advanceTimersByTimeAsync(RECONNECT_DELAY_MS);
    FakeSocket.opened[1].onopen!({});

    expect(reports).toEqual(['verbunden', 'eins', 'verbunden']);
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
