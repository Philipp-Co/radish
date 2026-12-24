import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of } from 'rxjs';

import { ApiService } from '../../../core/api.service';
import { GameCreateComponent } from './game-create.component';

@Component({ template: '' })
class StubPage {}

describe('GameCreateComponent', () => {
  it('erstellt nur mit Name und Passwort und geht danach in die Lobby', async () => {
    const api = { createGame: vi.fn(() => of({})) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          { path: 'games/create', component: GameCreateComponent },
          { path: 'games/lobby', component: StubPage },
        ]),
        { provide: ApiService, useValue: api },
      ],
    });
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/games/create');
    const el = harness.routeNativeElement!;
    const submit = el.querySelector<HTMLButtonElement>('button[type=submit]')!;
    const type = async (selector: string, value: string) => {
      const input = el.querySelector<HTMLInputElement>(selector)!;
      input.value = value;
      input.dispatchEvent(new Event('input'));
      await harness.fixture.whenStable();
    };

    await type('input[name=name]', 'Alpha');
    expect(submit.disabled).toBe(true);
    await type('input[name=password]', 'geheim');
    expect(submit.disabled).toBe(false);
    submit.click();
    await harness.fixture.whenStable();

    expect(api.createGame).toHaveBeenCalledWith('Alpha', 'geheim');
    expect(TestBed.inject(Router).url).toBe('/games/lobby');
  });
});
