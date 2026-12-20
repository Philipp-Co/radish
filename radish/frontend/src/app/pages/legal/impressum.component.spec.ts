import { TestBed } from '@angular/core/testing';

import { ImpressumComponent } from './impressum.component';

describe('ImpressumComponent', () => {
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
