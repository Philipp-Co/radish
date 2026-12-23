import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import type { MockInstance } from 'vitest';

import { ApiService, GameDetail } from '../../../core/api.service';
import { LobbyComponent } from './lobby.component';

function game(overrides: Partial<GameDetail> = {}): GameDetail {
  return {
    id: 1,
    name: 'Alpha',
    host_identifier: 'anna',
    second_player_identifier: null,
    points_limit: 1000,
    host_army_name: 'Vorhut',
    second_player_army_name: null,
    status: 'lobby',
    is_host: true,
    ...overrides,
  };
}

describe('LobbyComponent', () => {
  let current: () => Observable<{ game: GameDetail | null }>;
  let api: {
    getCurrentGame: ReturnType<typeof vi.fn>;
    getMapNames: ReturnType<typeof vi.fn>;
    listArmies: ReturnType<typeof vi.fn>;
    startGame: ReturnType<typeof vi.fn>;
    leaveGame: ReturnType<typeof vi.fn>;
  };
  let fixture: ComponentFixture<LobbyComponent>;
  let navigate: MockInstance<Router['navigate']>;

  async function render(): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      imports: [LobbyComponent],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
    navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    fixture = TestBed.createComponent(LobbyComponent);
    fixture.detectChanges();
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  /** Naechster Abruf des Pollings (alle 2 s). */
  async function poll(): Promise<void> {
    vi.advanceTimersByTime(2000);
    await fixture.whenStable();
  }

  const text = (el: HTMLElement) => el.textContent?.replace(/\s+/g, ' ') ?? '';
  const button = (el: HTMLElement, label: string) =>
    Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.trim() === label);
  const options = (el: HTMLElement) =>
    Array.from(el.querySelectorAll<HTMLOptionElement>('select[name=map] option')).map((o) => o.textContent?.trim());

  /** Wählt eine Karte im Dropdown, wie es der Host mit der Maus täte. */
  async function chooseMap(el: HTMLElement, name: string): Promise<void> {
    const select = el.querySelector<HTMLSelectElement>('select[name=map]')!;
    select.value = name;
    select.dispatchEvent(new Event('change'));
    await fixture.whenStable();
  }

  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    current = () => of({ game: game() });
    api = {
      getCurrentGame: vi.fn(() => current()),
      getMapNames: vi.fn(() => of(['Anger', 'Furt'])),
      listArmies: vi.fn(() => of({ armies: [] })),
      startGame: vi.fn(),
      leaveGame: vi.fn(),
    };
  });

  afterEach(() => {
    fixture.destroy();
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it('wartet als Host auf einen Gegner, Start ist gesperrt', async () => {
    const el = await render();
    expect(el.querySelector('.game .entry-title')?.textContent).toBe('Alpha');
    expect(el.querySelector('.game .entry-meta')?.textContent).toBe('1000 Punkte');
    expect(text(el)).toContain('Freier Platz');
    expect(text(el)).toContain('Warte auf Gegner...');
    expect(button(el, 'Spiel starten')?.disabled).toBe(true);
  });

  it('bemerkt per Polling, dass ein Gegner beigetreten ist', async () => {
    const el = await render();
    current = () => of({ game: game({ second_player_identifier: 'bert', second_player_army_name: 'Horde' }) });

    await poll();

    const secondSeat = el.querySelectorAll('.players li')[1];
    expect(Array.from(secondSeat.querySelectorAll('span')).map((s) => s.textContent)).toEqual([
      'bert',
      'Horde',
    ]);
    expect(text(el)).toContain('du kannst das Spiel starten');
    // Erst mit einer Karte.
    expect(button(el, 'Spiel starten')?.disabled).toBe(true);
    await chooseMap(el, 'Furt');
    expect(button(el, 'Spiel starten')?.disabled).toBe(false);
  });

  it('zeigt dem Host die Karten zur Auswahl, noch ohne gewählte', async () => {
    const el = await render();

    expect(options(el)).toEqual(['– Karte wählen –', 'Anger', 'Furt']);
    expect(el.querySelector<HTMLSelectElement>('select[name=map]')!.value).toBe('');
  });

  it('startet das Spiel auf der gewählten Karte', async () => {
    current = () => of({ game: game({ second_player_identifier: 'bert' }) });
    api.startGame.mockReturnValue(of(game({ second_player_identifier: 'bert', status: 'running' })));
    const el = await render();

    await chooseMap(el, 'Anger');
    button(el, 'Spiel starten')!.click();
    await fixture.whenStable();

    expect(api.startGame).toHaveBeenCalledWith('Anger');
    expect(navigate).toHaveBeenCalledWith(['/games/current']);
  });

  it('sagt dem Host, wenn es noch keine Karte gibt', async () => {
    current = () => of({ game: game({ second_player_identifier: 'bert' }) });
    api.getMapNames.mockReturnValue(of([]));
    const el = await render();

    expect(text(el)).toContain('Es gibt noch keine Karte – ein Admin muss zuerst eine anlegen.');
    expect(button(el, 'Spiel starten')?.disabled).toBe(true);
  });

  it('zeigt, wenn die Karten nicht geladen werden können', async () => {
    api.getMapNames.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    const el = await render();

    expect(el.querySelector('.error')?.textContent).toBe('Karten konnten nicht geladen werden.');
  });

  it('zeigt eine Meldung zur Karte mit dem Feld davor', async () => {
    current = () => of({ game: game({ second_player_identifier: 'bert' }) });
    api.startGame.mockReturnValue(
      throwError(
        () => new HttpErrorResponse({ status: 400, error: { map: ['Die Karte „Furt“ gibt es nicht.'] } }),
      ),
    );
    const el = await render();

    await chooseMap(el, 'Furt');
    button(el, 'Spiel starten')!.click();
    await fixture.whenStable();

    expect(el.querySelector('.error')?.textContent).toBe('Karte: Die Karte „Furt“ gibt es nicht.');
  });

  it('zeigt dem zweiten Spieler keinen Start-Knopf', async () => {
    current = () => of({ game: game({ is_host: false, second_player_identifier: 'bert' }) });
    const el = await render();
    expect(button(el, 'Spiel starten')).toBeUndefined();
    expect(el.querySelector('select[name=map]')).toBeNull();
    expect(text(el)).toContain('Warte, bis der Host das Spiel startet...');
  });

  it('geht zum aktuellen Spiel, sobald es laeuft, und hoert auf zu pollen', async () => {
    await render();
    current = () => of({ game: game({ status: 'running', second_player_identifier: 'bert' }) });

    await poll();
    expect(navigate).toHaveBeenCalledWith(['/games/current']);

    const calls = api.getCurrentGame.mock.calls.length;
    await poll();
    expect(api.getCurrentGame.mock.calls.length).toBe(calls);
  });

  it('pollt nach einem Fehler weiter und zeigt ihn an', async () => {
    current = () => throwError(() => new HttpErrorResponse({ status: 502 }));
    const el = await render();
    expect(text(el)).toContain('Spielzustand konnte nicht geladen werden');

    current = () => of({ game: game() });
    await poll();
    expect(text(el)).not.toContain('Spielzustand konnte nicht geladen werden');
    expect(text(el)).toContain('Warte auf Gegner...');
  });

  it('meldet, dass das Spiel beendet wurde, wenn es verschwindet', async () => {
    const el = await render();
    current = () => of({ game: null });
    await poll();
    expect(text(el)).toContain('Das Spiel wurde beendet.');
  });

  it('findet ein Spiel, das erst nach dem Oeffnen entsteht', async () => {
    current = () => of({ game: null });
    const el = await render();
    expect(text(el)).toContain('Du bist gerade in keinem Spiel.');

    current = () => of({ game: game() });
    await poll();

    expect(text(el)).toContain('Warte auf Gegner...');
  });

  it('zeigt die Fehlermeldung, wenn der Start scheitert', async () => {
    current = () => of({ game: game({ second_player_identifier: 'bert' }) });
    api.startGame.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 503, error: { detail: 'Kein Spielserver frei.' } })),
    );
    const el = await render();

    await chooseMap(el, 'Furt');
    button(el, 'Spiel starten')!.click();
    await fixture.whenStable();

    expect(api.startGame).toHaveBeenCalledWith('Furt');
    expect(el.querySelector('.error')?.textContent).toBe('Kein Spielserver frei.');
    expect(button(el, 'Spiel starten')?.disabled).toBe(false);
  });

  it('fragt beim Verlassen nach und geht zur Spieleliste', async () => {
    api.leaveGame.mockReturnValue(of({ status: 'left' }));
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    const el = await render();

    button(el, 'Verlassen')!.click();
    await fixture.whenStable();

    expect(window.confirm).toHaveBeenCalledWith('Lobby wirklich verlassen?');
    expect(navigate).toHaveBeenCalledWith(['/games/list']);
  });
});
