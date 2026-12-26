import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';

import { forumThread } from '../../../../testing/forum';
import { ApiService, ForumThread } from '../../../core/api.service';
import { NewestThreadsComponent } from './newest-threads.component';

describe('NewestThreadsComponent', () => {
  async function render(answer: Observable<ForumThread[]>): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: { listNewestForumThreads: () => answer } },
      ],
    });
    const fixture = TestBed.createComponent(NewestThreadsComponent);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  it('zeigt je Thread eine Kachel mit Ueberschrift und gekuerztem Inhalt, die zum Thread fuehrt', async () => {
    const section = await render(of([forumThread(9, { topic_id: 2, content: 'x'.repeat(200) }), forumThread(5)]));

    const tiles = Array.from(section.querySelectorAll('a'));
    expect(tiles.map((tile) => tile.getAttribute('href'))).toEqual([
      '/games/community/forum/2/9',
      '/games/community/forum/1/5',
    ]);
    expect(tiles.map((tile) => tile.querySelector('strong')!.textContent)).toEqual(['Thread 9', 'Thread 5']);
    expect(tiles.map((tile) => tile.querySelector('span')!.textContent)).toEqual([
      `${'x'.repeat(128)}...`,
      'Inhalt 5',
    ]);
  });

  it.each([
    ['ohne Threads', of([])],
    ['bei einem Ladefehler', throwError(() => new HttpErrorResponse({ status: 500 }))],
  ])('zeigt %s nichts', async (_, answer) => {
    expect((await render(answer)).textContent).toBe('');
  });
});
