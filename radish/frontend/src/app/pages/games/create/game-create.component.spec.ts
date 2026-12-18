import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { armyEntry } from '../../../../testing/catalog';
import { ApiService } from '../../../core/api.service';
import { GameCreateComponent } from './game-create.component';

@Component({ template: '' })
class StubPage {}

describe('GameCreateComponent', () => {
  let api: Record<'createGame' | 'listArmies', ReturnType<typeof vi.fn>>;
  let harness: RouterTestingHarness;

  async function open(): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          { path: 'games/create', component: GameCreateComponent },
          { path: 'games/lobby', component: StubPage },
        ]),
        { provide: ApiService, useValue: api },
      ],
    });
    harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/games/create');
    return harness.routeNativeElement!;
  }

  const stable = () => harness.fixture.whenStable();
  const submit = (el: HTMLElement) => el.querySelector<HTMLButtonElement>('button[type=submit]')!;
  const points = (el: HTMLElement) => el.querySelector<HTMLSelectElement>('select[name=pointsLimit]')!;
  const army = (el: HTMLElement, armyName: string) =>
    Array.from(el.querySelectorAll<HTMLOptionElement>('select[name=army] option')).find((o) =>
      o.text.startsWith(`${armyName} ·`),
    )!;

  async function chooseArmy(el: HTMLElement, armyName: string): Promise<void> {
    const select = el.querySelector<HTMLSelectElement>('select[name=army]')!;
    select.value = army(el, armyName).value;
    select.dispatchEvent(new Event('change'));
    await stable();
  }

  function type(el: HTMLElement, selector: string, value: string): void {
    const input = el.querySelector<HTMLInputElement>(selector)!;
    input.value = value;
    input.dispatchEvent(new Event('input'));
  }

  async function choosePoints(el: HTMLElement, label: string): Promise<void> {
    const select = points(el);
    select.selectedIndex = Array.from(select.options).findIndex((o) => o.text.trim() === label);
    select.dispatchEvent(new Event('change'));
    await stable();
  }

  beforeEach(() => {
    api = {
      createGame: vi.fn(() => of({})),
      listArmies: vi.fn(() =>
        of({
          armies: [
            armyEntry({ id: 1, name: 'Vorhut', total_cost: 450 }),
            armyEntry({ id: 2, name: 'Hauptmacht', total_cost: 900 }),
          ],
        }),
      ),
    };
  });

  it('bietet als Punkte nur 500, 750 und 1000 an', async () => {
    const el = await open();
    await stable();

    const options = Array.from(points(el).options);
    expect(options.map((o) => o.text.trim())).toEqual(['– Punkte wählen –', '500', '750', '1000']);
    expect(options[0].disabled).toBe(true);
    expect(points(el).selectedIndex).toBe(0);
    expect(submit(el).disabled).toBe(true);
  });

  it('die gewählten Punkte begrenzen die Armeen und gehen ans Backend', async () => {
    const el = await open();
    type(el, 'input[name=name]', 'Alpha');
    type(el, 'input[name=password]', 'geheim');
    await choosePoints(el, '750');

    expect(army(el, 'Hauptmacht').disabled).toBe(true);
    await chooseArmy(el, 'Vorhut');
    expect(submit(el).disabled).toBe(false);

    submit(el).click();
    await stable();

    expect(api.createGame).toHaveBeenCalledWith('Alpha', 'geheim', 750, 1);
    expect(TestBed.inject(Router).url).toBe('/games/lobby');
  });

  it('weniger Punkte heben eine zu teure Armee wieder auf', async () => {
    const el = await open();
    type(el, 'input[name=name]', 'Alpha');
    type(el, 'input[name=password]', 'geheim');
    await choosePoints(el, '1000');
    await chooseArmy(el, 'Hauptmacht');
    expect(submit(el).disabled).toBe(false);

    await choosePoints(el, '500');
    await stable();

    const select = el.querySelector<HTMLSelectElement>('select[name=army]')!;
    expect(select.selectedIndex).toBe(0);
    expect(submit(el).disabled).toBe(true);
  });
});
