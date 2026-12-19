import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { DatenschutzComponent } from './datenschutz.component';

describe('DatenschutzComponent', () => {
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
