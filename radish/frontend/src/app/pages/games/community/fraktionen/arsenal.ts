import {
  EntityProfile,
  FactionArticle,
  FactionArticleKind,
  FactionFluff,
  FactionPage,
  FactionUnit,
  FactionWeapon,
  WEAPON_CLASS_LABELS,
} from '../../../../core/api.service';
import { StatCell, modifierSummary, profileStatCells, weaponStatCells } from '../../../../core/unit-stats';

/** Mit festem Leerzeichen davor: Beim Umbruch beginnt so keine Zeile mit dem Punkt. */
const SEPARATOR = '\u00a0· ';

/** @brief Wozu ein Artikel gehoert, ohne die Fraktion; name ist bei der Fraktion selbst leer. */
export type ArticleRef = Pick<FactionArticle, 'kind' | 'name'>;

/** @brief Eine Zeile des Inhaltsverzeichnisses; anchor ist die Id des Sprungziels. */
export interface ContentsItem {
  anchor: string;
  label: string;
  children: ContentsItem[];
}

/** @brief Eine Zeile der Profiltabelle einer Einheit. */
export interface ProfileRow {
  id: number;
  name: string;
  stats: StatCell[];
  slots: string;
  count: string;
  cost: number;
}

/** @brief Eine Waffe oder ein Gegenstand, fertig fuer die Anzeige. */
export interface ArsenalEntry {
  anchor: string;
  /** Womit der Artikel dazu gefunden wird. */
  ref: ArticleRef;
  fluff: FactionFluff;
  /** Klasse einer Waffe; bei Ausruestung leer. */
  weaponClass: string;
  /** Die Werte einer Waffe; bei Ausruestung leer. */
  stats: StatCell[];
  /** Besonderheiten einer Waffe oder die Wirkung eines Gegenstands; leer ohne. */
  effect: string;
  cost: number;
}

/** @brief Eine Einheit mit allem, was sie tragen kann, fertig fuer die Anzeige. */
export interface UnitEntry {
  anchor: string;
  ref: ArticleRef;
  unit: FactionUnit;
  facts: string;
  profiles: ProfileRow[];
  weapons: ArsenalEntry[];
  equipment: ArsenalEntry[];
}

/** @brief Ob beide denselben Artikel meinen. */
export function sameArticle(one: ArticleRef, other: ArticleRef): boolean {
  return one.kind === other.kind && one.name === other.name;
}

/**
 * @brief Das Inhaltsverzeichnis der Seite einer Fraktion.
 *
 * @return Beschreibung, Einheiten mit jeder einzelnen, Waffen und Ausruestung; was leer ist, fehlt.
 */
export function contentsOf(page: FactionPage): ContentsItem[] {
  const units = page.units.map(({ id, name }) => ({ anchor: `einheit-${id}`, label: name, children: [] }));
  return [
    ...sectionIf(page.text !== '', 'beschreibung', 'Beschreibung'),
    ...sectionIf(units.length > 0, 'einheiten', 'Einheiten', units),
    ...sectionIf(page.weapons.length > 0, 'waffen', 'Waffen'),
    ...sectionIf(page.equipment.length > 0, 'ausruestung', 'Ausrüstung'),
  ];
}

function sectionIf(shown: boolean, anchor: string, label: string, children: ContentsItem[] = []): ContentsItem[] {
  return shown ? [{ anchor, label, children }] : [];
}

/** @brief Alle Waffen der Fraktion in der Reihenfolge des Katalogs. */
export function weaponEntries(page: FactionPage): ArsenalEntry[] {
  return page.weapons.map((weapon) => ({
    anchor: `waffe-${weapon.id}`,
    ref: { kind: 'weapon', name: weapon.name },
    fluff: weapon,
    weaponClass: WEAPON_CLASS_LABELS[weapon.weapon_class],
    stats: weaponStatCells(weapon, []),
    effect: weaponTraits(weapon),
    cost: weapon.cost,
  }));
}

function weaponTraits(weapon: FactionWeapon): string {
  const traits = [weapon.requires_preparation && 'Vorbereitung', weapon.indirect_fire && 'Indirekt'];
  return traits.filter(Boolean).join(SEPARATOR);
}

/** @brief Die ganze Ausruestung der Fraktion in der Reihenfolge des Katalogs. */
export function equipmentEntries(page: FactionPage): ArsenalEntry[] {
  return page.equipment.map((item) => ({
    anchor: `gegenstand-${item.id}`,
    ref: { kind: 'equipment', name: item.name },
    fluff: item,
    weaponClass: '',
    stats: [],
    effect: modifierSummary(item),
    cost: item.cost,
  }));
}

/** @brief Alle Einheiten der Fraktion, je mit den Waffen und Gegenstaenden, die eines ihrer Profile tragen kann. */
export function unitEntries(page: FactionPage): UnitEntry[] {
  const weapons = weaponEntries(page);
  const equipment = equipmentEntries(page);
  return page.units.map((unit) => ({
    anchor: `einheit-${unit.id}`,
    ref: { kind: 'unit', name: unit.name },
    unit,
    facts: unitFacts(unit),
    profiles: unit.profiles.map(profileRow),
    weapons: weapons.filter((_, index) => unit.weapon_ids.includes(page.weapons[index].id)),
    equipment: equipment.filter((_, index) => unit.equipment_ids.includes(page.equipment[index].id)),
  }));
}

function unitFacts(unit: FactionUnit): string {
  const facts = [
    `Größe ${range(unit.min_entities, unit.max_entities)}`,
    `Bewegung ${unit.movement}`,
    `Sicht ${unit.sight_range} Felder`,
    unit.transport_capacity > 0 && `Transport ${unit.transport_capacity}`,
    unit.can_capture_objectives ? 'Kann Ziele einnehmen' : 'Kann keine Ziele einnehmen',
  ];
  return facts.filter(Boolean).join(SEPARATOR);
}

function profileRow(profile: EntityProfile): ProfileRow {
  return {
    id: profile.id,
    name: profile.name,
    stats: profileStatCells(profile, []),
    slots: slotSummary(profile),
    count: range(profile.min_count, profile.max_count),
    cost: profile.cost,
  };
}

function slotSummary(profile: EntityProfile): string {
  const slots: [number, string][] = [
    [profile.weapon_slots, WEAPON_CLASS_LABELS.standard],
    [profile.heavy_weapon_slots, WEAPON_CLASS_LABELS.heavy],
    [profile.super_heavy_weapon_slots, WEAPON_CLASS_LABELS.super_heavy],
    [profile.equipment_slots, 'Ausrüstung'],
  ];
  const filled = slots.filter(([count]) => count > 0).map(([count, label]) => `${count}× ${label}`);
  return filled.join(SEPARATOR) || '–';
}

function range(min: number, max: number): string {
  return min === max ? `${min}` : `${min}–${max}`;
}

/** @brief Die Kuerzel, die in den Tabellen dieser Fraktion vorkommen, je einmal mit ihrer Bedeutung. */
export function statLegend(page: FactionPage): StatCell[] {
  const profiles = page.units.flatMap((unit) => unit.profiles).slice(0, 1);
  const cells = [
    ...profiles.flatMap((profile) => profileStatCells(profile, [])),
    ...page.weapons.slice(0, 1).flatMap((weapon) => weaponStatCells(weapon, [])),
  ];
  return cells.filter((cell, index) => cells.findIndex(({ short }) => short === cell.short) === index);
}

const ENTRIES_OF_KIND: Record<FactionArticleKind, (page: FactionPage) => { name: string }[]> = {
  faction: () => [{ name: '' }],
  unit: (page) => page.units,
  weapon: (page) => page.weapons,
  equipment: (page) => page.equipment,
};

/**
 * @brief Findet Artikel, die auf keiner Seite erscheinen, z.B. nach einer Umbenennung im Armeekatalog.
 *
 * @param articles Artikel beliebiger Fraktionen.
 * @param pages Die Seiten aller Fraktionen des Armeekatalogs.
 * @return Die Artikel, zu deren Fraktion, Art und Namen der Katalog nichts enthaelt.
 */
export function orphanedArticles(articles: FactionArticle[], pages: FactionPage[]): FactionArticle[] {
  return articles.filter((article) => {
    const page = pages.find(({ name }) => name === article.faction);
    return !page || !ENTRIES_OF_KIND[article.kind](page).some(({ name }) => name === article.name);
  });
}
