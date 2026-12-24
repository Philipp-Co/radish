import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { wantedPost } from '../../../../../testing/wanted';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { WantedComponent } from './wanted.component';

describe('WantedComponent', () => {
  let api: { listWantedPosts: ReturnType<typeof vi.fn> };

  async function render(): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(false) } },
      ],
    });
    const fixture = TestBed.createComponent(WantedComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  const textsOf = (page: HTMLElement, selector: string) =>
    Array.from(page.querySelectorAll(selector)).map((element) => element.textContent);

  beforeEach(() => {
    api = { listWantedPosts: vi.fn() };
  });

  it('zeigt jeden Beitrag mit Titel, Zeitpunkt und Text in der gelieferten Reihenfolge', async () => {
    const created_at = new Date(2026, 11, 24, 9, 5).toISOString();
    api.listWantedPosts.mockReturnValue(of([wantedPost(2, { created_at }), wantedPost(1)]));

    const page = await render();

    expect(textsOf(page, 'article h3')).toEqual(['Titel 2', 'Titel 1']);
    expect(textsOf(page, 'article .text')).toEqual(['Text 2', 'Text 1']);
    expect(page.querySelector('article time')!.textContent).toBe('24.12.2026 09:05');
  });

  it('zeigt den Text unveraendert, mit Zeilenumbruechen und ohne HTML auszuwerten', async () => {
    const text = 'Zeile 1\n\nZeile 3 <b>fett</b>';
    api.listWantedPosts.mockReturnValue(of([wantedPost(1, { text })]));

    const page = await render();

    expect(textsOf(page, 'article .text')).toEqual([text]);
    expect(page.querySelector('article b')).toBeNull();
  });

  it('sagt beim Laden und ohne Beitraege Bescheid', async () => {
    const answer = new Subject<never[]>();
    api.listWantedPosts.mockReturnValue(answer);
    const page = await render();
    expect(page.textContent).toContain('Lade...');

    answer.next([]);
    await vi.waitFor(() => expect(page.textContent).toContain('Gerade suchen wir niemanden.'));
    expect(page.textContent).not.toContain('Lade...');
  });

  it('zeigt bei einem Ladefehler nur den Fehler', async () => {
    api.listWantedPosts.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));

    const page = await render();

    expect(textsOf(page, '.error')).toEqual(['Beiträge konnten nicht geladen werden.']);
    expect(page.textContent).not.toContain('Gerade suchen wir niemanden.');
  });
});
