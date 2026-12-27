import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';

import { buttonIn, fillIn, forumTopic } from '../../../../../testing/forum';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ForumComponent } from './forum.component';

describe('ForumComponent', () => {
  let api: Record<'listForumTopics' | 'createForumTopic', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<ForumComponent>;
  let page: HTMLElement;

  async function render(isForumAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(ForumComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  beforeEach(() => {
    api = {
      listForumTopics: vi.fn(() => of([forumTopic(1, { open_thread_count: 3 })])),
      createForumTopic: vi.fn(() => of(forumTopic(2))),
    };
  });

  it('zeigt je Topic eine Kachel, normalen Benutzern ohne Knopf', async () => {
    await render(false);

    const tile = page.querySelector<HTMLAnchorElement>('.tile')!;
    expect(tile.getAttribute('href')).toBe('/games/community/forum/1');
    expect(tile.textContent).toContain('Topic 1');
    expect(tile.textContent).toContain('Offene Threads: 3');
    expect(page.querySelector('button')).toBeNull();
  });

  it('fuehrt unter den Topics zu den Regeln', async () => {
    await render(false);

    const tile = Array.from(page.querySelectorAll<HTMLAnchorElement>('.tile')).at(-1)!;
    expect(tile.getAttribute('href')).toBe('/games/community/forum/regeln');
    expect(tile.textContent).toContain('Regeln');
  });

  it('zeigt "Neues Topic" direkt unter den Topics, vor den Regeln', async () => {
    await render(true);

    expect(page.querySelector('[aria-label=Topics]')!.nextElementSibling).toBe(buttonIn(page, 'Neues Topic'));
  });

  it('laesst Forum-Admins ein Topic anlegen und laedt die Kacheln neu', async () => {
    await render(true);
    buttonIn(page, 'Neues Topic')!.click();
    await fixture.whenStable();
    fillIn(page, { name: 'Topic 2', description: 'Neu.' });
    await fixture.whenStable();
    api.listForumTopics.mockReturnValue(of([forumTopic(1), forumTopic(2)]));

    buttonIn(page, 'Speichern')!.click();
    await fixture.whenStable();

    expect(api.createForumTopic).toHaveBeenCalledWith({ name: 'Topic 2', description: 'Neu.' });
    expect(page.querySelectorAll('[aria-label=Topics] .tile')).toHaveLength(2);
    expect(page.querySelector('form')).toBeNull();
  });

  it('meldet, wenn das Laden fehlschlaegt', async () => {
    api.listForumTopics.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render(false);

    expect(page.querySelector('.error')!.textContent).toContain('konnten nicht geladen werden');
  });
});
