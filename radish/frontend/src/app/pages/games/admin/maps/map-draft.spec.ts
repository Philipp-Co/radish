import { adminMap } from '../../../../../testing/admin-maps';
import {
  MapDraft,
  applyTool,
  blankDraft,
  draftFromMap,
  draftHeight,
  draftToInput,
  draftWidth,
  fillDraft,
  resizeDraft,
  sameMap,
  terrainColor,
} from './map-draft';

/** Die Typen einer Karte als Text, Zeile für Zeile -- liest sich in den Erwartungen leichter. */
function terrainRows(draft: MapDraft): string[] {
  return draft.cells.map((row) => row.map((cell) => cell.terrain).join(' '));
}

describe('map-draft', () => {
  it('beginnt eine neue Karte ganz aus einem Typ, flach und ohne Siegfelder', () => {
    const draft = blankDraft(3, 2, 'meadow');

    expect(draftToInput(draft)).toEqual({
      name: '',
      rows: [
        ['meadow', 'meadow', 'meadow'],
        ['meadow', 'meadow', 'meadow'],
      ],
      heights: [
        [0, 0, 0],
        [0, 0, 0],
      ],
      victory_tiles: [],
    });
    expect([draftWidth(draft), draftHeight(draft)]).toEqual([3, 2]);
  });

  it('gibt eine geladene Karte unverändert wieder zum Speichern', () => {
    const map = adminMap();

    expect(draftToInput(draftFromMap(map))).toEqual({
      name: map.name,
      rows: map.rows,
      heights: map.heights,
      victory_tiles: map.victory_tiles,
    });
  });

  it('schneidet den Namen beim Speichern zu', () => {
    const draft = { ...draftFromMap(adminMap()), name: '  Furt  ' };

    expect(draftToInput(draft).name).toBe('Furt');
  });

  it('malt Gelände auf ein Feld, Höhe und Siegfeld bleiben', () => {
    const draft = applyTool(draftFromMap(adminMap()), 0, 1, { kind: 'terrain', terrain: 'city' });

    expect(draft.cells[1][0]).toEqual({ terrain: 'city', z: 1, victory: true });
    expect(terrainRows(draft)).toEqual(['meadow forest water_shallow', 'city meadow void']);
  });

  it('Leere nimmt einem Feld Höhe und Siegfeld', () => {
    const draft = applyTool(draftFromMap(adminMap()), 0, 1, { kind: 'terrain', terrain: 'void' });

    expect(draft.cells[1][0]).toEqual({ terrain: 'void', z: 0, victory: false });
  });

  it('setzt die Höhe, nur nicht auf Leere', () => {
    let draft = applyTool(draftFromMap(adminMap()), 1, 1, { kind: 'height', z: 7 });
    expect(draft.cells[1][1].z).toBe(7);

    draft = applyTool(draft, 2, 1, { kind: 'height', z: 7 });
    expect(draft.cells[1][2].z).toBe(0);
  });

  it('schaltet Siegfelder um, nur nicht auf Leere', () => {
    let draft = applyTool(draftFromMap(adminMap()), 0, 1, { kind: 'victory' });
    expect(draft.cells[1][0].victory).toBe(false);

    draft = applyTool(draft, 1, 0, { kind: 'victory' });
    draft = applyTool(draft, 2, 1, { kind: 'victory' });
    expect(draftToInput(draft).victory_tiles).toEqual([{ x: 1, y: 0 }]);
  });

  it('liefert denselben Entwurf, wenn sich nichts ändert', () => {
    const draft = draftFromMap(adminMap());

    expect(applyTool(draft, 0, 0, { kind: 'terrain', terrain: 'meadow' })).toBe(draft);
    expect(applyTool(draft, 5, 5, { kind: 'terrain', terrain: 'city' })).toBe(draft);
  });

  it('lässt beim Vergrößern alles stehen und füllt mit dem gewählten Typ auf', () => {
    const draft = resizeDraft(draftFromMap(adminMap()), 4, 3, 'road');

    expect(terrainRows(draft)).toEqual([
      'meadow forest water_shallow road',
      'road meadow void road',
      'road road road road',
    ]);
    expect(draftToInput(draft).victory_tiles).toEqual([{ x: 0, y: 1 }]);
    expect(draft.cells[0][1].z).toBe(2);
  });

  it('lässt beim Verkleinern weg, was außerhalb liegt', () => {
    const draft = resizeDraft(draftFromMap(adminMap()), 2, 1, 'road');

    expect(terrainRows(draft)).toEqual(['meadow forest']);
    expect(draftToInput(draft).victory_tiles).toEqual([]);
  });

  it('füllt die ganze Karte mit einem Typ', () => {
    const draft = fillDraft(draftFromMap(adminMap()), 'mud');

    expect(terrainRows(draft)).toEqual(['mud mud mud', 'mud mud mud']);
    expect(draftToInput(draft).heights).toEqual([
      [0, 0, 0],
      [0, 0, 0],
    ]);
    expect(draftToInput(draft).victory_tiles).toEqual([]);
    expect(draft.name).toBe('Furt');
  });

  it('erkennt, ob zwei Entwürfe dieselbe Karte speichern', () => {
    const draft = draftFromMap(adminMap());

    expect(sameMap(draft, draftFromMap(adminMap()))).toBe(true);
    expect(sameMap(draft, applyTool(draft, 1, 1, { kind: 'height', z: 1 }))).toBe(false);
    expect(sameMap(draft, { ...draft, name: 'Steg' })).toBe(false);
  });

  it('färbt wie der Client, Unbekanntes magenta', () => {
    expect(terrainColor('meadow')).toBe('rgb(130, 190, 90)');
    expect(terrainColor('lava')).toBe('rgb(255, 0, 255)');
  });
});
