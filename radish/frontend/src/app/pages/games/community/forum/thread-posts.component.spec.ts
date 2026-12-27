import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { buttonIn, fillIn, forumPost, postPage } from '../../../../../testing/forum';
import { ApiService, ForumPostPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ThreadPostsComponent } from './thread-posts.component';

describe('ThreadPostsComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<ThreadPostsComponent>;
  let page: HTMLElement;

  async function render(posts: ForumPostPage, isForumAdmin = false, isOpen = true): Promise<void> {
    api['listForumPosts'].mockReturnValue(of(posts));
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(ThreadPostsComponent);
    fixture.componentRef.setInput('threadId', 5);
    fixture.componentRef.setInput('isOpen', isOpen);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await fixture.whenStable();
  }

  const labels = () => Array.from(page.querySelectorAll('article button')).map((button) => button.textContent!.trim());

  beforeEach(() => {
    Element.prototype.scrollIntoView = vi.fn();
    api = {
      listForumPosts: vi.fn(),
      createForumPost: vi.fn(() => of(forumPost(41))),
      updateForumPost: vi.fn(() => of(forumPost(1))),
      deleteForumPost: vi.fn(() => of(undefined)),
      deleteForumPostAsAdmin: vi.fn(() => of(undefined)),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('blaettert seitenweise', async () => {
    await render(postPage([forumPost(1)], 1, 21));
    expect(page.textContent).toContain('Seite 1 von 2');

    await click('Weiter →');

    expect(api['listForumPosts']).toHaveBeenLastCalledWith(5, 2);
  });

  it('zeigt nach dem Antworten die letzte Seite, auch wenn sie erst dadurch entsteht', async () => {
    await render(postPage([forumPost(1)], 1, 40));
    await click('Antworten');
    fillIn(page, { content: 'Ja.' });
    await fixture.whenStable();

    await click('Speichern');

    expect(api['createForumPost']).toHaveBeenCalledWith(5, { content: 'Ja.' });
    expect(api['listForumPosts']).toHaveBeenLastCalledWith(5, 3);
    expect(page.querySelector('form')).toBeNull();
  });

  it.each<[string, boolean, boolean, boolean, string[]]>([
    ['fremde Posts', false, false, true, []],
    ['eigene Posts', true, false, true, ['Ändern', 'Löschen']],
    ['eigene Posts in geschlossenen Threads', true, false, false, []],
    ['Posts in geschlossenen Threads fuer Forum-Admins', true, true, false, ['Löschen']],
    ['fremde Posts fuer Forum-Admins', false, true, true, ['Löschen']],
  ])('zeigt an %s nur die erlaubten Knoepfe', async (_what, is_author, isForumAdmin, isOpen, expected) => {
    await render(postPage([forumPost(1, { is_author })]), isForumAdmin, isOpen);

    expect(labels()).toEqual(expected);
  });

  it('aendert den eigenen Post und bleibt auf seiner Seite', async () => {
    await render(postPage([forumPost(1, { is_author: true })], 2, 21));
    await click('Ändern');
    fillIn(page, { content: 'Doch.' });
    await fixture.whenStable();

    await click('Speichern');

    expect(api['updateForumPost']).toHaveBeenCalledWith(1, { content: 'Doch.' });
    expect(api['listForumPosts']).toHaveBeenLastCalledWith(5, 2);
  });

  it.each([
    [false, 'deleteForumPost'],
    [true, 'deleteForumPostAsAdmin'],
  ])('loescht den eigenen Post nach Rueckfrage, als Forum-Admin (%s) ueber %s', async (isForumAdmin, method) => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await render(postPage([forumPost(1, { is_author: true })]), isForumAdmin);
    await click('Löschen');
    expect(api[method]).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await click('Löschen');

    expect(api[method]).toHaveBeenCalledWith(1);
    expect(api['listForumPosts']).toHaveBeenCalledTimes(2);
  });

  it('meldet am Post, wenn das Loeschen fehlschlaegt', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    api['deleteForumPost'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render(postPage([forumPost(1, { is_author: true })]));

    await click('Löschen');

    expect(page.querySelector('article .error')!.textContent).toContain('nicht gelöscht');
  });

  it('sperrt die Seite, solange ein Bild hochlaedt, und laedt sie danach neu', async () => {
    const uploading = new Subject<{ id: string }>();
    api['uploadForumAttachment'] = vi.fn(() => uploading);
    await render(postPage([forumPost(1, { is_author: true })], 1, 21));
    const input = page.querySelector<HTMLInputElement>('app-post-attachments input')!;
    const file = new File(['png'], 'a.png', { type: 'image/png' });
    Object.defineProperty(input, 'files', { value: [file] });

    input.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(buttonIn(page, 'Ändern')!.disabled).toBe(true);
    expect(buttonIn(page, 'Antworten')!.disabled).toBe(true);

    uploading.complete();
    await fixture.whenStable();
    expect(buttonIn(page, 'Antworten')!.disabled).toBe(false);
    expect(api['listForumPosts']).toHaveBeenCalledTimes(2);
  });

  it('schliesst ein offenes Formular, wenn der Thread geschlossen wird', async () => {
    await render(postPage([]));
    await click('Antworten');

    fixture.componentRef.setInput('isOpen', false);
    await fixture.whenStable();

    expect(page.querySelector('form')).toBeNull();
    expect(page.textContent).toContain('Der Thread ist geschlossen');
  });
});
