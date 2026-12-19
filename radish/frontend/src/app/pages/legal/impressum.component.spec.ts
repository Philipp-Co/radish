import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { routes } from '../../app.routes';
import { ImpressumComponent } from './impressum.component';

describe('ImpressumComponent', () => {
  it('zeigt unter /impressum ohne Anmeldung die Ueberschrift und den Titel', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter(routes)] });
    const harness = await RouterTestingHarness.create();

    await harness.navigateByUrl('/impressum');

    expect(harness.routeNativeElement?.querySelector('h1')?.textContent).toBe('Impressum');
    expect(TestBed.inject(Title).getTitle()).toBe('radish -- Impressum');
  });

  it('zeigt die Abschnitte mit Beispielwerten und den Hinweis darauf', async () => {
    const fixture = TestBed.createComponent(ImpressumComponent);
    await fixture.whenStable();
    const page: HTMLElement = fixture.nativeElement;

    const headings = Array.from(page.querySelectorAll('h2')).map((h) => h.textContent);
    const mail = page.querySelector<HTMLAnchorElement>('a[href^="mailto:"]');

    expect(headings).toEqual([
      'Angaben gemäß § 5 DDG',
      'Vertreten durch',
      'Kontakt',
      'Registereintrag',
      'Umsatzsteuer-ID',
      'Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV',
    ]);
    expect(page.textContent).toContain('Beispielinhalt');
    expect(page.textContent).toContain('Max Mustermann');
    expect(mail?.getAttribute('href')).toBe('mailto:kontakt@example.com');
  });
});
