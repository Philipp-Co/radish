import { BrowserPlatformLocation, PlatformLocation } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { of, throwError } from 'rxjs';

import { terrainType } from '../../../../../testing/admin-media';
import { adminMap } from '../../../../../testing/admin-maps';
import { AdminMap, ApiService } from '../../../../core/api.service';
import { MapEditComponent } from './map-edit.component';

@Component({ template: '' })
class StubPage {}

type Api = Record<
  'listTerrainTypes' | 'getMap' | 'createMap' | 'updateMap' | 'deleteMap',
  ReturnType<typeof vi.fn>
>;

const TERRAIN = [
  terrainType({ code: 'void', label: 'Leere' }),
  terrainType({ code: 'meadow', label: 'Wiese' }),
  terrainType({ code: 'forest', label: 'Wald' }),
  terrainType({ code: 'water_shallow', label: 'Seichtes Wasser' }),
  terrainType({ code: 'city', label: 'Stadt' }),
  terrainType({ code: 'road', label: 'Straße' }),
];

describe('MapEditComponent', () => {
  let api: Api;
  let harness: RouterTestingHarness;

  async function open(url: string): Promise<HTMLElement> {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([
          { path: 'games/admin/maps', component: StubPage },
          { path: 'games/admin/maps/new', component: MapEditComponent },
          { path: 'games/admin/maps/edit/:name', component: MapEditComponent },
        ]),
        { provide: ApiService, useValue: api },
        // Die Bestaetigung nach dem Anlegen reist im History-State mit (siehe save()).
        { provide: PlatformLocation, useClass: BrowserPlatformLocation },
      ],
    });
    harness = await RouterTestingHarness.create();
    await harness.navigateByUrl(url);
    return page();
  }

  const page = () => harness.routeNativeElement!;
  const stable = () => harness.fixture.whenStable();
  const url = () => TestBed.inject(Router).url;
  const button = (label: string) =>
    Array.from(page().querySelectorAll('button')).find((b) => b.textContent?.replace(/\s+/g, ' ').trim() === label)!;
  const cells = () => Array.from(page().querySelectorAll<HTMLButtonElement>('.cell'));
  const cell = (x: number, y: number) =>
    cells().find((b) => b.getAttribute('aria-label')?.startsWith(`Feld (${x}, ${y}):`))!;
  const label = (x: number, y: number) => cell(x, y).getAttribute('aria-label');

  async function type(name: string, value: string): Promise<void> {
    const input = page().querySelector<HTMLInputElement>(`input[name=${name}]`)!;
    input.value = value;
    input.dispatchEvent(new Event('input'));
    await stable();
  }

  /** Ein Mausklick: Taste runter (malt), dann der Klick selbst (detail 1, malt nicht noch einmal). */
  async function press(target: HTMLButtonElement): Promise<void> {
    target.dispatchEvent(new MouseEvent('pointerdown', { button: 0, buttons: 1, bubbles: true }));
    target.dispatchEvent(new MouseEvent('click', { detail: 1, bubbles: true }));
    await stable();
  }

  /** Mit der Maus auf ein Feld, die linke Taste gedrückt oder nicht. */
  async function hover(target: HTMLButtonElement, pressed: boolean): Promise<void> {
    target.dispatchEvent(new MouseEvent('pointerenter', { buttons: pressed ? 1 : 0 }));
    await stable();
  }

  /** Ein Klick über die Tastatur (Enter, Leertaste): detail 0. */
  async function keyPress(target: HTMLButtonElement): Promise<void> {
    target.dispatchEvent(new MouseEvent('click', { detail: 0, bubbles: true }));
    await stable();
  }

  async function click(label: string): Promise<void> {
    button(label).click();
    await stable();
  }

  beforeEach(() => {
    api = {
      listTerrainTypes: vi.fn(() => of(TERRAIN)),
      getMap: vi.fn(() => of(adminMap())),
      createMap: vi.fn(),
      updateMap: vi.fn(),
      deleteMap: vi.fn(() => of(undefined)),
    };
  });

  afterEach(() => vi.restoreAllMocks());

  describe('neue Karte', () => {
    it('beginnt mit 16 × 16 Feldern Wiese und ohne Namen', async () => {
      const el = await open('/games/admin/maps/new');

      expect(el.querySelector('h2')?.textContent).toBe('Neue Karte');
      expect(cells()).toHaveLength(256);
      expect(label(15, 15)).toBe('Feld (15, 15): Wiese');
      expect(button('Anlegen').disabled).toBe(true);
      expect(button('Löschen')).toBeUndefined();
      expect(api.getMap).not.toHaveBeenCalled();
    });

    it('legt die Karte an und öffnet sie danach unter ihrem Namen', async () => {
      const saved: AdminMap = adminMap({ name: 'Neu' });
      api.createMap.mockReturnValue(of(saved));
      api.getMap.mockReturnValue(of(saved));
      await open('/games/admin/maps/new');

      await type('width', '3');
      await type('height', '2');
      await click('Größe übernehmen');
      await click('Wald');
      await press(cell(2, 1));
      await type('name', ' Neu ');
      await click('Anlegen');

      expect(api.createMap).toHaveBeenCalledWith({
        name: 'Neu',
        rows: [
          ['meadow', 'meadow', 'meadow'],
          ['meadow', 'meadow', 'forest'],
        ],
        heights: [
          [0, 0, 0],
          [0, 0, 0],
        ],
        victory_tiles: [],
      });
      expect(url()).toBe('/games/admin/maps/edit/Neu');
      expect(api.getMap).toHaveBeenCalledWith('Neu');
      expect(page().querySelector('h2')?.textContent).toBe('Neu');
      expect(page().querySelector('.success')?.textContent).toBe('Karte angelegt.');
    });
  });

  describe('bestehende Karte', () => {
    it('lädt die Karte über ihren Namen und zeigt Gelände, Höhen und Siegfelder', async () => {
      api.getMap.mockReturnValue(of(adminMap({ name: 'Lichtung im Wald' })));
      const el = await open('/games/admin/maps/edit/Lichtung%20im%20Wald');

      expect(api.getMap).toHaveBeenCalledWith('Lichtung im Wald');
      expect(el.querySelector('h2')?.textContent).toBe('Lichtung im Wald');
      expect(cells().map((b) => b.getAttribute('aria-label'))).toEqual([
        'Feld (0, 0): Wiese',
        'Feld (1, 0): Wald, Höhe 2',
        'Feld (2, 0): Seichtes Wasser',
        'Feld (0, 1): Straße, Höhe 1, Siegfeld',
        'Feld (1, 1): Wiese',
        'Feld (2, 1): Leere',
      ]);
      expect(cell(0, 1).textContent?.replace(/\s+/g, '')).toBe('★1');
      expect(cell(1, 0).style.background).toBe('rgb(40, 110, 50)');
      expect(el.querySelector<HTMLInputElement>('input[name=width]')!.value).toBe('3');
      expect(button('Speichern').disabled).toBe(true);
    });

    it('zeigt, wenn die Karte nicht geladen werden kann', async () => {
      api.getMap.mockReturnValue(throwError(() => new HttpErrorResponse({ status: 404 })));
      const el = await open('/games/admin/maps/edit/Steg');

      expect(el.querySelector('.error')?.textContent).toBe('Karte „Steg“ konnte nicht geladen werden.');
      expect(cells()).toHaveLength(0);
    });

    it('malt mit gedrückter Maustaste über mehrere Felder', async () => {
      await open('/games/admin/maps/edit/Furt');

      await click('Stadt');
      await press(cell(0, 0));
      await hover(cell(1, 0), true);
      await hover(cell(1, 1), false);

      expect(label(0, 0)).toBe('Feld (0, 0): Stadt');
      expect(label(1, 0)).toBe('Feld (1, 0): Stadt, Höhe 2');
      expect(label(1, 1)).toBe('Feld (1, 1): Wiese');
    });

    it('setzt Höhen und Siegfelder, auch über die Tastatur', async () => {
      await open('/games/admin/maps/edit/Furt');

      await click('3');
      await keyPress(cell(1, 1));
      await click('★ setzen / entfernen');
      await press(cell(0, 0));
      await hover(cell(1, 1), true);
      await press(cell(0, 1));

      expect(label(1, 1)).toBe('Feld (1, 1): Wiese, Höhe 3');
      expect(label(0, 0)).toBe('Feld (0, 0): Wiese, Siegfeld');
      expect(label(0, 1)).toBe('Feld (0, 1): Straße, Höhe 1');
    });

    it('speichert die ganze Karte unter ihrem bisherigen Namen', async () => {
      api.updateMap.mockImplementation((_name: string, input: AdminMap) => of({ ...input, width: 3, height: 2 }));
      const el = await open('/games/admin/maps/edit/Furt');

      await click('Leere');
      await press(cell(0, 1));
      await click('Speichern');

      expect(api.updateMap).toHaveBeenCalledWith('Furt', {
        name: 'Furt',
        rows: [
          ['meadow', 'forest', 'water_shallow'],
          ['void', 'meadow', 'void'],
        ],
        heights: [
          [0, 2, 0],
          [0, 0, 0],
        ],
        victory_tiles: [],
      });
      expect(el.querySelector('.success')?.textContent).toBe('Karte gespeichert.');
      expect(button('Speichern').disabled).toBe(true);
      expect(url()).toBe('/games/admin/maps/edit/Furt');
    });

    it('zieht nach dem Umbenennen auf die neue Adresse um, ohne neu zu laden', async () => {
      api.updateMap.mockReturnValue(of(adminMap({ name: 'Steg' })));
      await open('/games/admin/maps/edit/Furt');

      await type('name', 'Steg');
      await click('Speichern');

      expect(api.updateMap).toHaveBeenCalledWith('Furt', expect.objectContaining({ name: 'Steg' }));
      expect(url()).toBe('/games/admin/maps/edit/Steg');
      expect(page().querySelector('h2')?.textContent).toBe('Steg');
      expect(api.getMap).toHaveBeenCalledTimes(1);
    });

    it('zeigt die Meldung des Backends mit dem Feld davor', async () => {
      api.updateMap.mockReturnValue(
        throwError(
          () =>
            new HttpErrorResponse({
              status: 400,
              error: { victory_tiles: ['Siegfeld (2, 0) liegt auf „Seichtes Wasser“ -- ein Siegfeld braucht Land.'] },
            }),
        ),
      );
      const el = await open('/games/admin/maps/edit/Furt');

      await click('★ setzen / entfernen');
      await press(cell(2, 0));
      await click('Speichern');

      expect(el.querySelector('.error')?.textContent).toBe(
        'Siegfelder: Siegfeld (2, 0) liegt auf „Seichtes Wasser“ -- ein Siegfeld braucht Land.',
      );
      expect(button('Speichern').disabled).toBe(false);
    });

    it('verwirft Änderungen', async () => {
      await open('/games/admin/maps/edit/Furt');

      await click('Stadt');
      await press(cell(0, 0));
      await type('width', '5');
      await click('Größe übernehmen');
      await click('Verwerfen');

      expect(label(0, 0)).toBe('Feld (0, 0): Wiese');
      expect(cells()).toHaveLength(6);
      expect(page().querySelector<HTMLInputElement>('input[name=width]')!.value).toBe('3');
      expect(button('Verwerfen')).toBeUndefined();
    });

    it('nimmt nur Größen von 1 bis 16', async () => {
      await open('/games/admin/maps/edit/Furt');

      await type('width', '17');
      expect(button('Größe übernehmen').disabled).toBe(true);
      await type('width', '0');
      expect(button('Größe übernehmen').disabled).toBe(true);
      await type('width', '3');
      expect(button('Größe übernehmen').disabled).toBe(true);
      await type('width', '16');
      expect(button('Größe übernehmen').disabled).toBe(false);
    });

    it('füllt nach Rückfrage alles mit dem gewählten Gelände', async () => {
      const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
      await open('/games/admin/maps/edit/Furt');

      await click('Straße');
      await click('Alles mit Straße füllen');

      expect(confirm).toHaveBeenCalledWith(
        'Alle Felder mit Straße füllen? Höhen und Siegfelder gehen dabei verloren.',
      );
      expect(cells().map((b) => b.getAttribute('aria-label')?.split(': ')[1])).toEqual(Array(6).fill('Straße'));
    });

    it('löscht die Karte nach Rückfrage und kehrt zur Liste zurück', async () => {
      const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
      await open('/games/admin/maps/edit/Furt');

      await click('Löschen');

      expect(confirm).toHaveBeenCalledWith('Karte „Furt“ wirklich löschen?');
      expect(api.deleteMap).toHaveBeenCalledWith('Furt');
      expect(url()).toBe('/games/admin/maps');
    });

    it('löscht nichts, wenn die Rückfrage abgelehnt wird', async () => {
      vi.spyOn(window, 'confirm').mockReturnValue(false);
      await open('/games/admin/maps/edit/Furt');

      await click('Löschen');

      expect(api.deleteMap).not.toHaveBeenCalled();
      expect(url()).toBe('/games/admin/maps/edit/Furt');
    });
  });
});
