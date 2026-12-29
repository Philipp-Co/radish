import { EntityProfile, EquipmentModifiers, Weapon } from './api.service';

type ProfileStat = 'health' | 'armor' | 'toughness' | 'strength' | 'accuracy';
type WeaponStat = 'shots' | 'strength' | 'min_range' | 'max_range' | 'armor_penetration';

/** Reichweite als Spanne, z.B. "6–72"; ohne Mindestreichweite nur "24". */
export function rangeLabel(weapon: Pick<Weapon, 'min_range' | 'max_range'>): string {
  return weapon.min_range > 0 ? `${weapon.min_range}–${weapon.max_range}` : `${weapon.max_range}`;
}

function modifierSum(items: EquipmentModifiers[], modifier: keyof EquipmentModifiers): number {
  return items.reduce((sum, item) => sum + item[modifier], 0);
}

/** Ein Wert fuer die Anzeige: Kuerzel, Endwert und die Aenderung durch Ausruestung. */
export interface StatCell {
  short: string;
  label: string;
  value: string;
  delta: number;
}

const PROFILE_STATS: { key: ProfileStat; short: string; label: string; modifier: keyof EquipmentModifiers }[] = [
  { key: 'health', short: 'LP', label: 'Lebenspunkte', modifier: 'health_modifier' },
  { key: 'armor', short: 'RP', label: 'Rüstungspunkte', modifier: 'armor_modifier' },
  { key: 'toughness', short: 'WI', label: 'Widerstand', modifier: 'toughness_modifier' },
  { key: 'strength', short: 'ST', label: 'Stärke', modifier: 'strength_modifier' },
  { key: 'accuracy', short: 'TS', label: 'Treffsicherheit', modifier: 'accuracy_modifier' },
];

/**
 * Die Werte des Profils mit allen Modifikatoren der Ausruestung; kein Wert
 * faellt unter 0. Dieselben Regeln wie beim Spielstart im Backend
 * (radish/backend/api/domain/equipment_modifiers.py) -- gespielt wird mit
 * dessen Werten.
 */
export function profileStatCells(profile: Pick<EntityProfile, ProfileStat>, items: EquipmentModifiers[]): StatCell[] {
  return PROFILE_STATS.map(({ key, short, label, modifier }) => {
    const value = Math.max(0, profile[key] + modifierSum(items, modifier));
    return { short, label, value: `${value}`, delta: value - profile[key] };
  });
}

/**
 * Eine Waffe mit den weapon_*-Modifikatoren der Ausruestung ihres Traegers.
 * Kein Wert faellt unter 0, die Maximalreichweite nicht unter die
 * Mindestreichweite.
 */
export function modifiedWeapon<T extends Pick<Weapon, WeaponStat>>(weapon: T, items: EquipmentModifiers[]): T {
  return {
    ...weapon,
    shots: Math.max(0, weapon.shots + modifierSum(items, 'weapon_shots_modifier')),
    strength: Math.max(0, weapon.strength + modifierSum(items, 'weapon_strength_modifier')),
    max_range: Math.max(weapon.min_range, weapon.max_range + modifierSum(items, 'weapon_range_modifier')),
    armor_penetration: Math.max(
      0,
      weapon.armor_penetration + modifierSum(items, 'weapon_armor_penetration_modifier'),
    ),
  };
}

/** Die Werte einer Waffe mit der Ausruestung ihres Traegers, als einzelne Zellen. */
export function weaponStatCells(weapon: Pick<Weapon, WeaponStat>, items: EquipmentModifiers[]): StatCell[] {
  const modified = modifiedWeapon(weapon, items);
  return [
    { short: 'S', label: 'Schüsse', value: `${modified.shots}`, delta: modified.shots - weapon.shots },
    { short: 'ST', label: 'Stärke', value: `${modified.strength}`, delta: modified.strength - weapon.strength },
    {
      short: 'RW',
      label: 'Reichweite',
      value: rangeLabel(modified),
      delta: modified.max_range - weapon.max_range,
    },
    {
      short: 'DK',
      label: 'Durchschlagskraft',
      value: `${modified.armor_penetration}`,
      delta: modified.armor_penetration - weapon.armor_penetration,
    },
  ];
}

/** Die Modifikatoren eines Gegenstands in Kurzform, z.B. "RP +1 · S −1"; "" ohne. */
export function modifierSummary(item: EquipmentModifiers): string {
  const parts: [string, number][] = [
    ...PROFILE_STATS.map(({ short, modifier }): [string, number] => [short, item[modifier]]),
    ['Waffen S', item.weapon_shots_modifier],
    ['Waffen ST', item.weapon_strength_modifier],
    ['Waffen RW', item.weapon_range_modifier],
    ['Waffen DK', item.weapon_armor_penetration_modifier],
  ];
  return parts
    .filter(([, value]) => value !== 0)
    .map(([short, value]) => `${short} ${value > 0 ? '+' : '−'}${Math.abs(value)}`)
    .join(' · ');
}
