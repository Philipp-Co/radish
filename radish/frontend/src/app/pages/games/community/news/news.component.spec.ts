import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { Subject, of, throwError } from 'rxjs';

import { newsEntry, newsPage } from '../../../../../testing/news';
import { ApiService, NewsPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { NewsComponent } from './news.component';

describe('NewsComponent', () => {
  let api: Record<'listNews' | 'listAllNews' | 'createNews' | 'updateNews' | 'deleteNews', ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<NewsComponent>;
  let page: HTMLElement;

  const firstPage = newsPage([newsEntry(21), newsEntry(20)], 1, 21);
  const secondPage = newsPage([newsEntry(1)], 2, 21);

  async function render(isAdmin: boolean): Promise<void> {
    TestBed.configureTestingModule({
      providers: [
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(isAdmin) } },
      ],
    });
    fixture = TestBed.createComponent(NewsComponent);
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

  async function fillIn(selector: string, value: string): Promise<void> {
    const field = page.querySelector<HTMLInputElement>(selector)!;
    field.value = value;
    field.dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  beforeEach(() => {
    Element.prototype.scrollIntoView = vi.fn();
    api = {
      listNews: vi.fn((number: number) => of(number === 1 ? firstPage : secondPage)),
      listAllNews: vi.fn((number: number) => of(number === 1 ? firstPage : secondPage)),
      createNews: vi.fn(),
      updateNews: vi.fn(),
      deleteNews: vi.fn(),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('ersetzt beim Blaettern die Eintraege durch die neu geladene Seite', async () => {
    await render(false);
    expect(titles()).toEqual(['News 21', 'News 20']);
    expect(labels()).toEqual(['← Zurück', 'Weiter →']);

    await click('Weiter →');
    expect(titles()).toEqual(['News 1']);

    await click('← Zurück');
    expect(titles()).toEqual(['News 21', 'News 20']);
    expect(api.listNews.mock.calls).toEqual([[1], [2], [1]]);
  });

  it('zeigt ohne weitere Seiten keine Leiste und normalen Benutzern keinen Knopf', async () => {
    api.listNews.mockReturnValue(of(newsPage([newsEntry(1)])));

    await render(false);

    expect(titles()).toEqual(['News 1']);
    expect(labels()).toEqual([]);
  });

  it('sagt beim Laden und ohne News Bescheid', async () => {
    const answer = new Subject<NewsPage>();
    api.listNews.mockReturnValue(answer);
    await render(false);
    expect(page.textContent).toContain('Lade...');

    answer.next(newsPage([]));
    await fixture.whenStable();

    expect(page.textContent).toContain('Noch keine News.');
    expect(page.textContent).not.toContain('Lade...');
  });

  it('behaelt die alte Seite, wenn das Blaettern fehlschlaegt, und laesst es neu versuchen', async () => {
    await render(false);
    api.listNews.mockReturnValueOnce(throwError(() => new HttpErrorResponse({ status: 500 })));

    await click('Weiter →');
    expect(page.querySelector('.error')!.textContent).toBe('News konnten nicht geladen werden.');
    expect(titles()).toEqual(['News 21', 'News 20']);

    await click('Weiter →');
    expect(page.querySelector('.error')).toBeNull();
    expect(titles()).toEqual(['News 1']);
  });

  it('zeigt beim schnellen Blaettern die zuletzt angeforderte Seite, auch wenn eine alte Antwort spaeter kommt', async () => {
    const [stale, latest] = [new Subject<NewsPage>(), new Subject<NewsPage>()];
    await render(false);
    api.listNews.mockReturnValueOnce(stale).mockReturnValueOnce(latest);

    await click('Weiter →');
    await click('Weiter →');
    latest.next(secondPage);
    stale.next(newsPage([newsEntry(99)], 2, 21));
    await fixture.whenStable();

    expect(titles()).toEqual(['News 1']);
  });

  describe('fuer Admins', () => {
    beforeEach(() => vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 24, 18, 5, 42) }));

    afterEach(() => vi.useRealTimers());

    it('plant News fuer spaeter und kennzeichnet sie', async () => {
      const published_at = new Date(2026, 11, 31, 23, 59).toISOString();
      api.createNews.mockReturnValue(of(newsEntry(22, { published_at })));
      await render(true);
      expect(page.querySelector('.planned')).toBeNull();

      await click('Neue News');
      await fillIn('input[name=title]', 'Patch 2');
      await fillIn('textarea', 'Text');
      await fillIn('input[name=publishAt]', '');
      expect(button('Speichern').disabled).toBe(true);
      await fillIn('input[name=publishAt]', '20260-12-31T23:59');
      expect(button('Speichern').disabled).toBe(true);
      expect(button('Abbrechen').disabled).toBe(false);
      await fillIn('input[name=publishAt]', '2026-12-31T23:59');
      api.listAllNews.mockReturnValue(of(newsPage([newsEntry(22, { published_at }), newsEntry(21)])));
      await click('Speichern');

      expect(api.createNews).toHaveBeenCalledWith({ title: 'Patch 2', text: 'Text', published_at });
      expect(page.querySelector('[role=status]')!.textContent).toBe('News geplant für 31.12.2026 23:59.');
      expect(page.querySelectorAll('.planned')).toHaveLength(1);
      expect(page.querySelector('article')!.textContent).toContain('31.12.2026 23:59');
    });

    it('fuehrt nach dem Anlegen auf die neu geladene erste Seite und sagt Bescheid', async () => {
      api.createNews.mockReturnValue(of(newsEntry(22)));
      await render(true);
      await click('Weiter →');

      await click('Neue News');
      expect(page.querySelector<HTMLInputElement>('input[name=publishAt]')!.value).toBe('2026-12-24T18:05');
      await fillIn('input[name=title]', 'Patch 2');
      await fillIn('textarea', 'Zeile 1\nZeile 2');
      api.listAllNews.mockReturnValue(of(newsPage([newsEntry(22), newsEntry(21)], 1, 22)));
      await click('Speichern');

      expect(api.createNews).toHaveBeenCalledWith({
        title: 'Patch 2',
        text: 'Zeile 1\nZeile 2',
        published_at: new Date(2026, 11, 24, 18, 5).toISOString(),
      });
      expect(api.listAllNews).toHaveBeenLastCalledWith(1);
      expect(titles()).toEqual(['News 22', 'News 21']);
      expect(page.querySelector('[role=status]')!.textContent).toContain('veröffentlicht');
      expect(page.querySelector('form')).toBeNull();
    });

    it('aendert einen Eintrag, laedt die Seite neu und sperrt solange das Blaettern', async () => {
      api.updateNews.mockReturnValue(of(newsEntry(21, { title: 'Neu' })));
      await render(true);

      await click('Ändern');
      expect(button('Weiter →').disabled).toBe(true);
      expect(button('Neue News').disabled).toBe(true);
      expect(button('Löschen').disabled).toBe(true);
      await fillIn('input[name=title]', 'Neu');
      api.listAllNews.mockReturnValue(of(newsPage([newsEntry(21, { title: 'Neu' }), newsEntry(20)], 1, 21)));
      await click('Speichern');

      expect(api.updateNews).toHaveBeenCalledWith(21, {
        title: 'Neu',
        text: 'Text 21',
        published_at: newsEntry(21).published_at,
      });
      expect(titles()).toEqual(['Neu', 'News 20']);
      expect(api.listAllNews.mock.calls).toEqual([[1], [1]]);
      expect(button('Weiter →').disabled).toBe(false);
    });

    it.each(['Weiter →', 'Ändern', 'Löschen'])(
      'meldet neue News nicht mehr als veroeffentlicht nach "%s"',
      async (label) => {
        vi.spyOn(window, 'confirm').mockReturnValue(true);
        api.createNews.mockReturnValue(of(newsEntry(22)));
        api.deleteNews.mockReturnValue(of(undefined));
        await render(true);
        await click('Neue News');
        await fillIn('input[name=title]', 'Patch 2');
        await fillIn('textarea', 'Text');
        await click('Speichern');
        expect(page.querySelector('[role=status]')).not.toBeNull();

        await click(label);
        if (label === 'Ändern') {
          await click('Abbrechen');
        }

        expect(page.querySelector('[role=status]')).toBeNull();
      },
    );

    it.each<[string, 'listAllNews' | 'deleteNews', string]>([
      ['eine Seite laedt', 'listAllNews', 'Weiter →'],
      ['geloescht wird', 'deleteNews', 'Löschen'],
    ])('oeffnet kein Formular, solange %s', async (_, call, label) => {
      vi.spyOn(window, 'confirm').mockReturnValue(true);
      await render(true);
      const answer = new Subject<never>();
      api[call].mockReturnValueOnce(answer);

      await click(label);
      expect(button('Ändern').disabled).toBe(true);
      expect(button('Neue News').disabled).toBe(true);

      answer.error(new HttpErrorResponse({ status: 500 }));
      await fixture.whenStable();
      expect(button('Ändern').disabled).toBe(false);
    });

    it('sperrt das Blaettern, bis nach dem Loeschen die Seite neu geladen ist', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(true);
      const [deleted, reloaded] = [new Subject<void>(), new Subject<NewsPage>()];
      api.deleteNews.mockReturnValue(deleted);
      await render(true);
      api.listAllNews.mockReturnValue(reloaded);

      await click('Löschen');
      expect(button('Weiter →').disabled).toBe(true);
      deleted.next();
      await fixture.whenStable();
      expect(button('Weiter →').disabled).toBe(true);
      reloaded.next(firstPage);
      await fixture.whenStable();

      expect(button('Weiter →').disabled).toBe(false);
    });

    it('laesst die Eingabe stehen, wenn das Speichern fehlschlaegt', async () => {
      const error = new HttpErrorResponse({ status: 400, error: { published_at: ['Ungültig.'] } });
      api.createNews.mockReturnValue(throwError(() => error));
      await render(true);

      await click('Neue News');
      await fillIn('input[name=title]', 'Patch 2');
      await fillIn('textarea', 'Text');
      await click('Speichern');

      expect(page.querySelector('.error')!.textContent).toBe('Veröffentlichen am: Ungültig.');
      expect(page.querySelector<HTMLInputElement>('input[name=title]')!.value).toBe('Patch 2');
    });

    it('loescht erst nach Rueckfrage und zeigt dann die Seite, die das Backend liefert', async () => {
      const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
      api.deleteNews.mockReturnValue(of(undefined));
      await render(true);
      await click('Weiter →');

      await click('Löschen');
      expect(api.deleteNews).not.toHaveBeenCalled();

      confirm.mockReturnValue(true);
      api.listAllNews.mockReturnValue(of(newsPage([newsEntry(21), newsEntry(20)], 1, 20)));
      await click('Löschen');

      expect(confirm).toHaveBeenCalledWith('News „News 1“ wirklich löschen?');
      expect(api.deleteNews).toHaveBeenCalledWith(1);
      expect(api.listAllNews).toHaveBeenLastCalledWith(2);
      expect(titles()).toEqual(['News 21', 'News 20']);
      expect(button('Löschen').disabled).toBe(false);
    });

    it('zeigt am Eintrag, wenn das Loeschen fehlschlaegt', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(true);
      const error = new HttpErrorResponse({ status: 404, error: { detail: 'Diesen News-Eintrag gibt es nicht.' } });
      api.deleteNews.mockReturnValue(throwError(() => error));
      await render(true);

      await click('Löschen');

      expect(page.querySelector('app-post-card .error')!.textContent).toBe('Diesen News-Eintrag gibt es nicht.');
      expect(titles()).toEqual(['News 21', 'News 20']);
    });
  });

  it('rollt nur nach dem ersten Laden zum verlinkten Eintrag', async () => {
    const scrolledTo: string[] = [];
    Element.prototype.scrollIntoView = function (this: Element) {
      scrolledTo.push(this.id);
    };
    TestBed.configureTestingModule({
      providers: [
        provideRouter([{ path: 'news', component: NewsComponent }]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isAdmin: signal(false) } },
      ],
    });
    const harness = await RouterTestingHarness.create('/news#news-20');
    await harness.fixture.whenStable();
    expect(scrolledTo).toEqual(['news-20']);

    Array.from(harness.fixture.nativeElement.querySelectorAll('button') as NodeListOf<HTMLButtonElement>)
      .find((candidate) => candidate.textContent!.trim() === 'Weiter →')!
      .click();
    await harness.fixture.whenStable();

    expect(scrolledTo).toEqual(['news-20', '']);
  });
});
