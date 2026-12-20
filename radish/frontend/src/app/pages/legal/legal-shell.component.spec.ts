import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Title } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { routes } from '../../app.routes';

describe('LegalShellComponent', () => {
  async function open(url: string): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    });
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl(url);
    return harness.fixture.nativeElement;
  }

  it.each([
    ['/impressum', 'app-impressum', 'Impressum'],
    ['/datenschutz', 'app-datenschutz', 'Datenschutz'],
    ['/lizenzen', 'app-lizenzen', 'Lizenzen'],
  ])('zeigt unter %s ohne Anmeldung die Kopfleiste, die Seite und ihren Titel', async (url, page, heading) => {
    const root = await open(url);

    const link = root.querySelector<HTMLAnchorElement>('app-legal-shell .site-topbar a')!;
    const h1 = root.querySelector(`app-legal-shell ${page} h1`)!;

    expect(link.textContent).toContain('Zur Startseite');
    expect(link.getAttribute('href')).toBe('/');
    expect(h1.textContent!.replace(/\u00AD/g, '')).toBe(heading);
    expect(TestBed.inject(Title).getTitle()).toBe(`radish -- ${heading}`);
  });

  it('laesst die Startseite "/" bei der Landing', async () => {
    const root = await open('/');

    expect(root.querySelector('app-landing')).not.toBeNull();
    expect(root.querySelector('app-legal-shell')).toBeNull();
  });
});
