import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { NEVER } from 'rxjs';

import { memoryStorage } from '../../../testing/social';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { GamesShellComponent } from './games-shell.component';

describe('GamesShellComponent', () => {
  it.each([true, false])('zeigt Freunde-Panel und Hinweise nur mit der Rolle Player (%s)', async (isPlayer) => {
    vi.stubGlobal('localStorage', memoryStorage());
    const api = { getFriends: vi.fn(() => NEVER), getInvitations: vi.fn(() => NEVER), getChats: vi.fn(() => NEVER) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isPlayer: signal(isPlayer), getValidAccessToken: async () => null } },
      ],
    });
    const fixture = TestBed.createComponent(GamesShellComponent);
    await fixture.whenStable();

    const shell: HTMLElement = fixture.nativeElement;
    expect(shell.querySelector('app-social-panel') !== null).toBe(isPlayer);
    expect(shell.querySelector('app-notification-list') !== null).toBe(isPlayer);
    expect(api.getFriends).toHaveBeenCalledTimes(isPlayer ? 1 : 0);
    fixture.destroy();
    vi.unstubAllGlobals();
  });
});
