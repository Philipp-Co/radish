import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';

import { buttonIn, fillIn } from '../../../testing/forum';
import { TextField, TextFormComponent } from './text-form.component';

type Fields = 'name' | 'content';

describe('TextFormComponent', () => {
  let fixture: ComponentFixture<TextFormComponent<string, Fields>>;
  let form: HTMLElement;
  let store: ReturnType<typeof vi.fn>;
  let saved: ReturnType<typeof vi.fn>;

  const requiredFields: TextField<Fields>[] = [
    { name: 'name', label: 'Name', maxLength: 10 },
    { name: 'content', label: 'Inhalt', maxLength: 20, rows: 3 },
  ];

  async function render(values: Record<Fields, string> | null = null, fields = requiredFields): Promise<void> {
    fixture = TestBed.createComponent<TextFormComponent<string, Fields>>(TextFormComponent);
    fixture.componentRef.setInput('heading', 'Neu');
    fixture.componentRef.setInput('fields', fields);
    fixture.componentRef.setInput('values', values);
    fixture.componentRef.setInput('store', store);
    fixture.componentInstance.saved.subscribe(saved);
    await fixture.whenStable();
    form = fixture.nativeElement;
  }

  const valueOf = (name: Fields) => form.querySelector<HTMLInputElement>(`[name=${name}]`)!.value;

  beforeEach(() => {
    store = vi.fn(() => of('gespeichert'));
    saved = vi.fn();
  });

  it('speichert erst, wenn kein Feld leer ist', async () => {
    await render();
    fillIn(form, { name: 'A', content: '   ' });
    await fixture.whenStable();
    expect(buttonIn(form, 'Speichern')!.disabled).toBe(true);

    fillIn(form, { content: 'B' });
    await fixture.whenStable();
    buttonIn(form, 'Speichern')!.click();

    expect(store).toHaveBeenCalledWith({ name: 'A', content: 'B' });
    expect(saved).toHaveBeenCalledWith('gespeichert');
  });

  it('speichert ein optionales Feld auch leer, ein Pflichtfeld nicht', async () => {
    await render({ name: 'A', content: 'B' }, [
      { name: 'name', label: 'Name', maxLength: 10 },
      { name: 'content', label: 'Inhalt', maxLength: 20, optional: true },
    ]);
    fillIn(form, { content: '' });
    await fixture.whenStable();
    buttonIn(form, 'Speichern')!.click();
    expect(store).toHaveBeenCalledWith({ name: 'A', content: '' });

    fillIn(form, { name: '' });
    await fixture.whenStable();
    expect(buttonIn(form, 'Speichern')!.disabled).toBe(true);
  });

  it('geht von den uebergebenen Werten aus und begrenzt die Laenge', async () => {
    await render({ name: 'Alt', content: 'Text' });

    expect([valueOf('name'), valueOf('content')]).toEqual(['Alt', 'Text']);
    expect(form.querySelector('textarea')!.maxLength).toBe(20);
    expect(form.querySelector('.count')!.textContent).toBe('4/20');
  });

  it('nennt das Feld im Fehler und laesst die Eingabe stehen', async () => {
    store.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 409, error: { name: ['Vergeben.'] } })));
    await render({ name: 'Alt', content: 'Text' });

    buttonIn(form, 'Speichern')!.click();
    await fixture.whenStable();

    expect(form.querySelector('.error')!.textContent).toBe('Name: Vergeben.');
    expect(valueOf('name')).toBe('Alt');
    expect(buttonIn(form, 'Speichern')!.disabled).toBe(false);
  });

  it('speichert nicht doppelt, solange die Antwort aussteht', async () => {
    store.mockReturnValue(new Subject());
    await render({ name: 'Alt', content: 'Text' });

    buttonIn(form, 'Speichern')!.click();
    await fixture.whenStable();

    expect(buttonIn(form, 'Speichern')!.disabled).toBe(true);
    expect(store).toHaveBeenCalledTimes(1);
  });
});
