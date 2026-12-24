import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';

import { armyEntry } from '../../../../testing/catalog';
import { gameDetail } from '../../../../testing/games';
import { ApiService, GameDetail } from '../../../core/api.service';
import { LobbySetupComponent } from './lobby-setup.component';

describe('LobbySetupComponent', () => {
  let api: Record<'listArmies' | 'chooseArmy' | 'choosePoints', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<LobbySetupComponent>;
  let changes: GameDetail[];

  async function render(game: GameDetail): Promise<HTMLElement> {
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: ApiService, useValue: api }] });
    fixture = TestBed.createComponent(LobbySetupComponent);
    changes = [];
    fixture.componentInstance.gameChange.subscribe((changed) => changes.push(changed));
    await show(game);
    return fixture.nativeElement as HTMLElement;
  }

  async function show(game: GameDetail): Promise<void> {
    fixture.componentRef.setInput('game', game);
    await fixture.whenStable();
    await fixture.whenStable();
  }

  const points = (el: HTMLElement) => el.querySelector<HTMLSelectElement>('select[name=pointsLimit]');
  const armies = (el: HTMLElement) => el.querySelector<HTMLSelectElement>('select[name=army]')!;
  const army = (el: HTMLElement, name: string) =>
    Array.from(armies(el).options).find((o) => o.text.trim().startsWith(`${name} ·`))!;

  async function choose(select: HTMLSelectElement, label: string): Promise<void> {
    select.selectedIndex = Array.from(select.options).findIndex((o) => o.text.trim().startsWith(label));
    select.dispatchEvent(new Event('change'));
    await fixture.whenStable();
  }

  beforeEach(() => {
    api = {
      chooseArmy: vi.fn(),
      choosePoints: vi.fn(),
      listArmies: vi.fn(() =>
        of({
          armies: [
            armyEntry({ id: 1, name: 'Vorhut', total_cost: 450 }),
            armyEntry({ id: 2, name: 'Hauptmacht', total_cost: 900 }),
            armyEntry({ id: 3, name: 'Leer', unit_count: 0, total_cost: 0 }),
          ],
        }),
      ),
    };
  });

  it('bietet dem Host nur 500, 750 und 1000 Punkte an und schickt die Wahl ans Backend', async () => {
    const changed = gameDetail({ points_limit: 750 });
    api.choosePoints.mockReturnValue(of(changed));
    const el = await render(gameDetail());
    expect(Array.from(points(el)!.options).map((o) => o.text.trim())).toEqual(['500', '750', '1000']);
    expect(points(el)!.selectedIndex).toBe(0);

    await choose(points(el)!, '750');

    expect(api.choosePoints).toHaveBeenCalledWith(750);
    expect(changes).toEqual([changed]);
  });

  it('zeigt dem Gast nur die Armee', async () => {
    const el = await render(gameDetail({ is_host: false }));
    expect(points(el)).toBeNull();
    expect(armies(el)).not.toBeNull();
  });

  it('sperrt zu teure und leere Armeen und schickt die gewaehlte ans Backend', async () => {
    const changed = gameDetail({ own_army_id: 1, host_army_name: 'Vorhut' });
    api.chooseArmy.mockReturnValue(of(changed));
    const el = await render(gameDetail());
    expect(army(el, 'Vorhut').disabled).toBe(false);
    expect(army(el, 'Hauptmacht').text.trim()).toMatch(/^Hauptmacht · 900 Punkte · .* \(mehr als 500 Punkte\)$/);
    expect(army(el, 'Hauptmacht').disabled).toBe(true);
    expect(army(el, 'Leer').disabled).toBe(true);
    expect(army(el, 'Leer').text).toContain('(noch keine Einheiten)');

    await choose(armies(el), 'Vorhut');

    expect(api.chooseArmy).toHaveBeenCalledWith(1);
    expect(changes).toEqual([changed]);
  });

  it('belegt die gewaehlte Armee vor und hebt sie auf, wenn weniger Punkte sie zu teuer machen', async () => {
    const el = await render(gameDetail({ points_limit: 1000, own_army_id: 2 }));
    expect(army(el, 'Hauptmacht').selected).toBe(true);

    await show(gameDetail({ points_limit: 500, own_army_id: 2 }));

    expect(armies(el).selectedIndex).toBe(0);
    expect(api.chooseArmy).not.toHaveBeenCalled();
  });

  it('zeigt die Fehlermeldung des Backends', async () => {
    api.chooseArmy.mockReturnValue(
      throwError(() => new HttpErrorResponse({ status: 409, error: { detail: 'Das Spiel wurde bereits gestartet.' } })),
    );
    const el = await render(gameDetail());

    await choose(armies(el), 'Vorhut');

    expect(el.querySelector('.error')?.textContent).toBe('Das Spiel wurde bereits gestartet.');
    expect(changes).toEqual([]);
  });
});
