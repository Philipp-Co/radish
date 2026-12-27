import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { buttonIn, forumPost } from '../../../../../testing/forum';
import { ApiService } from '../../../../core/api.service';
import { PostAttachmentsComponent } from './post-attachments.component';

describe('PostAttachmentsComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<PostAttachmentsComponent>;
  let page: HTMLElement;
  let events: string[];
  let scrollIntoView: (element: Element) => void;

  async function render(attachments: string[], canEdit = true): Promise<void> {
    TestBed.configureTestingModule({
      imports: [PostAttachmentsComponent],
      providers: [{ provide: ApiService, useValue: api }],
    });
    await TestBed.compileComponents();
    fixture = TestBed.createComponent(PostAttachmentsComponent);
    fixture.componentRef.setInput('post', forumPost(3, { attachments }));
    fixture.componentRef.setInput('canEdit', canEdit);
    fixture.componentInstance.busyChange.subscribe((busy) => events.push(busy ? 'busy' : 'free'));
    fixture.componentInstance.changed.subscribe(() => events.push('changed'));
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  async function choose(...files: File[]): Promise<void> {
    const input = page.querySelector<HTMLInputElement>('input[type=file]')!;
    Object.defineProperty(input, 'files', { value: files, configurable: true });
    input.dispatchEvent(new Event('change'));
    await fixture.whenStable();
  }

  const png = (name: string) => new File(['png'], name, { type: 'image/png' });

  beforeEach(() => {
    events = [];
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(report: (entries: { target: Element; isIntersecting: boolean }[]) => void) {
          scrollIntoView = (target) => report([{ target, isIntersecting: true }]);
        }
        observe = vi.fn();
        unobserve = vi.fn();
        disconnect = vi.fn();
      },
    );
    api = {
      forumAttachmentBlob: vi.fn(() => new Subject()),
      uploadForumAttachment: vi.fn(() => of({ id: 'neu' })),
      deleteForumAttachment: vi.fn(() => of(null)),
    };
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('laedt ein Bild erst, wenn es in Sicht kommt', async () => {
    await render(['a1', 'a2']);
    expect(api['forumAttachmentBlob']).not.toHaveBeenCalled();

    scrollIntoView(page.querySelectorAll('.placeholder')[1]);

    await vi.waitFor(() => expect(api['forumAttachmentBlob'].mock.calls).toEqual([['a2']]));
  });

  it('laedt mehrere Dateien nacheinander hoch und sperrt so lange', async () => {
    const first = new Subject<{ id: string }>();
    api['uploadForumAttachment'].mockReturnValueOnce(first);
    await render([]);

    await choose(png('a.png'), png('b.png'));
    expect(api['uploadForumAttachment']).toHaveBeenCalledTimes(1);
    expect(page.querySelector('[role=status]')!.textContent).toBe('Bild 1 von 2 wird hochgeladen...');
    expect(events).toEqual(['busy']);

    first.next({ id: 'a1' });
    first.complete();
    await fixture.whenStable();
    expect(api['uploadForumAttachment'].mock.calls.map(([id, file]) => [id, file.name])).toEqual([
      [3, 'a.png'],
      [3, 'b.png'],
    ]);
    expect(events).toEqual(['busy', 'free', 'changed']);
    expect(page.querySelector('[role=status]')!.textContent).toBe('');
  });

  it('hoert beim ersten Fehler auf, nennt die Datei und laesst trotzdem neu laden', async () => {
    const error = { detail: 'Zu viele Bilder hochgeladen.' };
    api['uploadForumAttachment'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 429, error })));
    await render([]);

    await choose(png('a.png'), png('b.png'));

    expect(api['uploadForumAttachment']).toHaveBeenCalledTimes(1);
    expect(page.querySelector('.error')!.textContent).toBe('„a.png“: Zu viele Bilder hochgeladen.');
    expect(events).toEqual(['busy', 'free', 'changed']);
  });

  it('schickt nichts ab, wenn eine Datei nicht passt', async () => {
    await render(['a1', 'a2', 'a3', 'a4']);

    await choose(png('a.png'), png('b.png'));

    expect(page.querySelector('.error')!.textContent).toContain('noch frei: 1');
    expect(api['uploadForumAttachment']).not.toHaveBeenCalled();
    expect(events).toEqual([]);
  });

  it('entfernt ein Bild erst nach Rueckfrage', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await render(['a1']);
    buttonIn(page, 'Entfernen')!.click();
    expect(api['deleteForumAttachment']).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    buttonIn(page, 'Entfernen')!.click();

    expect(api['deleteForumAttachment']).toHaveBeenCalledWith('a1');
    expect(events).toEqual(['busy', 'free', 'changed']);
  });

  it.each<[string, string[], boolean, boolean, boolean]>([
    ['fremden Post', ['a1'], false, false, false],
    ['eigenen Post', ['a1'], true, true, true],
    ['eigenen Post mit fuenf Bildern', ['a1', 'a2', 'a3', 'a4', 'a5'], true, false, true],
  ])('bietet am %s nur an, was geht', async (_what, attachments, canEdit, canAdd, canRemove) => {
    await render(attachments, canEdit);

    expect(page.querySelector('input[type=file]') !== null).toBe(canAdd);
    expect(buttonIn(page, 'Entfernen') !== undefined).toBe(canRemove);
  });
});
