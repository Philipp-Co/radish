import { AdminMap } from '../app/core/api.service';

/*
 * Testdaten fuer die Kartenseiten im Adminbereich: eine kleine Karte, drei
 * Felder breit und zwei hoch -- oben Wiese, Wald auf einem Huegel und eine
 * Furt, unten eine Strasse als Siegfeld, Wiese und ein Feld ohne Gelaende.
 * Ein Test ueberschreibt nur, worauf es ihm ankommt.
 */
export function adminMap(overrides: Partial<AdminMap> = {}): AdminMap {
  return {
    name: 'Furt',
    width: 3,
    height: 2,
    rows: [
      ['meadow', 'forest', 'water_shallow'],
      ['road', 'meadow', 'void'],
    ],
    heights: [
      [0, 2, 0],
      [1, 0, 0],
    ],
    victory_tiles: [{ x: 0, y: 1 }],
    ...overrides,
  };
}
