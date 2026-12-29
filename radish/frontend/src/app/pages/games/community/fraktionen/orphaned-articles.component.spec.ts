import { HttpErrorResponse } from '@angular/common/http';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';

import { buttonIn, fillIn } from '../../../../../testing/forum';
import { factionArticle, factionPage, factionUnit } from '../../../../../testing/fraktionen';
import { ApiService } from '../../../../core/api.service';
import { OrphanedArticlesComponent } from './orphaned-articles.component';

describe('OrphanedArticlesComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let fixture: ComponentFixture<OrphanedArticlesComponent>;
  let page: HTMLElement;

  const ASSIGNED = factionArticle({ id: 1, kind: 'unit', name: 'Trupp' });
  const RENAMED = factionArticle({ id: 2, kind: 'unit', name: 'Stoßtrupp', text: 'Stürmt.', image_id: 'b2' });
  const FACTION = factionArticle({ id: 3, faction: 'Orks', text: '' });

  async function render(): Promise<void> {
    TestBed.configureTestingModule({ providers: [{ provide: ApiService, useValue: api }] });
    fixture = TestBed.createComponent(OrphanedArticlesComponent);
    fixture.componentRef.setInput('factions', [{ name: 'Menschen', image_id: null }]);
    await fixture.whenStable();
    page = fixture.nativeElement;
  }

  async function click(label: string): Promise<void> {
    buttonIn(page, label)!.click();
    await fixture.whenStable();
  }

  const infos = () => Array.from(page.querySelectorAll('.entry-info')).map((info) => info.textContent!.trim());

  beforeEach(() => {
    api = {
      getFaction: vi.fn(() => of(factionPage({ units: [factionUnit({ name: 'Trupp' })] }))),
      listFactionArticles: vi.fn(() => of([ASSIGNED, RENAMED, FACTION])),
      updateFactionArticle: vi.fn(() => of(RENAMED)),
      deleteFactionArticle: vi.fn(() => of(null)),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  it('zeigt nur Artikel ohne Eintrag im Katalog und ohne solche nichts', async () => {
    await render();
    expect(infos()).toEqual(['StoßtruppEinheit · Menschen · mit Text · mit Bild', 'OrksFraktion']);

    TestBed.resetTestingModule();
    api['listFactionArticles'].mockReturnValue(of([ASSIGNED]));
    await render();
    expect(page.textContent).toBe('');
  });

  it('ordnet einen Artikel dem neuen Namen zu und behaelt seinen Text', async () => {
    api['listFactionArticles'].mockReturnValueOnce(of([RENAMED]));
    await render();

    await click('Zuordnen');
    fillIn(page, { name: 'Sturmtrupp' });
    api['listFactionArticles'].mockReturnValue(of([]));
    await fixture.whenStable();
    await click('Speichern');

    expect(api['updateFactionArticle'].mock.calls).toEqual([
      [2, { kind: 'unit', faction: 'Menschen', name: 'Sturmtrupp', text: 'Stürmt.' }],
    ]);
    expect(infos()).toEqual([]);
  });

  it('fragt bei einer Fraktion nur nach ihrem Namen', async () => {
    api['listFactionArticles'].mockReturnValue(of([FACTION]));
    await render();

    await click('Zuordnen');
    expect(Array.from(page.querySelectorAll('input')).map(({ name }) => name)).toEqual(['faction']);
    await click('Speichern');

    expect(api['updateFactionArticle'].mock.calls).toEqual([[3, { kind: 'faction', faction: 'Orks', name: '', text: '' }]]);
  });

  it('loescht erst nach Rueckfrage und meldet, wenn es fehlschlaegt', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    api['listFactionArticles'].mockReturnValue(of([RENAMED]));
    await render();
    await click('Löschen');
    expect(api['deleteFactionArticle']).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    api['deleteFactionArticle'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 500 })));
    await click('Löschen');

    expect(api['deleteFactionArticle'].mock.calls).toEqual([[2]]);
    expect(page.querySelector('.error')!.textContent).toBe('Löschen ist fehlgeschlagen.');
    expect(buttonIn(page, 'Löschen')!.disabled).toBe(false);
  });
});
