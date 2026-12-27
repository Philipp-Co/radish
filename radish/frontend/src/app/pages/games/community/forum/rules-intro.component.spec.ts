import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { buttonIn, fillIn } from '../../../../../testing/forum';
import { ApiService, ForumRulesIntro } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { RulesIntroComponent } from './rules-intro.component';

describe('RulesIntroComponent', () => {
  let api: Record<'getForumRulesIntro' | 'updateForumRulesIntro', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<RulesIntroComponent>;
  let page: HTMLElement;

  async function render(isForumAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(RulesIntroComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await fixture.whenStable();
  }

  async function save(content: string): Promise<void> {
    fillIn(page, { content });
    await fixture.whenStable();
    await click('Speichern');
  }

  beforeEach(() => {
    api = {
      getForumRulesIntro: vi.fn(() => of({ content: 'Bitte lesen.' })),
      updateForumRulesIntro: vi.fn((input: ForumRulesIntro) => of(input)),
    };
  });

  it('zeigt normalen Benutzern den Text ohne Knopf', async () => {
    await render(false);

    expect(page.querySelector('.card')!.textContent).toContain('Bitte lesen.');
    expect(page.querySelector('button')).toBeNull();
  });

  it('zeigt normalen Benutzern ohne Text nichts', async () => {
    api.getForumRulesIntro.mockReturnValue(of({ content: '' }));
    await render(false);

    expect(page.children).toHaveLength(0);
  });

  it('laesst Forum-Admins den Text hinzufuegen, aendern und leeren', async () => {
    api.getForumRulesIntro.mockReturnValue(of({ content: '' }));
    await render(true);

    await click('Text hinzufügen');
    await save('Willkommen.');
    expect(page.querySelector('.card')!.textContent).toContain('Willkommen.');

    await click('Text ändern');
    expect(page.querySelector('textarea')!.value).toBe('Willkommen.');
    await save('');

    expect(api.updateForumRulesIntro).toHaveBeenLastCalledWith({ content: '' });
    expect(page.querySelector('.card')).toBeNull();
    expect(buttonIn(page, 'Text hinzufügen')).toBeDefined();
  });

  it('meldet, wenn das Laden fehlschlaegt, und bietet dann kein Aendern an', async () => {
    api.getForumRulesIntro.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render(true);

    expect(page.querySelector('.error')!.textContent).toContain('konnte nicht geladen werden');
    expect(page.querySelector('button')).toBeNull();
  });
});
