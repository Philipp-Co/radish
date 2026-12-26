import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of, throwError } from 'rxjs';
import type { MockInstance } from 'vitest';

import { buttonIn, fillIn, forumThread, forumTopic, threadPage } from '../../../../../testing/forum';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { TopicComponent } from './topic.component';

describe('TopicComponent', () => {
  let api: Record<
    'getForumTopic' | 'updateForumTopic' | 'deleteForumTopic' | 'listForumThreads' | 'createForumThread',
    ReturnType<typeof vi.fn>
  >;
  let harness: RouterTestingHarness;
  let page: HTMLElement;
  let navigate: MockInstance<Router['navigate']>;

  async function render(isForumAdmin = false): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([{ path: 'games/community/forum/:topicId', component: TopicComponent }]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    harness = await RouterTestingHarness.create('/games/community/forum/1');
    await harness.fixture.whenStable();
    page = harness.fixture.nativeElement;
    navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await harness.fixture.whenStable();
  }

  const titles = () => Array.from(page.querySelectorAll('.entry-title')).map((title) => title.textContent!.trim());

  beforeEach(() => {
    Element.prototype.scrollIntoView = vi.fn();
    api = {
      getForumTopic: vi.fn(() => of(forumTopic(1))),
      updateForumTopic: vi.fn(() => of(forumTopic(1, { name: 'Umbenannt' }))),
      deleteForumTopic: vi.fn(() => of(undefined)),
      listForumThreads: vi.fn((_topic: number, closed: boolean, number: number) =>
        of(threadPage([forumThread(closed ? 9 : 5)], number, 21)),
      ),
      createForumThread: vi.fn(() => of(forumThread(6))),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt Beschreibung und offene Threads, geschlossene erst auf Wunsch', async () => {
    await render();

    expect(page.textContent).toContain('Worum es in 1 geht.');
    expect(titles()).toEqual(['Thread 5']);
    expect(page.querySelector('.entry-title')!.getAttribute('href')).toBe('/games/community/forum/1/5');

    await click('Geschlossene');

    expect(titles()).toEqual(['Thread 9']);
    expect(api.listForumThreads).toHaveBeenLastCalledWith(1, true, 1);
    expect(buttonIn(page, 'Geschlossene')!.getAttribute('aria-pressed')).toBe('true');
  });

  it('blaettert, ausser solange ein Formular offen ist', async () => {
    await render();

    await click('Weiter →');
    expect(api.listForumThreads).toHaveBeenLastCalledWith(1, false, 2);

    await click('Neuen Thread erstellen');
    expect(buttonIn(page, '← Zurück')!.disabled).toBe(true);
  });

  it('legt einen Thread an und oeffnet ihn', async () => {
    await render();
    await click('Neuen Thread erstellen');
    fillIn(page, { title: 'T', description: 'D', content: 'C' });
    await harness.fixture.whenStable();

    await click('Speichern');

    expect(api.createForumThread).toHaveBeenCalledWith(1, { title: 'T', description: 'D', content: 'C' });
    expect(navigate).toHaveBeenCalledWith(['/games/community/forum', 1, 6]);
  });

  it('zeigt normalen Benutzern keine Knoepfe fuer das Topic', async () => {
    await render();

    expect(buttonIn(page, 'Topic ändern')).toBeUndefined();
    expect(buttonIn(page, 'Topic löschen')).toBeUndefined();
  });

  it('laesst Forum-Admins das Topic aendern', async () => {
    await render(true);
    await click('Topic ändern');
    fillIn(page, { name: 'Umbenannt' });
    await harness.fixture.whenStable();

    await click('Speichern');

    expect(api.updateForumTopic).toHaveBeenCalledWith(1, { name: 'Umbenannt', description: 'Worum es in 1 geht.' });
    expect(page.querySelector('h2')!.textContent).toBe('Umbenannt');
  });

  it('loescht das Topic nur nach Rueckfrage', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await render(true);

    await click('Topic löschen');
    expect(confirm.mock.calls[0][0]).toContain('mit allen Threads und Posts');
    expect(api.deleteForumTopic).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await click('Topic löschen');
    expect(api.deleteForumTopic).toHaveBeenCalledWith(1);
    expect(navigate).toHaveBeenCalledWith(['/games/community/forum']);
  });

  it('meldet ein unbekanntes Topic', async () => {
    const error = { detail: 'Dieses Topic gibt es nicht.' };
    api.getForumTopic.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 404, error })));
    await render();

    expect(page.querySelector('.error')!.textContent).toBe('Dieses Topic gibt es nicht.');
    expect(api.listForumThreads).not.toHaveBeenCalled();
  });
});
