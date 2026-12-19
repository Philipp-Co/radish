import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { routes } from '../../app.routes';
import { DatenschutzComponent } from './datenschutz.component';

describe('DatenschutzComponent', () => {
  it('zeigt unter /datenschutz ohne Anmeldung die Ueberschrift und den Titel', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter(routes)] });
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/datenschutz');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Datenschutz');
    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Datenschutz');
  });

  it('zeigt die Abschnitte des Beispieltexts, den Hinweis darauf und verweist aufs Impressum', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(DatenschutzComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const headings = Array.from(page.querySelectorAll('h2')).map((h) => h.textContent);

    expect(headings).toEqual([
      'Verantwortlicher',
      'Datenschutzbeauftragter',
      'Aufruf der Website',
      'Anmeldung',
      'Spieldaten',
      'Schriftarten',
      'Cookies',
      'Deine Rechte',
    ]);
    expect(page.textContent).toContain('Beispielinhalt');
    expect(page.querySelector('a[href="/impressum"]')?.textContent).toBe('Impressum');
  });
});
