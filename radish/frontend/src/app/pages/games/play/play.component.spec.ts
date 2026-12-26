import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { routes } from '../../../app.routes';
import { AuthService } from '../../../core/auth.service';

describe('PlayComponent', () => {
  it('fuehrt unter /games/play zu allem, was mit dem Spielen zu tun hat', async () => {
    const auth = { isAuthenticated: () => true, isPlayer: signal(false) };
    TestBed.configureTestingModule({
      providers: [provideRouter(routes), { provide: AuthService, useValue: auth }],
    });
    const harness = await RouterTestingHarness.create('/games/play');
    await harness.fixture.whenStable();

    const page: HTMLElement = harness.fixture.nativeElement;
    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Spielen');
    expect(Array.from(page.querySelectorAll('main a')).map((tile) => tile.getAttribute('href'))).toEqual([
      '/games/current',
      '/games/list',
      '/games/create',
      '/games/armies',
      '/games/how-to',
    ]);
  });
});
