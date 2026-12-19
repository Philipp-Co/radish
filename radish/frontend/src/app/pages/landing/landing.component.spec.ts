import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { LandingComponent } from './landing.component';

describe('LandingComponent', () => {
  it('zeigt Abgemeldeten die Kopfleiste mit "Einloggen" und startet damit den Login', async () => {
    const auth = { isAuthenticated: vi.fn(() => false), login: vi.fn(() => Promise.resolve()) };
    TestBed.configureTestingModule({ providers: [provideRouter([]), { provide: AuthService, useValue: auth }] });
    const fixture = TestBed.createComponent(LandingComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const title = page.querySelector('header.site-topbar .site-topbar-title')!;
    const button = page.querySelector<HTMLButtonElement>('header.site-topbar button')!;
    button.click();
    await fixture.whenStable();

    expect(title.textContent).toBe('radish');
    expect(button.textContent?.trim()).toBe('Einloggen');
    expect(auth.login).toHaveBeenCalledWith('/games');
  });
});
