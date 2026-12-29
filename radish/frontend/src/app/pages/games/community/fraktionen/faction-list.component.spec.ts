import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';

import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { FactionListComponent } from './faction-list.component';

describe('FactionListComponent', () => {
  let api: Record<'listFactions' | 'listFactionArticles', ReturnType<typeof vi.fn>>;

  async function render(isFluffAdmin = false): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isFluffAdmin: signal(isFluffAdmin) } },
      ],
    });
    const fixture = TestBed.createComponent(FactionListComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  beforeEach(() => {
    api = { listFactions: vi.fn(() => of([])), listFactionArticles: vi.fn(() => of([])) };
  });

  it('zeigt je Fraktion eine Kachel nur mit ihrem Namen', async () => {
    api.listFactions.mockReturnValue(
      of([
        { name: 'Menschen', image_id: 'b1' },
        { name: 'Späher/Süd', image_id: null },
      ]),
    );

    const page = await render();

    const tiles = Array.from(page.querySelectorAll('a.tile'));
    expect(tiles.map((tile) => tile.textContent!.trim())).toEqual(['Menschen', 'Späher/Süd']);
    expect(tiles.map((tile) => tile.getAttribute('href'))).toEqual([
      '/games/community/fraktionen/Menschen',
      '/games/community/fraktionen/Sp%C3%A4her%2FS%C3%BCd',
    ]);
    expect(page.querySelector('img')).toBeNull();
  });

  it('sagt, wenn es keine gibt oder sie nicht zu laden sind', async () => {
    expect((await render()).textContent).toContain('noch keine Fraktion');

    TestBed.resetTestingModule();
    api.listFactions.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    expect((await render()).querySelector('.error')!.textContent).toContain('nicht geladen');
  });

  it('sucht Texte ohne Katalogeintrag nur fuer Fluff-Admins', async () => {
    await render();
    expect(api.listFactionArticles).not.toHaveBeenCalled();

    TestBed.resetTestingModule();
    await render(true);
    expect(api.listFactionArticles).toHaveBeenCalledTimes(1);
  });
});
