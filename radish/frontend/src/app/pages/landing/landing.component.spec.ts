import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { newsEntry, newsPage } from '../../../testing/news';
import { wantedPost } from '../../../testing/wanted';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { LandingComponent } from './landing.component';

describe('LandingComponent', () => {
  it('zeigt Abgemeldeten die Kopfleiste mit "Einloggen" und startet damit den Login', async () => {
    const auth = { isAuthenticated: vi.fn(() => false), login: vi.fn(() => Promise.resolve()) };
    const api = { listWantedPosts: () => of([]), listNews: () => of(newsPage([])) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: auth },
        { provide: ApiService, useValue: api },
      ],
    });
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

  it('zeigt Abgemeldeten als letzten Abschnitt die Beitraege der Community', async () => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { isAuthenticated: () => false } },
        { provide: ApiService, useValue: { listWantedPosts: () => of([wantedPost(1)]), listNews: () => of(newsPage([])) } },
      ],
    });
    const fixture = TestBed.createComponent(LandingComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const lastSection = page.querySelector('main')!.lastElementChild!;

    expect(lastSection.querySelector('article h3')?.textContent).toBe('Titel 1');
    expect(lastSection.querySelector('article .text')?.textContent).toBe('Text 1');
  });

  it('zeigt Abgemeldeten die News direkt ueber den Beitraegen der Community', async () => {
    const api = { listWantedPosts: () => of([wantedPost(1)]), listNews: () => of(newsPage([newsEntry(7)])) };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { isAuthenticated: () => false } },
        { provide: ApiService, useValue: api },
      ],
    });
    const fixture = TestBed.createComponent(LandingComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const titles = Array.from(page.querySelectorAll('article h3')).map((title) => title.textContent);

    expect(titles).toEqual(['News 7', 'Titel 1']);
  });
});
