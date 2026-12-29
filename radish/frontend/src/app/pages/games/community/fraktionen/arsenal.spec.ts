import { profile } from '../../../../../testing/catalog';
import {
  factionArticle,
  factionEquipment,
  factionPage,
  factionUnit,
  factionWeapon,
} from '../../../../../testing/fraktionen';
import { contentsOf, equipmentEntries, orphanedArticles, statLegend, unitEntries, weaponEntries } from './arsenal';

describe('arsenal', () => {
  const page = factionPage({
    text: 'Zäh und viele.',
    units: [
      factionUnit({ id: 1, name: 'Trupp', weapon_ids: [11], equipment_ids: [21] }),
      factionUnit({ id: 2, name: 'Panzer', weapon_ids: [12, 11], transport_capacity: 2, can_capture_objectives: false }),
    ],
    weapons: [
      factionWeapon({ id: 11, name: 'Gewehr' }),
      factionWeapon({ id: 12, name: 'Mörser', weapon_class: 'heavy', requires_preparation: true, indirect_fire: true }),
    ],
    equipment: [factionEquipment({ id: 21, name: 'Helm', armor_modifier: 1 })],
  });

  it('nennt im Inhaltsverzeichnis jede Einheit und laesst Leeres weg', () => {
    expect(contentsOf(page).map(({ label, children }) => [label, children.map(({ anchor }) => anchor)])).toEqual([
      ['Beschreibung', []],
      ['Einheiten', ['einheit-1', 'einheit-2']],
      ['Waffen', []],
      ['Ausrüstung', []],
    ]);
    expect(contentsOf(factionPage())).toEqual([]);
  });

  it('gibt jeder Einheit nur, was sie tragen kann, in der Reihenfolge des Katalogs', () => {
    const names = unitEntries(page).map(({ weapons, equipment }) =>
      [...weapons, ...equipment].map(({ ref }) => ref.name),
    );

    expect(names).toEqual([
      ['Gewehr', 'Helm'],
      ['Gewehr', 'Mörser'],
    ]);
  });

  it('fasst die Werte einer Einheit und die Slots ihrer Profile zusammen', () => {
    expect(unitEntries(page).map(({ facts }) => facts)).toEqual([
      'Größe 1–10\u00a0· Bewegung 4\u00a0· Sicht 6 Felder\u00a0· Kann Ziele einnehmen',
      'Größe 1–10\u00a0· Bewegung 4\u00a0· Sicht 6 Felder\u00a0· Transport 2\u00a0· Kann keine Ziele einnehmen',
    ]);

    const profiles = [
      profile({ id: 1, weapon_slots: 2, heavy_weapon_slots: 1, equipment_slots: 1, min_count: 1, max_count: 1 }),
      profile({ id: 2, weapon_slots: 0, equipment_slots: 0 }),
    ];
    const [entry] = unitEntries(factionPage({ units: [factionUnit({ profiles })] }));
    expect(entry.profiles.map(({ slots, count }) => [slots, count])).toEqual([
      ['2× Waffe\u00a0· 1× Schwere Waffe\u00a0· 1× Ausrüstung', '1'],
      ['–', '0–10'],
    ]);
  });

  it('nennt Besonderheiten von Waffen und die Wirkung von Ausruestung', () => {
    expect(weaponEntries(page).map(({ effect }) => effect)).toEqual(['', 'Vorbereitung\u00a0· Indirekt']);
    expect(equipmentEntries(page).map(({ effect }) => effect)).toEqual(['RP +1']);
  });

  it('erklaert jedes Kuerzel einmal und nur, wenn es vorkommt', () => {
    expect(statLegend(page).map(({ short }) => short)).toEqual(['LP', 'RP', 'WI', 'ST', 'TS', 'S', 'RW', 'DK']);
    expect(statLegend(factionPage())).toEqual([]);
  });

  it('findet Artikel, zu denen der Katalog nichts enthaelt', () => {
    const articles = [
      factionArticle({ id: 1 }),
      factionArticle({ id: 2, kind: 'unit', name: 'Trupp' }),
      factionArticle({ id: 3, kind: 'weapon', name: 'Trupp' }),
      factionArticle({ id: 4, kind: 'equipment', name: 'Helm' }),
      factionArticle({ id: 5, kind: 'unit', name: 'Stoßtrupp' }),
      factionArticle({ id: 6, faction: 'Orks' }),
    ];

    expect(orphanedArticles(articles, [page]).map(({ id }) => id)).toEqual([3, 5, 6]);
  });
});
