import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Observable, of, throwError } from 'rxjs';

import { newsEntry, newsPage } from '../../../testing/news';
import { ApiService, NewsPage } from '../../core/api.service';
import { NewsSectionComponent } from './news-section.component';

describe('NewsSectionComponent', () => {
  let fixture: ComponentFixture<NewsSectionComponent>;
  let section: HTMLElement;

  async function render(listNews: (page: number) => Observable<NewsPage>): Promise<void> {
    TestBed.configureTestingModule({ providers: [{ provide: ApiService, useValue: { listNews } }] });
    fixture = TestBed.createComponent(NewsSectionComponent);
    await fixture.whenStable();
    section = fixture.nativeElement;
  }

  const titles = () => Array.from(section.querySelectorAll('article h3')).map((title) => title.textContent);
  const labels = () => Array.from(section.querySelectorAll('button')).map((button) => button.textContent!.trim());

  async function click(label: string): Promise<void> {
    Array.from(section.querySelectorAll('button'))
      .find((button) => button.textContent!.trim() === label)!
      .click();
    await fixture.whenStable();
  }

  const entries = (...ids: number[]) => ids.map((id) => newsEntry(id));

  it('zeigt die drei neuesten und auf Knopfdruck alle', async () => {
    await render(() => of(newsPage(entries(4, 3, 2, 1))));
    expect(titles()).toEqual(['News 4', 'News 3', 'News 2']);

    await click('Alle anzeigen');

    expect(titles()).toEqual(['News 4', 'News 3', 'News 2', 'News 1']);
    expect(labels()).toEqual([]);
  });

  it('blaettert nach dem Aufklappen und ersetzt dabei die Eintraege', async () => {
    Element.prototype.scrollIntoView = vi.fn();
    const pages = [newsPage(entries(25, 24, 23, 22), 1, 21), newsPage(entries(5), 2, 21)];
    await render((page) => of(pages[page - 1]));

    await click('Alle anzeigen');
    await click('Weiter →');

    expect(titles()).toEqual(['News 5']);
  });

  it('bietet bei drei Eintraegen kein Aufklappen an', async () => {
    await render(() => of(newsPage(entries(3, 2, 1))));

    expect(titles()).toHaveLength(3);
    expect(labels()).toEqual([]);
  });

  it.each([
    ['ohne News', of(newsPage([]))],
    ['bei einem Ladefehler', throwError(() => new HttpErrorResponse({ status: 500 }))],
  ])('zeigt %s nichts', async (_, answer) => {
    await render(() => answer);

    expect(section.textContent).toBe('');
  });
});
