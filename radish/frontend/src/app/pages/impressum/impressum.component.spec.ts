import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { impressum } from '../../../testing/impressum';
import { ApiService, Impressum } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { ImpressumComponent } from './impressum.component';

describe('ImpressumComponent', () => {
  let api: Record<'getImpressum' | 'updateImpressum', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<ImpressumComponent>;
  let page: HTMLElement;

  async function render(isAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(isAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(ImpressumComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  const vatLabel = 'Umsatzsteuer-Identifikationsnummer gemäß § 27a UStG';
  const tile = (heading: string) =>
    Array.from(page.querySelectorAll('article')).find((card) => card.querySelector('h2')!.textContent === heading)!;
  const values = (heading: string) =>
    Array.from(tile(heading).querySelectorAll('.value')).map((line) => line.textContent!.trim().replace(/\s+/g, ' '));
  const input = (heading: string, label: string) =>
    Array.from(tile(heading).querySelectorAll('label'))
      .find((candidate) => candidate.textContent!.trim() === label)!
      .querySelector('input')!;
  const saveButton = (heading: string) => tile(heading).querySelector('button')!;

  async function fillIn(heading: string, label: string, value: string): Promise<void> {
    input(heading, label).value = value;
    input(heading, label).dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  async function save(heading: string): Promise<void> {
    saveButton(heading).click();
    await fixture.whenStable();
  }

  beforeEach(() => {
    api = {
      getImpressum: vi.fn(() => of(impressum({ name: 'Erika Beispiel', phone: '0123', email: 'a@example.com' }))),
      updateImpressum: vi.fn(),
    };
  });

  it('zeigt Besuchern in jeder Kachel die geladenen Werte und kein Eingabefeld', async () => {
    await render(false);

    expect(Array.from(page.querySelectorAll('h2')).map((heading) => heading.textContent)).toEqual([
      'Angaben gemäß § 5 DDG',
      'Vertreten durch',
      'Kontakt',
      'Registereintrag',
      'Umsatzsteuer-ID',
      'Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV',
    ]);
    expect(values('Angaben gemäß § 5 DDG')).toEqual(['Erika Beispiel', '', '']);
    expect(values('Kontakt')).toEqual(['Telefon: 0123', 'E-Mail: a@example.com']);
    expect(values('Registereintrag')).toEqual(['Registergericht:', 'Registernummer:']);
    expect(page.querySelector('a')!.getAttribute('href')).toBe('mailto:a@example.com');
    expect(page.querySelectorAll('input, button').length).toBe(0);
  });

  it('meldet, dass die Seite laedt und dass das Laden fehlschlug', async () => {
    const answer = new Subject<Impressum>();
    api.getImpressum.mockReturnValue(answer);
    await render(false);
    expect(page.textContent).toContain('Lade...');

    answer.error(new HttpErrorResponse({ status: 500 }));
    await fixture.whenStable();

    expect(page.querySelector('.error')!.textContent).toBe('Impressum konnte nicht geladen werden.');
    expect(page.querySelectorAll('article').length).toBe(0);
  });

  it('speichert nur die Werte der eigenen Kachel und laesst Eingaben in anderen stehen', async () => {
    api.updateImpressum.mockReturnValue(of(impressum({ name: 'Erika Beispiel', phone: '0456', email: '' })));
    await render(true);
    expect(saveButton('Kontakt').disabled).toBe(true);
    await fillIn('Umsatzsteuer-ID', vatLabel, 'DE1');
    await fillIn('Kontakt', 'Telefon', ' 0456 ');
    await fillIn('Kontakt', 'E-Mail', '');

    await save('Kontakt');

    expect(api.updateImpressum.mock.calls).toEqual([[{ phone: ' 0456 ', email: '' }]]);
    expect(input('Kontakt', 'Telefon').value).toBe('0456');
    expect(tile('Kontakt').querySelector('[role="status"]')!.textContent).toBe('Gespeichert.');
    expect(saveButton('Kontakt').disabled).toBe(true);
    expect(input('Umsatzsteuer-ID', vatLabel).value).toBe('DE1');
    expect(saveButton('Umsatzsteuer-ID').disabled).toBe(false);
    expect(page.querySelectorAll('[role="status"]').length).toBe(1);
  });

  it('nennt nach einem Fehler das Feld und behaelt die Eingabe', async () => {
    const error = new HttpErrorResponse({ status: 400, error: { email: ['Ungültig.'] } });
    api.updateImpressum.mockReturnValue(throwError(() => error));
    await render(true);
    await fillIn('Kontakt', 'E-Mail', 'falsch');

    await save('Kontakt');

    expect(tile('Kontakt').querySelector('.error')!.textContent).toBe('E-Mail: Ungültig.');
    expect(input('Kontakt', 'E-Mail').value).toBe('falsch');
    expect(saveButton('Kontakt').disabled).toBe(false);
  });

  it('sperrt Felder und Knopf der Kachel, solange sie speichert', async () => {
    const answer = new Subject<Impressum>();
    api.updateImpressum.mockReturnValue(answer);
    await render(true);
    await fillIn('Kontakt', 'Telefon', '0456');

    await save('Kontakt');
    tile('Kontakt').querySelector('form')!.dispatchEvent(new Event('submit'));

    expect(api.updateImpressum).toHaveBeenCalledTimes(1);
    expect(saveButton('Kontakt').disabled).toBe(true);
    expect(input('Kontakt', 'Telefon').readOnly).toBe(true);
    expect(input('Kontakt', 'E-Mail').readOnly).toBe(true);
    expect(input('Umsatzsteuer-ID', vatLabel).readOnly).toBe(false);

    answer.next(impressum({ phone: '0456' }));
    await fixture.whenStable();

    expect(input('Kontakt', 'Telefon').readOnly).toBe(false);
  });
});
