import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { buttonIn, fillIn, forumRule } from '../../../../../testing/forum';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { RulesComponent } from './rules.component';

describe('RulesComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<RulesComponent>;
  let page: HTMLElement;

  async function render(isForumAdmin = false): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isForumAdmin: signal(isForumAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(RulesComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await fixture.whenStable();
  }

  async function type(values: Record<string, string>): Promise<void> {
    fillIn(page, values);
    await fixture.whenStable();
  }

  const valueOf = (name: string) => page.querySelector<HTMLInputElement>(`[name=${name}]`)!.value;
  const headings = () => Array.from(page.querySelectorAll('article h3')).map((heading) => heading.textContent);

  beforeEach(() => {
    api = {
      listForumRules: vi.fn(() => of([forumRule(1), forumRule(4)])),
      createForumRule: vi.fn(() => of(forumRule(5))),
      updateForumRule: vi.fn(() => of(forumRule(2))),
      deleteForumRule: vi.fn(() => of(undefined)),
      listForumConsequences: vi.fn(() => of([])),
      createForumConsequence: vi.fn(() => of(forumRule(1))),
      updateForumConsequence: vi.fn(() => of(forumRule(1))),
      deleteForumConsequence: vi.fn(() => of(undefined)),
      getForumRulesIntro: vi.fn(() => of({ content: '' })),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt die Regeln mit ihrer Nummer, normalen Benutzern ohne Knoepfe', async () => {
    await render();

    expect(headings()).toEqual(['1. Regel-Name 1', '4. Regel-Name 4']);
    expect(page.querySelector('article')!.textContent).toContain('Was 1 heisst.');
    expect(page.querySelector('button')).toBeNull();
  });

  it('sagt, wenn es noch keine Regeln gibt', async () => {
    api['listForumRules'].mockReturnValue(of([]));
    await render();

    expect(page.textContent).toContain('Noch keine Regeln.');
  });

  it('meldet, wenn das Laden fehlschlaegt', async () => {
    api['listForumRules'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render();

    expect(page.querySelector('.error')!.textContent).toContain('konnten nicht geladen werden');
  });

  it('legt eine Regel mit der vorgeschlagenen Nummer an und laedt die Liste neu', async () => {
    await render(true);
    await click('Neue Regel');
    expect(valueOf('number')).toBe('5');
    await type({ name: 'Neu', description: 'Text' });
    api['listForumRules'].mockReturnValue(of([forumRule(1), forumRule(4), forumRule(5)]));

    await click('Speichern');

    expect(api['createForumRule']).toHaveBeenCalledWith({ number: 5, name: 'Neu', description: 'Text' });
    expect(headings()).toHaveLength(3);
    expect(page.querySelector('form')).toBeNull();
  });

  it('aendert eine Regel samt Nummer, aber nur mit einer gueltigen', async () => {
    await render(true);
    await click('Ändern');
    expect([valueOf('number'), valueOf('name')]).toEqual(['1', 'Regel-Name 1']);
    await type({ number: '0' });
    expect(buttonIn(page, 'Speichern')!.disabled).toBe(true);

    await type({ number: '2' });
    await click('Speichern');

    expect(api['updateForumRule']).toHaveBeenCalledWith(101, {
      number: 2,
      name: 'Regel-Name 1',
      description: 'Was 1 heisst.',
    });
    expect(page.querySelector('form')).toBeNull();
  });

  it('nennt eine vergebene Nummer und laesst die Eingaben stehen', async () => {
    const taken = new HttpErrorResponse({ status: 409, error: { number: ['Vergeben.'] } });
    api['updateForumRule'].mockReturnValue(throwError(() => taken));
    await render(true);
    await click('Ändern');
    await type({ number: '4' });

    await click('Speichern');

    expect(page.querySelector('.error')!.textContent).toBe('Nummer: Vergeben.');
    expect([valueOf('number'), valueOf('name')]).toEqual(['4', 'Regel-Name 1']);
  });

  it('loescht nur nach Rueckfrage und laedt die Liste neu', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await render(true);
    await click('Löschen');
    expect(api['deleteForumRule']).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    api['listForumRules'].mockReturnValue(of([forumRule(4)]));
    await click('Löschen');

    expect(confirm).toHaveBeenLastCalledWith('Regel 1 „Regel-Name 1“ wirklich löschen?');
    expect(api['deleteForumRule']).toHaveBeenCalledWith(101);
    expect(headings()).toEqual(['4. Regel-Name 4']);
  });

  it('meldet an der Regel, wenn das Loeschen fehlschlaegt', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    api['deleteForumRule'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render(true);

    await click('Löschen');

    expect(page.querySelector('article .error')!.textContent).toContain('konnte nicht gelöscht werden');
    expect(buttonIn(page, 'Löschen')!.disabled).toBe(false);
  });

  it('beginnt mit dem freien Text, noch vor der Ueberschrift der Regeln', async () => {
    api['getForumRulesIntro'].mockReturnValue(of({ content: 'Bitte lesen.' }));
    await render();

    expect(page.firstElementChild!.textContent).toContain('Bitte lesen.');
    expect(page.firstElementChild!.nextElementSibling!.textContent).toBe('Regeln');
  });

  it('zeigt die Konsequenzen als eigene Liste unter den Regeln', async () => {
    api['listForumConsequences'].mockReturnValue(of([forumRule(1, { name: 'Verwarnung' })]));
    await render();

    expect(Array.from(page.querySelectorAll('h2')).map((heading) => heading.textContent)).toEqual([
      'Regeln',
      'Konsequenzen',
    ]);
    const lists = Array.from(page.querySelectorAll('app-numbered-entries'));
    expect(lists.map((list) => list.querySelectorAll('article').length)).toEqual([2, 1]);
    expect(lists[1].textContent).toContain('1. Verwarnung');
  });

  it('pflegt die Konsequenzen, ohne die Regeln anzufassen', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    api['listForumRules'].mockReturnValue(of([]));
    await render(true);
    expect(page.textContent).toContain('Noch keine Konsequenzen.');

    await click('Neue Konsequenz');
    await type({ name: 'Verwarnung', description: 'Beim ersten Mal.' });
    api['listForumConsequences'].mockReturnValue(of([forumRule(1, { name: 'Verwarnung' })]));
    await click('Speichern');
    await click('Ändern');
    await type({ number: '3' });
    await click('Speichern');
    await click('Löschen');

    const input = { number: 1, name: 'Verwarnung', description: 'Beim ersten Mal.' };
    expect(api['createForumConsequence']).toHaveBeenCalledWith(input);
    expect(api['updateForumConsequence']).toHaveBeenCalledWith(101, {
      number: 3,
      name: 'Verwarnung',
      description: 'Was 1 heisst.',
    });
    expect(confirm).toHaveBeenCalledWith('Konsequenz 1 „Verwarnung“ wirklich löschen?');
    expect(api['deleteForumConsequence']).toHaveBeenCalledWith(101);
    expect(api['listForumRules']).toHaveBeenCalledTimes(1);
  });
});
