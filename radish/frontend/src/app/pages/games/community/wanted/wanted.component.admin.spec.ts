import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { wantedPost } from '../../../../../testing/wanted';
import { ApiService } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { WantedComponent } from './wanted.component';

describe('WantedComponent fuer Admins', () => {
  let api: Record<
    'listWantedPosts' | 'createWantedPost' | 'updateWantedPost' | 'deleteWantedPost',
    ReturnType<typeof vi.fn>
  >;
  let fixture: ComponentFixture<WantedComponent>;
  let page: HTMLElement;

  async function render(isAdmin = true): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(isAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(WantedComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  const labels = () => Array.from(page.querySelectorAll('button')).map((button) => button.textContent!.trim());
  const titles = () => Array.from(page.querySelectorAll('article h3')).map((title) => title.textContent);
  const button = (label: string) =>
    Array.from(page.querySelectorAll('button')).find((candidate) => candidate.textContent!.trim() === label)!;

  async function click(label: string): Promise<void> {
    button(label).click();
    await fixture.whenStable();
  }

  async function fillIn(title: string, text: string): Promise<void> {
    const values: [string, string][] = [
      ['input[name=title]', title],
      ['textarea', text],
    ];
    for (const [selector, value] of values) {
      const field = page.querySelector<HTMLInputElement>(selector)!;
      field.value = value;
      field.dispatchEvent(new Event('input'));
    }
    await fixture.whenStable();
  }

  beforeEach(() => {
    api = {
      listWantedPosts: vi.fn(() => of([wantedPost(2), wantedPost(1)])),
      createWantedPost: vi.fn(),
      updateWantedPost: vi.fn(),
      deleteWantedPost: vi.fn(),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt die Knoepfe nur Admins, "Neuer Beitrag" ganz unten', async () => {
    await render();

    expect(labels()).toEqual(['Ändern', 'Löschen', 'Ändern', 'Löschen', 'Neuer Beitrag']);
  });

  it('zeigt normalen Benutzern keinen Knopf', async () => {
    await render(false);

    expect(titles()).toEqual(['Titel 2', 'Titel 1']);
    expect(labels()).toEqual([]);
  });

  it('legt einen Beitrag an, zeigt ihn oben und sagt Bescheid', async () => {
    api.createWantedPost.mockReturnValue(of(wantedPost(3)));
    await render();

    await click('Neuer Beitrag');
    expect(button('Speichern').disabled).toBe(true);
    await fillIn('Tester', 'Zeile 1\nZeile 2');
    await click('Speichern');

    expect(api.createWantedPost).toHaveBeenCalledWith({ title: 'Tester', text: 'Zeile 1\nZeile 2' });
    expect(titles()).toEqual(['Titel 3', 'Titel 2', 'Titel 1']);
    expect(page.querySelector('[role=status]')!.textContent).toContain('veröffentlicht');
    expect(page.querySelector('form')).toBeNull();
  });

  it('aendert einen Beitrag an seiner Stelle, ausgehend von seinem Inhalt', async () => {
    api.updateWantedPost.mockReturnValue(of(wantedPost(2, { title: 'Neu' })));
    await render();

    await click('Ändern');
    expect(page.querySelector<HTMLInputElement>('input[name=title]')!.value).toBe('Titel 2');
    expect(page.querySelector('textarea')!.value).toBe('Text 2');
    await fillIn('Neu', 'Text 2');
    await click('Speichern');

    expect(api.updateWantedPost).toHaveBeenCalledWith(2, { title: 'Neu', text: 'Text 2' });
    expect(titles()).toEqual(['Neu', 'Titel 1']);
  });

  it('oeffnet kein zweites Formular und verwirft die Eingabe erst mit "Abbrechen"', async () => {
    await render();

    await click('Ändern');
    expect(button('Ändern').disabled).toBe(true);
    expect(button('Neuer Beitrag').disabled).toBe(true);
    await fillIn('Verworfen', 'Verworfen');
    await click('Abbrechen');

    expect(titles()).toEqual(['Titel 2', 'Titel 1']);
    expect(api.updateWantedPost).not.toHaveBeenCalled();
  });

  it('laesst die Eingabe stehen, wenn das Speichern fehlschlaegt', async () => {
    const error = new HttpErrorResponse({ status: 400, error: { title: ['Zu lang.'] } });
    api.createWantedPost.mockReturnValue(throwError(() => error));
    await render();

    await click('Neuer Beitrag');
    await fillIn('Tester', 'Text');
    await click('Speichern');

    expect(page.querySelector('.error')!.textContent).toBe('Titel: Zu lang.');
    expect(page.querySelector<HTMLInputElement>('input[name=title]')!.value).toBe('Tester');
    expect(button('Speichern').disabled).toBe(false);
  });

  it('loescht erst nach Rueckfrage', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    api.deleteWantedPost.mockReturnValue(of(undefined));
    await render();

    await click('Löschen');
    expect(api.deleteWantedPost).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await click('Löschen');
    expect(confirm).toHaveBeenCalledWith('Beitrag „Titel 2“ wirklich löschen?');
    expect(api.deleteWantedPost).toHaveBeenCalledWith(2);
    expect(titles()).toEqual(['Titel 1']);
  });

  it('meldet einen neuen Beitrag nicht mehr als veroeffentlicht, sobald geloescht wird', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    api.createWantedPost.mockReturnValue(of(wantedPost(3)));
    api.deleteWantedPost.mockReturnValue(of(undefined));
    await render();
    await click('Neuer Beitrag');
    await fillIn('Tester', 'Text');
    await click('Speichern');
    expect(page.querySelector('[role=status]')).not.toBeNull();

    await click('Löschen');

    expect(titles()).toEqual(['Titel 2', 'Titel 1']);
    expect(page.querySelector('[role=status]')).toBeNull();
  });

  it('zeigt am Beitrag, wenn das Loeschen fehlschlaegt', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    const error = new HttpErrorResponse({ status: 404, error: { detail: 'Diesen Beitrag gibt es nicht.' } });
    api.deleteWantedPost.mockReturnValue(throwError(() => error));
    await render();

    await click('Löschen');

    expect(page.querySelector('app-wanted-post .error')!.textContent).toBe('Diesen Beitrag gibt es nicht.');
    expect(titles()).toEqual(['Titel 2', 'Titel 1']);
  });
});
