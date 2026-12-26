import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of, throwError } from 'rxjs';

import { buttonIn, fillIn, forumThread, forumTopic, postPage } from '../../../../../testing/forum';
import { ApiService, ForumThread } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ThreadComponent } from './thread.component';

describe('ThreadComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let harness: RouterTestingHarness;
  let page: HTMLElement;

  async function render(thread: Partial<ForumThread> = {}, isForumAdmin = false, topicId = 1): Promise<void> {
    api['getForumThread'].mockReturnValue(of(forumThread(5, thread)));
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          { path: 'games/community/forum/:topicId/:threadId', component: ThreadComponent },
          { path: '**', children: [] },
        ]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    harness = await RouterTestingHarness.create(`/games/community/forum/${topicId}/5`);
    await harness.fixture.whenStable();
    page = harness.fixture.nativeElement;
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await harness.fixture.whenStable();
  }

  const url = () => TestBed.inject(Router).url;
  const actions = () =>
    Array.from(page.querySelectorAll('article .actions button')).map((button) => button.textContent!.trim());

  beforeEach(() => {
    api = {
      getForumThread: vi.fn(),
      updateForumThread: vi.fn(() => of(forumThread(5, { title: 'Neu', is_author: true }))),
      deleteForumThread: vi.fn(() => of(undefined)),
      deleteForumThreadAsAdmin: vi.fn(() => of(undefined)),
      setForumThreadClosed: vi.fn((_id: number, closed: boolean) => of(forumThread(5, { is_closed: closed }))),
      moveForumThread: vi.fn((_id: number, topicId: number) => of(forumThread(5, { topic_id: topicId }))),
      listForumTopics: vi.fn(() => of([forumTopic(1), forumTopic(2)])),
      listForumPosts: vi.fn(() => of(postPage([]))),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it.each<[string, Partial<ForumThread>, boolean, string[]]>([
    ['Lesern', {}, false, []],
    ['dem Autor', { is_author: true }, false, ['Thread ändern', 'Thread löschen']],
    ['dem Autor, wenn geschlossen', { is_author: true, is_closed: true }, false, []],
    ['Forum-Admins', {}, true, ['Thread schließen', 'Thread löschen', 'Verschieben']],
    ['Forum-Admins, wenn geschlossen', { is_closed: true }, true, ['Thread öffnen', 'Thread löschen', 'Verschieben']],
  ])('zeigt %s nur die erlaubten Knoepfe', async (_who, thread, isForumAdmin, expected) => {
    await render(thread, isForumAdmin);

    expect(actions()).toEqual(expected);
  });

  it('aendert den eigenen Thread', async () => {
    await render({ is_author: true });
    await click('Thread ändern');
    fillIn(page, { title: 'Neu' });
    await harness.fixture.whenStable();

    await click('Speichern');

    expect(api['updateForumThread']).toHaveBeenCalledWith(5, {
      title: 'Neu',
      description: 'Kurz 5',
      content: 'Inhalt 5',
    });
    expect(page.querySelector('h2')!.textContent).toBe('Neu');
  });

  it('schliesst und oeffnet als Forum-Admin; geschlossen gibt es kein "Antworten"', async () => {
    await render({}, true);
    expect(buttonIn(page, 'Antworten')).toBeDefined();

    await click('Thread schließen');
    expect(page.querySelector('.closed')!.textContent).toBe('Geschlossen');
    expect(buttonIn(page, 'Antworten')).toBeUndefined();

    await click('Thread öffnen');
    expect(api['setForumThreadClosed']).toHaveBeenLastCalledWith(5, false);
    expect(page.querySelector('.closed')).toBeNull();
  });

  it('verschiebt in ein anderes Topic und berichtigt die Adresse', async () => {
    await render({}, true);
    const select = page.querySelector('select')!;
    expect(Array.from(select.options).map((option) => option.text)).toEqual(['Topic wählen', 'Topic 2']);
    expect(buttonIn(page, 'Verschieben')!.disabled).toBe(true);

    select.selectedIndex = 1;
    select.dispatchEvent(new Event('change'));
    await harness.fixture.whenStable();
    await click('Verschieben');

    expect(api['moveForumThread']).toHaveBeenCalledWith(5, 2);
    expect(url()).toBe('/games/community/forum/2/5');
  });

  it('berichtigt die Adresse eines Threads, der inzwischen woanders steht', async () => {
    await render({ topic_id: 2 });

    expect(url()).toBe('/games/community/forum/2/5');
    expect(page.querySelector('h2')!.textContent).toBe('Thread 5');
  });

  it.each([
    [false, 'deleteForumThread'],
    [true, 'deleteForumThreadAsAdmin'],
  ])('loescht den eigenen Thread nach Rueckfrage, als Forum-Admin (%s) ueber %s', async (isForumAdmin, method) => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await render({ is_author: true }, isForumAdmin);
    await click('Thread löschen');
    expect(api[method]).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await click('Thread löschen');

    expect(api[method]).toHaveBeenCalledWith(5);
    expect(url()).toBe('/games/community/forum/1');
  });

  it('laesst den Thread stehen, wenn eine Aktion fehlschlaegt', async () => {
    api['setForumThreadClosed'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render({}, true);

    await click('Thread schließen');

    expect(page.querySelector('.error')!.textContent).toContain('nicht geschlossen');
    expect(buttonIn(page, 'Thread schließen')!.disabled).toBe(false);
  });
});
