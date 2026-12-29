import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { Subject, of, throwError } from 'rxjs';

import { buttonIn, fillIn } from '../../../../../testing/forum';
import {
  factionArticle,
  factionEquipment,
  factionPage,
  factionUnit,
  factionWeapon,
} from '../../../../../testing/fraktionen';
import { stubIntersectionObserver } from '../../../../../testing/intersection-observer';
import { ApiService, FactionArticleInput, FactionPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { FactionComponent } from './faction.component';

describe('FactionComponent', () => {
  let api: Record<string, ReturnType<typeof vi.fn>>;
  let harness: RouterTestingHarness;
  let page: HTMLElement;
  let scrollIntoView: (element: Element) => void;

  const ARSENAL: Partial<FactionPage> = {
    units: [factionUnit({ id: 1, name: 'Trupp', text: 'Steht vorn.', image_id: 'bild-1', weapon_ids: [11] })],
    weapons: [factionWeapon({ id: 11, name: 'Gewehr', text: 'Trifft oft.' })],
    equipment: [factionEquipment({ id: 21, name: 'Helm', armor_modifier: 1 })],
  };

  async function open(shown: Partial<FactionPage>, isFluffAdmin = false, url = '/f/Menschen'): Promise<void> {
    api['getFaction'].mockReturnValue(of(factionPage(shown)));
    TestBed.configureTestingModule({
      imports: [FactionComponent],
      providers: [
        provideRouter([{ path: 'f/:name', component: FactionComponent }]),
        { provide: ApiService, useValue: api },
        { provide: AuthService, useValue: { isFluffAdmin: signal(isFluffAdmin) } },
      ],
    });
    await TestBed.compileComponents();
    harness = await RouterTestingHarness.create(url);
    await settle();
    page = harness.routeNativeElement!;
  }

  const settle = () => harness.fixture.whenStable();
  const texts = (selector: string) => Array.from(page.querySelectorAll(selector)).map((e) => e.textContent!.trim());
  const card = (anchor: string) => page.querySelector<HTMLElement>(`#${anchor}`)!;

  async function click(area: HTMLElement, label: string): Promise<void> {
    buttonIn(area, label)!.click();
    await settle();
  }

  async function choose(area: HTMLElement, file: File): Promise<void> {
    const input = area.querySelector<HTMLInputElement>('input[type=file]')!;
    Object.defineProperty(input, 'files', { value: [file], configurable: true });
    input.dispatchEvent(new Event('change'));
    await settle();
  }

  const png = () => new File(['png'], 'trupp.png', { type: 'image/png' });

  beforeEach(() => {
    scrollIntoView = stubIntersectionObserver();
    window.scrollTo = vi.fn();
    api = {
      getFaction: vi.fn(),
      factionImageBlob: vi.fn(() => new Subject()),
      listFactionArticles: vi.fn(() => of([factionArticle({ id: 3, kind: 'unit', name: 'Trupp' })])),
      createFactionArticle: vi.fn((input: FactionArticleInput) => of({ ...factionArticle(), ...input })),
      updateFactionArticle: vi.fn((id: number, input: FactionArticleInput) => of({ ...factionArticle({ id }), ...input })),
      uploadFactionArticleImage: vi.fn(() => of(factionArticle())),
      deleteFactionArticleImage: vi.fn(() => of(null)),
    };
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('zeigt Banner, Inhaltsverzeichnis, Beschreibung und das Arsenal mit seinen Werten', async () => {
    await open({ ...ARSENAL, text: 'Zäh und viele.', image_id: 'banner-1' });

    expect(api['getFaction']).toHaveBeenCalledWith('Menschen');
    expect(api['factionImageBlob'].mock.calls).toEqual([['banner-1']]);
    expect(texts('nav a')).toEqual(['Beschreibung', 'Einheiten', 'Trupp', 'Waffen', 'Ausrüstung']);
    expect(card('beschreibung').textContent).toContain('Zäh und viele.');
    expect(texts('#einheit-1 h5')).toEqual(['Profile', 'Waffen']);
    expect(texts('#einheit-1 table:first-of-type tbody tr')[0]).toMatch(/^Soldat.*1× Waffe\u00a0· 1× Ausrüstung$/);
    expect(card('einheit-1').textContent).toContain('Steht vorn.');
    expect(card('einheit-1').textContent).toContain('Trägt keine Ausrüstung.');
    expect(card('waffe-11').textContent).toContain('Trifft oft.');
    expect(card('gegenstand-21').textContent).toContain('RP +1');
  });

  it('fuehrt von Inhaltsverzeichnis und Einheit zum Eintrag auf derselben Seite', async () => {
    await open(ARSENAL);

    const hrefs = Array.from(page.querySelectorAll('a')).map((link) => link.getAttribute('href')!);
    expect(hrefs).toContain('/f/Menschen#einheit-1');
    expect(page.querySelector('#einheit-1 a')!.getAttribute('href')).toBe('/f/Menschen#waffe-11');
    for (const href of hrefs) {
      expect(card(href.split('#')[1]), href).not.toBeNull();
    }
  });

  it('laedt ein Bild des Arsenals erst, wenn es in Sicht kommt', async () => {
    await open(ARSENAL);
    expect(api['factionImageBlob']).not.toHaveBeenCalled();

    scrollIntoView(page.querySelector('.placeholder')!);

    await vi.waitFor(() => expect(api['factionImageBlob'].mock.calls).toEqual([['bild-1']]));
  });

  it('laesst weg, was fehlt', async () => {
    await open({});

    expect(page.querySelector('nav')).toBeNull();
    expect(page.querySelector('app-api-image')).toBeNull();
    expect(card('beschreibung')).toBeNull();
    expect(texts('.card')).toEqual([]);
    expect(page.textContent).toContain('noch keine Einheiten und Waffen');
  });

  it('rollt nach dem Laden zur Sprungmarke aus der Adresse, mit Abstand zur Kopfleiste', async () => {
    const position = vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
      return { left: 0, top: this.id === 'waffe-11' ? 1000 : 0 } as DOMRect;
    });

    await open(ARSENAL, false, '/f/Menschen#waffe-11');

    expect(position).toHaveBeenCalled();
    expect(vi.mocked(window.scrollTo)).toHaveBeenLastCalledWith({ left: 0, top: 928 });
  });

  it('bietet das Pflegen nur Fluff-Admins an', async () => {
    await open({ ...ARSENAL, text: 'Zäh und viele.' });

    expect(page.querySelector('app-article-editor')).toBeNull();
    expect(api['listFactionArticles']).not.toHaveBeenCalled();
  });

  it('laesst Fluff-Admins einen Text aendern, mit hoechstens einem offenen Formular', async () => {
    await open(ARSENAL, true);

    await click(card('einheit-1'), 'Text ändern');
    expect(page.querySelector('textarea')!.value).toBe('Steht vorn.');
    expect(buttonIn(card('waffe-11'), 'Text ändern')!.disabled).toBe(true);

    fillIn(page, { text: 'Steht hinten.' });
    api['getFaction'].mockReturnValue(of(factionPage({ units: [factionUnit({ id: 1, name: 'Trupp', text: 'Steht hinten.' })] })));
    await settle();
    await click(page, 'Speichern');

    const input = { kind: 'unit', faction: 'Menschen', name: 'Trupp', text: 'Steht hinten.' };
    expect(api['updateFactionArticle'].mock.calls).toEqual([[3, input]]);
    expect(page.querySelector('textarea')).toBeNull();
    expect(card('einheit-1').querySelector('.text')!.textContent).toBe('Steht hinten.');
    expect(buttonIn(card('einheit-1'), 'Text ändern')!.disabled).toBe(false);
  });

  it('gibt die uebrigen Knoepfe frei, wenn der Eintrag samt offenem Formular verschwindet', async () => {
    await open(ARSENAL, true);
    await click(card('einheit-1'), 'Text ändern');
    api['updateFactionArticle'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 0 })));
    api['getFaction'].mockReturnValue(of(factionPage({ weapons: ARSENAL.weapons })));

    await click(page, 'Speichern');

    expect(card('einheit-1')).toBeNull();
    expect(buttonIn(card('waffe-11'), 'Text ändern')!.disabled).toBe(false);
  });

  it('laedt ein Banner hoch, sperrt so lange und zeigt danach das neue', async () => {
    const upload = new Subject();
    api['uploadFactionArticleImage'].mockReturnValue(upload);
    await open({ image_id: 'alt' }, true);

    await choose(card('beschreibung'), png());
    expect(texts('[role=status]')).toEqual(['Banner wird hochgeladen...']);
    expect(buttonIn(page, 'Banner ersetzen')!.disabled).toBe(true);

    api['getFaction'].mockReturnValue(of(factionPage({ image_id: 'neu' })));
    upload.complete();
    await settle();
    expect(texts('[role=status]')).toEqual(['']);
    expect(api['factionImageBlob'].mock.calls).toEqual([['alt'], ['neu']]);
    expect(buttonIn(page, 'Banner ersetzen')!.disabled).toBe(false);
  });

  it('lehnt eine unpassende Datei ab und zeigt, was das Backend an einer anderen auszusetzen hat', async () => {
    await open(ARSENAL, true);

    await choose(card('waffe-11'), new File(['jpg'], 'foto.jpg', { type: 'image/jpeg' }));
    expect(card('waffe-11').querySelector('.error')!.textContent).toBe('„foto.jpg“ ist keine PNG-Datei.');
    expect(api['uploadFactionArticleImage']).not.toHaveBeenCalled();

    const error = { file: ['Höchstens 4096 Pixel.'] };
    api['uploadFactionArticleImage'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 400, error })));
    await choose(card('waffe-11'), png());
    expect(card('waffe-11').querySelector('.error')!.textContent).toBe('Höchstens 4096 Pixel.');
  });

  it('entfernt ein Bild erst nach Rueckfrage', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await open(ARSENAL, true);

    await click(card('einheit-1'), 'Bild entfernen');
    expect(api['deleteFactionArticleImage']).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await click(card('einheit-1'), 'Bild entfernen');
    expect(api['deleteFactionArticleImage'].mock.calls).toEqual([[3]]);
  });

  it('meldet eine unbekannte Fraktion', async () => {
    const error = { detail: '„Menschen“ steht nicht im Armeekatalog.' };
    await open({});
    api['getFaction'].mockReturnValue(throwError(() => new HttpErrorResponse({ status: 404, error })));

    await harness.navigateByUrl('/f/Orks');
    await settle();

    expect(texts('.error')).toEqual(['„Menschen“ steht nicht im Armeekatalog.']);
    expect(page.querySelector('h2')).toBeNull();
  });
});
