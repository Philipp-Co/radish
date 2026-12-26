import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';

import { newsEntry, newsPage } from '../../../../testing/news';
import { ApiService, NewsPage } from '../../../core/api.service';
import { NewestNewsComponent } from './newest-news.component';

describe('NewestNewsComponent', () => {
  async function render(answer: Observable<NewsPage>): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [provideRouter([]), { provide: ApiService, useValue: { listNews: () => answer } }],
    });
    const fixture = TestBed.createComponent(NewestNewsComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  it('zeigt die drei neuesten gekuerzt und fuehrt zum jeweiligen Eintrag', async () => {
    const long = newsEntry(4, { text: 'x'.repeat(200) });
    const section = await render(of(newsPage([long, newsEntry(3), newsEntry(2), newsEntry(1)])));

    const tiles = Array.from(section.querySelectorAll('a'));
    expect(tiles.map((tile) => tile.getAttribute('href'))).toEqual([
      '/games/community/news#news-4',
      '/games/community/news#news-3',
      '/games/community/news#news-2',
    ]);
    expect(tiles.map((tile) => tile.querySelector('span')!.textContent)).toEqual([
      `${'x'.repeat(128)}...`,
      'Text 3',
      'Text 2',
    ]);
    expect(tiles[0].querySelector('time')!.getAttribute('datetime')).toBe(long.published_at);
  });

  it.each([
    ['ohne News', of(newsPage([]))],
    ['bei einem Ladefehler', throwError(() => new HttpErrorResponse({ status: 500 }))],
  ])('zeigt %s nichts', async (_, answer) => {
    expect((await render(answer)).textContent).toBe('');
  });
});
