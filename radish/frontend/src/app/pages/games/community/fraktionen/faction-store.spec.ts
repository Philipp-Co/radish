import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NEVER, Observable, Subject, of, throwError } from 'rxjs';

import { factionArticle, factionPage } from '../../../../../testing/fraktionen';
import { ApiService, FactionPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ArticleRef } from './arsenal';
import { FactionStore } from './faction-store';

describe('FactionStore', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let store: FactionStore;

  const TRUPP: ArticleRef = { kind: 'unit', name: 'Trupp' };
  const FILE = new File(['png'], 'trupp.png', { type: 'image/png' });
  const STORED = factionArticle({ id: 3, kind: 'unit', name: 'Trupp' });
  const failure = (status: number, detail: string) =>
    throwError(() => new HttpErrorResponse({ status, error: { detail } }));

  function create(isFluffAdmin = true): void {
    TestBed.configureTestingModule({
      providers: [
        FactionStore,
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isFluffAdmin: signal(isFluffAdmin) } },
      ],
    });
    store = TestBed.inject(FactionStore);
    store.open('Menschen');
  }

  /** Fuehrt eine Aenderung aus und vergisst ihr Ergebnis; ob sie gelang, zeigen die Aufrufe der API. */
  const run = (action: Observable<unknown>) => action.subscribe({ error: () => undefined });

  beforeEach(() => {
    api = {
      getFaction: vi.fn((name: string) => of(factionPage({ name }))),
      listFactionArticles: vi.fn(() => of([factionArticle({ id: 9, kind: 'unit', faction: 'Orks', name: 'Trupp' })])),
      createFactionArticle: vi.fn(() => of(STORED)),
      updateFactionArticle: vi.fn(() => of(STORED)),
      uploadFactionArticleImage: vi.fn(() => of(STORED)),
      deleteFactionArticleImage: vi.fn(() => of(null)),
    };
  });

  it('laedt die Artikel nur fuer Fluff-Admins', () => {
    create(false);

    expect(store.page()).toEqual(factionPage());
    expect(api['listFactionArticles']).not.toHaveBeenCalled();
  });

  it('meldet eine Fraktion, die der Katalog nicht kennt, und laesst dann nichts pflegen', () => {
    api['getFaction'].mockReturnValue(failure(404, '„Menschen“ steht nicht im Armeekatalog.'));
    create();

    expect(store.page()).toBeNull();
    expect(store.loadError()).toBe('„Menschen“ steht nicht im Armeekatalog.');
    expect(store.locked()).toBe(true);
  });

  it('zeigt nach einem Wechsel nie die vorige Fraktion', () => {
    const slow = new Subject<FactionPage>();
    api['getFaction'].mockReturnValueOnce(slow);
    create();
    store.open('Orks');

    slow.next(factionPage());
    slow.complete();

    expect(store.page()!.name).toBe('Orks');
  });

  it('legt einen Text an, wenn es zu diesem Eintrag der Fraktion noch keinen Artikel gibt, und aendert ihn sonst', () => {
    create();
    const input = { kind: 'unit', faction: 'Menschen', name: 'Trupp', text: 'Neu.' };
    api['listFactionArticles'].mockReturnValue(of([STORED]));

    run(store.saveText(TRUPP, 'Neu.'));
    expect(api['createFactionArticle'].mock.calls).toEqual([[input]]);

    run(store.saveText(TRUPP, 'Neu.'));
    expect(api['updateFactionArticle'].mock.calls).toEqual([[3, input]]);
    expect(api['createFactionArticle']).toHaveBeenCalledTimes(1);
  });

  it('legt fuer ein Bild erst einen Artikel mit leerem Text an, wenn es keinen gibt', () => {
    create();
    api['listFactionArticles'].mockReturnValue(of([STORED]));

    run(store.saveImage(TRUPP, FILE));
    run(store.saveImage(TRUPP, FILE));

    expect(api['createFactionArticle'].mock.calls).toEqual([
      [{ kind: 'unit', faction: 'Menschen', name: 'Trupp', text: '' }],
    ]);
    expect(api['uploadFactionArticleImage'].mock.calls).toEqual([
      [3, FILE],
      [3, FILE],
    ]);
  });

  it('laedt auch nach einem Fehler neu und kennt dann den Artikel, der doch entstanden ist', () => {
    create();
    api['createFactionArticle'].mockReturnValue(failure(409, 'Gibt es schon.'));
    api['listFactionArticles'].mockReturnValue(of([STORED]));

    run(store.saveText(TRUPP, 'Neu.'));
    run(store.saveText(TRUPP, 'Neu.'));

    expect(api['updateFactionArticle']).toHaveBeenCalledTimes(1);
  });

  it('sperrt, solange ein Formular offen ist, gespeichert oder geladen wird', () => {
    create();
    expect(store.locked()).toBe(false);

    store.edit(TRUPP);
    expect(store.locked()).toBe(true);
    store.stopEditing({ kind: 'weapon', name: 'Trupp' });
    expect(store.isEditing(TRUPP)).toBe(true);
    store.stopEditing(TRUPP);
    expect(store.locked()).toBe(false);

    const saving = new Subject();
    api['createFactionArticle'].mockReturnValue(saving);
    api['getFaction'].mockReturnValue(NEVER);
    run(store.saveText(TRUPP, 'Neu.'));
    expect(store.locked()).toBe(true);
    expect(api['getFaction']).toHaveBeenCalledTimes(1);
    saving.complete();
    expect(api['getFaction']).toHaveBeenCalledTimes(2);
    expect(store.locked()).toBe(true);
  });
});
