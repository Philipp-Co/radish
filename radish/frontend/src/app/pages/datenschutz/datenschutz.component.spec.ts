import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Subject, of, throwError } from 'rxjs';

import { ApiService, Datenschutz } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { DatenschutzComponent } from './datenschutz.component';

describe('DatenschutzComponent', () => {
  let api: Record<'getDatenschutz' | 'updateDatenschutz', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<DatenschutzComponent>;
  let page: HTMLElement;
  let officer: HTMLElement;

  async function render(isAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(isAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(DatenschutzComponent);
    await fixture.whenStable();
    page = fixture.nativeElement;
    officer = page.querySelector('app-data-protection-officer')!;
  }

  const input = (name: string) => officer.querySelector<HTMLInputElement>(`input[name="${name}"]`)!;

  async function fillIn(name: string, value: string): Promise<void> {
    input(name).value = value;
    input(name).dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  async function save(): Promise<void> {
    officer.querySelector('button')!.click();
    await fixture.whenStable();
  }

  beforeEach(() => {
    api = {
      getDatenschutz: vi.fn(() => of({ officer_name: 'Erika Beispiel', officer_email: 'a@example.com' })),
      updateDatenschutz: vi.fn(),
    };
  });

  it('zeigt die festen Abschnitte, den Hinweis darauf und den geladenen Datenschutzbeauftragten', async () => {
    await render(false);

    expect(Array.from(page.querySelectorAll('h2')).map((heading) => heading.textContent)).toEqual([
      'Verantwortlicher',
      'Datenschutzbeauftragter',
      'Aufruf der Website',
      'Anmeldung',
      'Spieldaten',
      'Schriftarten',
      'Cookies',
      'Deine Rechte',
    ]);
    expect(page.textContent).toContain('Beispielinhalt');
    expect(page.querySelector('a[href="/impressum"]')?.textContent).toBe('Impressum');
    expect(officer.textContent).toContain('Erika Beispiel');
    expect(officer.querySelector('a')!.getAttribute('href')).toBe('mailto:a@example.com');
    expect(page.querySelectorAll('input, button').length).toBe(0);
  });

  it('laesst den uebrigen Text stehen, wenn der Datenschutzbeauftragte nicht laedt', async () => {
    api.getDatenschutz.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));

    await render(false);

    expect(officer.querySelector('.error')!.textContent).toBe('Datenschutzbeauftragter konnte nicht geladen werden.');
    expect(page.querySelectorAll('h2').length).toBe(8);
  });

  it('speichert Name und E-Mail und ist ohne Aenderung gesperrt', async () => {
    api.updateDatenschutz.mockReturnValue(of({ officer_name: 'Max Muster', officer_email: '' }));
    await render(true);
    expect(officer.querySelector('button')!.disabled).toBe(true);
    await fillIn('officer_name', 'Max Muster ');
    await fillIn('officer_email', '');

    await save();

    expect(api.updateDatenschutz.mock.calls).toEqual([[{ officer_name: 'Max Muster ', officer_email: '' }]]);
    expect(input('officer_name').value).toBe('Max Muster');
    expect(officer.querySelector('[role="status"]')!.textContent).toBe('Gespeichert.');
    expect(officer.querySelector('button')!.disabled).toBe(true);
  });

  it('nennt nach einem Fehler das Feld und behaelt die Eingabe', async () => {
    const error = new HttpErrorResponse({ status: 400, error: { officer_email: ['Ungültig.'] } });
    api.updateDatenschutz.mockReturnValue(throwError(() => error));
    await render(true);
    await fillIn('officer_email', 'falsch');

    await save();

    expect(officer.querySelector('.error')!.textContent).toBe('E-Mail: Ungültig.');
    expect(input('officer_email').value).toBe('falsch');
  });

  it('sperrt Felder und Knopf, solange gespeichert wird', async () => {
    const answer = new Subject<Datenschutz>();
    api.updateDatenschutz.mockReturnValue(answer);
    await render(true);
    await fillIn('officer_name', 'Max Muster');

    await save();
    officer.querySelector('form')!.dispatchEvent(new Event('submit'));

    expect(api.updateDatenschutz).toHaveBeenCalledTimes(1);
    expect(officer.querySelector('button')!.disabled).toBe(true);
    expect(input('officer_name').readOnly).toBe(true);
    expect(input('officer_email').readOnly).toBe(true);

    answer.next({ officer_name: 'Max Muster', officer_email: 'a@example.com' });
    await fixture.whenStable();

    expect(input('officer_name').readOnly).toBe(false);
    expect(input('officer_email').readOnly).toBe(false);
  });
});
