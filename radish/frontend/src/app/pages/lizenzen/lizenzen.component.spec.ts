import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { license } from '../../../testing/licenses';
import { ApiService, License } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { LizenzenComponent } from './lizenzen.component';

describe('LizenzenComponent', () => {
  let api: Record<'listLicenses' | 'addLicense' | 'removeLicense', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<LizenzenComponent>;
  let page: HTMLElement;

  async function render(isAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(isAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(LizenzenComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  const names = () => Array.from(page.querySelectorAll('.entry-title')).map((title) => title.textContent);
  const input = (label: string) =>
    Array.from(page.querySelectorAll('label'))
      .find((candidate) => candidate.textContent!.trim() === label)!
      .querySelector('input')!;
  const addButton = () => page.querySelector<HTMLButtonElement>('app-new-license button')!;

  async function click(button: HTMLButtonElement): Promise<void> {
    button.click();
    await fixture.whenStable();
  }

  async function fillInNewLicense(): Promise<void> {
    const values = {
      Name: 'RxJS',
      Verwendung: 'Frontend',
      Lizenz: 'MIT',
      'Adresse des Lizenztexts': 'https://example.com/3',
    };
    for (const [label, value] of Object.entries(values)) {
      input(label).value = value;
      input(label).dispatchEvent(new Event('input'));
      await fixture.whenStable();
    }
  }

  beforeEach(() => {
    api = {
      listLicenses: vi.fn(() => of([license(1, 'Exo 2'), license(2, 'Angular')])),
      addLicense: vi.fn(),
      removeLicense: vi.fn(),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt Besuchern je Eintrag Name, Lizenz und Link zum Lizenztext und keinen Knopf', async () => {
    await render(false);

    expect(names()).toEqual(['Exo 2', 'Angular']);
    expect(page.querySelector('.entry-meta')!.textContent).toBe('MIT · Frontend');
    expect(page.querySelector('.entry a')!.getAttribute('href')).toBe('https://example.com/1');
    expect(page.querySelectorAll('input, button').length).toBe(0);
  });

  it('sagt bei leerer Liste und nach einem Ladefehler Bescheid', async () => {
    api.listLicenses.mockReturnValueOnce(of([]));
    await render(false);
    expect(page.textContent).toContain('Noch keine Lizenzen eingetragen.');

    TestBed.resetTestingModule();
    api.listLicenses.mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 500 })));
    await render(false);
    expect(page.querySelector('.error')!.textContent).toBe('Lizenzen konnten nicht geladen werden.');
  });

  it('haengt eine neue Lizenz an und leert die Felder', async () => {
    api.addLicense.mockReturnValue(of(license(3, 'RxJS')));
    await render(true);
    expect(addButton().disabled).toBe(true);
    await fillInNewLicense();

    await click(addButton());

    expect(api.addLicense.mock.calls).toEqual([
      [{ name: 'RxJS', usage: 'Frontend', license: 'MIT', license_url: 'https://example.com/3' }],
    ]);
    expect(names()).toEqual(['Exo 2', 'Angular', 'RxJS']);
    expect(input('Name').value).toBe('');
  });

  it('nennt beim Hinzufuegen das fehlerhafte Feld und behaelt die Eingabe', async () => {
    const error = new HttpErrorResponse({ status: 400, error: { license_url: ['Ungültig.'] } });
    api.addLicense.mockReturnValue(throwError(() => error));
    await render(true);
    await fillInNewLicense();

    await click(addButton());

    expect(page.querySelector('.error')!.textContent).toBe('Adresse des Lizenztexts: Ungültig.');
    expect(input('Name').value).toBe('RxJS');
    expect(names()).toEqual(['Exo 2', 'Angular']);
  });

  it('entfernt eine Lizenz erst nach der Rueckfrage', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValue(true);
    api.removeLicense
      .mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 500 })))
      .mockReturnValueOnce(of(undefined));
    await render(true);
    const removeFirst = () => click(page.querySelector<HTMLButtonElement>('.entry button')!);

    await removeFirst();
    expect(api.removeLicense).not.toHaveBeenCalled();

    await removeFirst();
    expect(page.querySelector('.error')!.textContent).toBe('Lizenz konnte nicht entfernt werden.');
    expect(names()).toEqual(['Exo 2', 'Angular']);

    await removeFirst();
    expect(names()).toEqual(['Angular']);
    expect(page.querySelector('.error')).toBeNull();
    expect(api.removeLicense.mock.calls).toEqual([[1], [1]]);
    expect(confirm).toHaveBeenCalledWith('Lizenz „Exo 2“ wirklich entfernen?');
  });

  it('sperrt Felder und Knopf, solange eine Lizenz hinzugefuegt wird', async () => {
    const answer = new Subject<License>();
    api.addLicense.mockReturnValue(answer);
    await render(true);
    await fillInNewLicense();

    await click(addButton());
    page.querySelector('app-new-license form')!.dispatchEvent(new Event('submit'));

    const locked = () => Array.from(page.querySelectorAll('input')).map((field) => field.readOnly);
    expect(api.addLicense).toHaveBeenCalledTimes(1);
    expect(addButton().disabled).toBe(true);
    expect(locked()).toEqual([true, true, true, true]);

    answer.next(license(3, 'RxJS'));
    await fixture.whenStable();

    expect(locked()).toEqual([false, false, false, false]);
  });

  it('sperrt alle Knoepfe zum Entfernen, solange eine Lizenz entfernt wird', async () => {
    const answer = new Subject<void>();
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    api.removeLicense.mockReturnValue(answer);
    await render(true);
    const locked = () =>
      Array.from(page.querySelectorAll<HTMLButtonElement>('.entry button')).map((button) => button.disabled);

    await click(page.querySelector<HTMLButtonElement>('.entry button')!);
    expect(locked()).toEqual([true, true]);

    answer.next();
    await fixture.whenStable();
    expect(locked()).toEqual([false]);
  });
});
