import { TestBed } from '@angular/core/testing';

import { PaginationComponent } from './pagination.component';

describe('PaginationComponent', () => {
  async function render(page: number, count: number, disabled = false) {
    const fixture = TestBed.createComponent(PaginationComponent);
    fixture.componentRef.setInput('page', page);
    fixture.componentRef.setInput('count', count);
    fixture.componentRef.setInput('pageSize', 20);
    fixture.componentRef.setInput('disabled', disabled);
    const requested: number[] = [];
    fixture.componentInstance.pageChange.subscribe((next) => requested.push(next));
    await fixture.whenStable();
    const bar: HTMLElement = fixture.nativeElement;
    return { label: bar.querySelector('span')!.textContent, buttons: Array.from(bar.querySelectorAll('button')), requested };
  }

  it('meldet die Seite davor und danach', async () => {
    const { label, buttons, requested } = await render(2, 41);

    buttons.forEach((button) => button.click());

    expect(label).toBe('Seite 2 von 3');
    expect(requested).toEqual([1, 3]);
  });

  it.each([
    ['auf der ersten Seite kein Zurueck', 1, 21, false, [true, false]],
    ['auf der letzten vollen Seite kein Weiter', 2, 40, false, [false, true]],
    ['ohne Eintraege gar nichts', 1, 0, false, [true, true]],
    ['gesperrt gar nichts', 2, 60, true, [true, true]],
  ])('erlaubt %s', async (_, page, count, disabled, expected) => {
    const { buttons } = await render(page, count, disabled);

    expect(buttons.map((button) => button.disabled)).toEqual(expected);
  });
});
