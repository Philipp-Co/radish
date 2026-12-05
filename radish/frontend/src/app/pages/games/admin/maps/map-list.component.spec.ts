import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';

import { ApiService } from '../../../../core/api.service';
import { MapListComponent } from './map-list.component';

describe('MapListComponent', () => {
  let api: Record<'listMaps' | 'deleteMap', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<MapListComponent>;

  async function render(): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      imports: [MapListComponent],
      providers: [provideRouter([]), { provide: ApiService, useValue: api }],
    });
    fixture = TestBed.createComponent(MapListComponent);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  const links = (el: HTMLElement) =>
    Array.from(el.querySelectorAll<HTMLAnchorElement>('li a')).map((a) => [a.textContent, a.getAttribute('href')]);
  const deleteButton = (el: HTMLElement, name: string) =>
    el.querySelector<HTMLButtonElement>(`button[aria-label="Karte ${name} löschen"]`)!;

  beforeEach(() => {
    api = { listMaps: vi.fn(() => of(['Anger', 'Lichtung im Wald'])), deleteMap: vi.fn(() => of(undefined)) };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt jede Karte mit einem Link in den Editor', async () => {
    const el = await render();

    expect(links(el)).toEqual([
      ['Anger', '/edit/Anger'],
      ['Lichtung im Wald', '/edit/Lichtung%20im%20Wald'],
    ]);
  });

  it('sagt, wenn es noch keine Karte gibt', async () => {
    api.listMaps.mockReturnValue(of([]));
    const el = await render();

    expect(el.querySelector('.card')?.textContent).toContain('Noch keine Karte angelegt.');
  });

  it('zeigt den Ladefehler', async () => {
    api.listMaps.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    const el = await render();

    expect(el.querySelector('.error')?.textContent).toBe('Karten konnten nicht geladen werden.');
  });

  it('führt zu einer neuen Karte', async () => {
    const el = await render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);

    Array.from(el.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Neue Karte')!.click();

    expect(navigate).toHaveBeenCalledWith(['/games/admin/maps/new']);
  });

  it('löscht eine Karte nach Rückfrage und nimmt sie aus der Liste', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    const el = await render();

    deleteButton(el, 'Anger').click();
    await fixture.whenStable();

    expect(confirm).toHaveBeenCalledWith('Karte „Anger“ wirklich löschen?');
    expect(api.deleteMap).toHaveBeenCalledWith('Anger');
    expect(links(el).map(([name]) => name)).toEqual(['Lichtung im Wald']);
  });

  it('löscht nichts, wenn die Rückfrage abgelehnt wird', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false);
    const el = await render();

    deleteButton(el, 'Anger').click();
    await fixture.whenStable();

    expect(api.deleteMap).not.toHaveBeenCalled();
    expect(links(el)).toHaveLength(2);
  });

  it('zeigt, wenn das Löschen scheitert, und lässt die Karte stehen', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    api.deleteMap.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    const el = await render();

    deleteButton(el, 'Anger').click();
    await fixture.whenStable();

    expect(el.querySelector('.error')?.textContent).toBe('Karte „Anger“ nicht gelöscht.');
    expect(links(el)).toHaveLength(2);
  });
});
