import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { SiteFooterComponent } from './site-footer.component';

describe('SiteFooterComponent', () => {
  it('zeigt nur die Links zu Impressum, Datenschutz und Lizenzen', async () => {
    TestBed.configureTestingModule({ providers: [provideRouter([])] });
    const fixture = TestBed.createComponent(SiteFooterComponent);
    await fixture.whenStable();
    const footer: HTMLElement = fixture.nativeElement;

    const links = Array.from(footer.querySelectorAll('a')).map((a) => [a.textContent, a.getAttribute('href')]);

    expect(links).toEqual([
      ['Impressum', '/impressum'],
      ['Datenschutz', '/datenschutz'],
      ['Lizenzen', '/lizenzen'],
    ]);
    expect(footer.textContent?.replace(/\s+/g, '')).toBe('ImpressumDatenschutzLizenzen');
  });
});
