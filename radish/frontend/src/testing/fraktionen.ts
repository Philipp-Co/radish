import {
  FactionArticle,
  FactionEquipment,
  FactionPage,
  FactionUnit,
  FactionWeapon,
} from '../app/core/api.service';
import { equipment, profile, unitType, weapon } from './catalog';

const NO_FLUFF = { text: '', image_id: null };

/** @brief Baut die Einheit "Trupp" (Id 100) ohne Text und Bild, die nichts tragen kann. */
export function factionUnit(overrides: Partial<FactionUnit> = {}): FactionUnit {
  return { ...unitType({ profiles: [profile()] }), ...NO_FLUFF, weapon_ids: [], equipment_ids: [], ...overrides };
}

/** @brief Baut die Waffe "Gewehr" (Id 1000) ohne Text und Bild. */
export function factionWeapon(overrides: Partial<FactionWeapon> = {}): FactionWeapon {
  return { ...weapon(), ...NO_FLUFF, ...overrides };
}

/** @brief Baut den Gegenstand "Helm" (Id 2000) ohne Text und Bild. */
export function factionEquipment(overrides: Partial<FactionEquipment> = {}): FactionEquipment {
  return { ...equipment(), ...NO_FLUFF, ...overrides };
}

/** @brief Baut die Fraktion "Menschen" ohne Text, Banner und Arsenal. */
export function factionPage(overrides: Partial<FactionPage> = {}): FactionPage {
  return { name: 'Menschen', ...NO_FLUFF, units: [], weapons: [], equipment: [], ...overrides };
}

/** @brief Baut den Artikel 7 zur Fraktion "Menschen" selbst, ohne Bild. */
export function factionArticle(overrides: Partial<FactionArticle> = {}): FactionArticle {
  return { id: 7, kind: 'faction', faction: 'Menschen', name: '', text: 'Zäh und viele.', image_id: null, ...overrides };
}
