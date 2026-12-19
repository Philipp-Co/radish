import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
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

  it('zeigt ueber den Rechtsseiten die Kopfleiste mit dem Link zur Startseite', async () => {
    const root = await open('/datenschutz');

    const link = root.querySelector<HTMLAnchorElement>('app-legal-shell .site-topbar a')!;
    const page = root.querySelector('app-legal-shell app-datenschutz')!;

    expect(link.textContent).toContain('Zur Startseite');
    expect(link.getAttribute('href')).toBe('/');
    expect(page.querySelector('h1')!.textContent).toBe('Datenschutz');
  });

  it('laesst die Startseite "/" bei der Landing', async () => {
    const root = await open('/');

    expect(root.querySelector('app-landing')).not.toBeNull();
    expect(root.querySelector('app-legal-shell')).toBeNull();
  });
});
