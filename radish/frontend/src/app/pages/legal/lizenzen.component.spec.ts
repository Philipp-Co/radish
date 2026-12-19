import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { routes } from '../../app.routes';
import { LizenzenComponent } from './lizenzen.component';

describe('LizenzenComponent', () => {
  it('zeigt unter /lizenzen ohne Anmeldung die Ueberschrift und den Titel', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter(routes)] });
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/lizenzen');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Lizenzen');
    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Lizenzen');
  });

  it('zeigt je Eintrag Name, Lizenz und Link zum Lizenztext, Schriften mit lokalem Text', async () => {
    const fixture = TestBed.createComponent(LizenzenComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const entries = Array.from(page.querySelectorAll('.entry')).map((e) => ({
      name: e.querySelector('.entry-title')!.textContent,
      meta: e.querySelector('.entry-meta')!.textContent,
      link: e.querySelector('a')!,
    }));
    const href = (name: string) => entries.find((e) => e.name === name)!.link.getAttribute('href');

    expect(entries.length).toBeGreaterThan(0);
    expect(entries.every((e) => e.meta !== '' && e.link.textContent === 'Lizenztext')).toBe(true);
    expect(href('Michroma')).toBe('/fonts/michroma/OFL.txt');
    expect(href('Exo 2')).toBe('/fonts/exo2/OFL.txt');
    expect(entries.find((e) => e.name === 'Angular')!.meta).toContain('MIT');
  });
});
