import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { PageLoader } from './page-loader';

describe('PageLoader', () => {
  let load: ReturnType<typeof vi.fn>;

  const create = () => TestBed.runInInjectionContext(() => new PageLoader<string>(load, 'Laden fehlgeschlagen.'));
  const failWith = (error: unknown) =>
    load.mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 500, error })));

  beforeEach(() => {
    load = vi.fn((page: number) => of(`Seite ${page}`));
  });

  it('meldet einen Fehler, laesst die alte Seite stehen und erholt sich beim naechsten Laden', () => {
    const loader = create();
    loader.request(1);
    failWith({ detail: 'Dieses Topic gibt es nicht.' });

    loader.request(2);

    expect(loader.error()).toBe('Dieses Topic gibt es nicht.');
    expect(loader.page()).toBe('Seite 1');
    expect(loader.busy()).toBe(false);

    loader.request(3);

    expect(loader.error()).toBeNull();
    expect(loader.page()).toBe('Seite 3');
  });

  it('nennt die Rueckfallmeldung, wenn das Backend keinen Grund nennt', () => {
    const loader = create();
    failWith('<html>');

    loader.request(1);

    expect(loader.error()).toBe('Laden fehlgeschlagen.');
    expect(loader.page()).toBeNull();
  });

  it('verwirft eine noch laufende Anfrage, wenn eine neue kommt', () => {
    const slow = new Subject<string>();
    load.mockReturnValueOnce(slow);
    const loader = create();

    loader.request(1);
    expect(loader.busy()).toBe(true);
    loader.request(2);
    slow.next('Seite 1');

    expect(loader.page()).toBe('Seite 2');
    expect(loader.busy()).toBe(false);
  });
});
