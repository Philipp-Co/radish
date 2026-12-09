import { Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';

import {
  EntityProfile,
  Equipment,
  SpeciesCatalog,
  UnitType,
  WEAPON_CLASS_LABELS,
  Weapon,
  WeaponClass,
} from '../../../../core/api.service';
import {
  DraftEntity,
  DraftUnit,
  ENTITY_WEAPON_CLASSES,
  StatCell,
  applyProfile,
  emptyEntity,
  entityCost,
  mayCarry,
  equipmentOf,
  modifierSummary,
  profileOf,
  profileStatCells,
  profileWithRoom,
  unitCost,
  unitProblems,
  unitWeaponCount,
  weaponStatCells,
  weaponStats,
  weaponsOfClass,
} from './army-draft';

/**
 * Detailansicht einer Einheit im Armee-Editor (siehe ArmyEditComponent,
 * ?unit=<Index>): Anzahl der Entitaeten und je Entitaet eine Tabellenzeile
 * mit Profil und Slots -- auch schwere und super-schwere Waffen traegt eine
 * einzelne Entitaet. Arbeitet direkt auf dem DraftUnit der
 * Elternkomponente -- gespeichert wird erst dort, fuer die ganze Armee.
 */
@Component({
  selector: 'app-unit-detail',
  imports: [FormsModule],
  template: `
    <div>
      <div class="list-header">
        <h3>{{ index + 1 }}. {{ type.name }}</h3>
        <button class="secondary" (click)="back.emit()">← Übersicht</button>
      </div>
      <div class="entry-meta">
        {{ cost() }} Punkte · Bewegung {{ type.movement }} · Sicht {{ type.sight_range }} Felder
        @if (type.transport_capacity > 0) {
          · transportiert bis zu {{ type.transport_capacity }}
          {{ type.transport_capacity === 1 ? 'Einheit' : 'Einheiten' }}
        }
        @if (type.can_capture_objectives) {
          · kann Ziele einnehmen
        }
      </div>
    </div>

    @for (problem of problems(); track problem) {
      <p class="error hint">⚠ {{ problem }}</p>
    }

    <div class="unit-settings">
      @if (limitedClasses().length > 0) {
        <div class="limits">
          @for (weaponClass of limitedClasses(); track weaponClass.weaponClass) {
            <span
              class="limit"
              [class.over]="usedOf(weaponClass) > (weaponClass.unitLimit(type) ?? 0)"
            >
              {{ weaponClass.label }}n: {{ usedOf(weaponClass) }} / {{ weaponClass.unitLimit(type) }}
            </span>
          }
        </div>
      }
      <div class="count">
        <span class="muted">Entitäten ({{ type.min_entities }}–{{ type.max_entities }})</span>
        <div class="stepper">
          <button
            class="secondary"
            [disabled]="unit.entities.length <= type.min_entities"
            (click)="removeEntity(unit.entities.length - 1)"
          >
            −
          </button>
          <strong>{{ unit.entities.length }}</strong>
          <button
            class="secondary"
            [disabled]="unit.entities.length >= type.max_entities"
            (click)="addEntity()"
          >
            +
          </button>
        </div>
      </div>
    </div>

    <ol class="entry-list entities">
      @for (entity of unit.entities; track entity; let i = $index) {
        <li class="entity">
          <div class="entity-head">
            <div class="entry-info">
              <span class="entry-meta">Entität {{ i + 1 }} · {{ entityCost(entity) }} P</span>
              <select
                aria-label="Profil"
                [ngModel]="entity.profileId"
                (ngModelChange)="changeProfile(entity, $event)"
              >
                @for (profile of type.profiles; track profile.id) {
                  <option [ngValue]="profile.id">{{ profile.name }}</option>
                }
              </select>
              @if (profile(entity); as p) {
                <div class="muted stats">
                  @for (cell of profileStats(entity, p); track cell.short) {
                    <span [class]="deltaClass(cell)" [title]="cellTitle(cell)">
                      {{ cell.short }} {{ cell.value }}
                    </span>
                  }
                </div>
              }
            </div>
            <div class="entry-actions">
              @if (sameProfileCount(entity) > 1) {
                <button
                  class="secondary small"
                  [title]="'Ausstattung auf alle ' + profile(entity)?.name + ' übertragen'"
                  (click)="copyToSameProfile(entity)"
                >
                  ⇉ alle
                </button>
              }
              <button
                class="secondary small"
                title="Entität entfernen"
                [disabled]="unit.entities.length <= type.min_entities"
                (click)="removeEntity(i)"
              >
                ✕
              </button>
            </div>
          </div>

          <div class="slots">
            @for (weaponClass of weaponClasses; track weaponClass.weaponClass) {
              @for (slot of weaponClass.ids(entity); track $index; let s = $index) {
                <div class="slot">
                  <span class="slot-label">{{ weaponClass.label }}</span>
                  <select
                    [attr.aria-label]="weaponClass.label"
                    [(ngModel)]="weaponClass.ids(entity)[s]"
                    [class.heavy]="weaponClass.weaponClass !== 'standard'"
                  >
                    <option [ngValue]="null">– leer –</option>
                    @for (weapon of weaponOptions(entity, weaponClass.weaponClass, weaponClass.ids(entity)[s]); track weapon.id) {
                      <option [ngValue]="weapon.id">{{ weapon.name }} · {{ weapon.cost }} P</option>
                    }
                  </select>
                  @if (weaponById(weaponClass.ids(entity)[s]); as weapon) {
                    <div class="muted stats">
                      @for (cell of weaponStats(entity, weapon); track cell.short) {
                        <span [class]="deltaClass(cell)" [title]="cellTitle(cell)">
                          {{ cell.short }} {{ cell.value }}
                        </span>
                      }
                    </div>
                  }
                </div>
              }
            }
            @for (slot of entity.equipmentIds; track $index; let s = $index) {
              <div class="slot">
                <span class="slot-label">Ausrüstung</span>
                <select aria-label="Ausrüstung" [(ngModel)]="entity.equipmentIds[s]">
                  <option [ngValue]="null">– leer –</option>
                  @for (item of equipmentOptions(entity, s); track item.id) {
                    <option [ngValue]="item.id">{{ item.name }} · {{ item.cost }} P</option>
                  }
                </select>
              </div>
            }
            @if (!hasWeaponSlots(entity) && entity.equipmentIds.length === 0) {
              <span class="muted">Keine Waffen oder Ausrüstung wählbar.</span>
            }
          </div>
        </li>
      }
    </ol>

    @if (species.weapons.length > 0) {
      <details>
        <summary class="muted">Waffenwerte</summary>
        <table class="reference">
          @for (group of weaponGroups(); track group.label) {
            <tbody>
              <tr>
                <th colspan="3">{{ group.label }}</th>
              </tr>
              @for (weapon of group.weapons; track weapon.id) {
                <tr>
                  <td>{{ weapon.name }}</td>
                  <td class="muted">{{ stats(weapon) }}</td>
                  <td class="num">{{ weapon.cost }} P</td>
                </tr>
              }
            </tbody>
          }
        </table>
        <p class="muted hint">
          S = Schüsse, ST = Stärke, RW = Reichweite (min–max), DK = Durchschlagskraft
        </p>
      </details>
    }

    @if (species.equipment.length > 0) {
      <details>
        <summary class="muted">Ausrüstungswerte</summary>
        <table class="reference">
          <tbody>
            @for (item of species.equipment; track item.id) {
              <tr>
                <td>{{ item.name }}</td>
                <td class="muted">{{ modifiers(item) || 'keine Änderung' }}</td>
                <td class="num">{{ item.cost }} P</td>
              </tr>
            }
          </tbody>
        </table>
        <p class="muted hint">
          Ausrüstung ändert die Werte ihres Trägers; „Waffen“ gilt für jede seiner Waffen.
          Gewählt werden kann nur, was das Profil tragen darf, jeder Gegenstand einmal.
        </p>
      </details>
    }

    <div class="footer">
      <button class="secondary danger" (click)="remove.emit()">Einheit entfernen</button>
      <button (click)="back.emit()">Fertig</button>
    </div>
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      /* Kopf wie jeder Kartenkopf (.list-header in styles.css): links die
         Einheit, rechts der Weg zurueck, darunter Punkte und Werte. */
      .list-header h3 {
        margin: 0 0 0.25rem;
        font-size: 1.05rem;
      }
      @media (max-width: 480px) {
        .list-header h3 {
          font-size: 0.95rem;
        }
      }
      .hint {
        font-size: 0.8rem;
        margin: 0;
      }
      .unit-settings {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 1rem;
        flex-wrap: wrap;
      }
      label,
      .count {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .stepper {
        display: flex;
        align-items: center;
        gap: 0.6rem;
      }
      .stepper button {
        padding: 0.3rem 0.75rem;
      }
      /* Entitaeten nach dem gemeinsamen Schema (.entry-*): oben Profil,
         Punkte und Aktionen, darunter die Waffen- und Ausruestungsplaetze --
         nebeneinander, soweit die Breite reicht, auf Handys untereinander. */
      .entity {
        padding: 0.6rem 0;
        border-bottom: 1px solid var(--border, #2a2a30);
      }
      .entity-head {
        display: flex;
        align-items: flex-start;
        gap: 0.75rem;
      }
      .slots {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr));
        gap: 0.5rem 0.75rem;
        margin-top: 0.5rem;
      }
      .entities select {
        display: block;
        width: 100%;
        min-width: 0;
        font-size: 0.8rem;
        padding: 0.25rem 0.35rem;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.85rem;
      }
      th {
        text-align: left;
        color: var(--text-dim, #8a8a92);
        font-weight: 600;
        padding: 0.35rem 0.3rem;
        border-bottom: 1px solid var(--border, #2a2a30);
      }
      td {
        padding: 0.4rem 0.3rem;
        border-bottom: 1px solid var(--border, #2a2a30);
        vertical-align: top;
      }
      .limits {
        display: flex;
        flex-direction: column;
        gap: 0.2rem;
        font-size: 0.85rem;
      }
      .limit.over {
        color: var(--danger, #d97a7a);
      }
      .slot-label {
        display: block;
        font-size: 0.7rem;
        color: var(--text-dim, #8a8a92);
      }
      select.heavy {
        border-color: var(--accent, #5fb9a3);
      }
      .stats {
        font-size: 0.75rem;
        white-space: nowrap;
        display: flex;
        flex-wrap: wrap;
        gap: 0 0.4rem;
        margin-top: 0.2rem;
      }
      /* Durch Ausruestung geaendert: besser bzw. schlechter als im Katalog. */
      .stats .up {
        color: var(--accent, #5fb9a3);
        font-weight: 600;
      }
      .stats .down {
        color: var(--danger, #d97a7a);
        font-weight: 600;
      }
      .num {
        text-align: right;
        white-space: nowrap;
      }
      button.small {
        padding: 0.2rem 0.45rem;
        font-size: 0.75rem;
      }
      details summary {
        cursor: pointer;
        font-size: 0.85rem;
      }
      .reference td {
        border-bottom: none;
        padding: 0.2rem 0.3rem;
      }
      .reference th {
        padding-top: 0.6rem;
        border-bottom: none;
      }
      .footer {
        display: flex;
        justify-content: space-between;
      }
      .danger {
        color: var(--danger, #d97a7a);
      }
    `,
  ],
})
export class UnitDetailComponent {
  @Input({ required: true }) species!: SpeciesCatalog;
  @Input({ required: true }) type!: UnitType;
  @Input({ required: true }) unit!: DraftUnit;
  @Input({ required: true }) index!: number;

  @Output() readonly back = new EventEmitter<void>();
  @Output() readonly remove = new EventEmitter<void>();

  /** Katalogwerte einer Waffe, fuer die Referenz "Waffenwerte". */
  readonly stats = weaponStats;
  readonly weaponClasses = ENTITY_WEAPON_CLASSES;

  cost(): number {
    return unitCost(this.species, this.type, this.unit);
  }

  problems(): string[] {
    return unitProblems(this.species, this.type, this.unit);
  }

  profile(entity: DraftEntity) {
    return profileOf(this.type, entity.profileId);
  }

  /** Die Profilwerte mit der Ausruestung der Entitaet. */
  profileStats(entity: DraftEntity, profile: EntityProfile): StatCell[] {
    return profileStatCells(profile, equipmentOf(this.species, entity));
  }

  /** Die Werte einer Waffe der Entitaet mit deren Ausruestung. */
  weaponStats(entity: DraftEntity, weapon: Weapon): StatCell[] {
    return weaponStatCells(weapon, equipmentOf(this.species, entity));
  }

  weaponById(id: number | null): Weapon | undefined {
    return this.species.weapons.find((weapon) => weapon.id === id);
  }

  deltaClass(cell: StatCell): string {
    return cell.delta > 0 ? 'up' : cell.delta < 0 ? 'down' : '';
  }

  cellTitle(cell: StatCell): string {
    if (cell.delta === 0) {
      return cell.label;
    }
    return `${cell.label}: ${cell.delta > 0 ? '+' : '−'}${Math.abs(cell.delta)} durch Ausrüstung`;
  }

  /**
   * Was in Ausruestungsslot "slot" waehlbar ist: was das Profil tragen darf
   * und nicht schon in einem anderen Slot steckt. Der aktuelle Gegenstand
   * bleibt in der Liste, auch wenn er nicht (mehr) erlaubt ist -- das meldet
   * unitProblems, statt ihn still zu leeren.
   */
  equipmentOptions(entity: DraftEntity, slot: number): Equipment[] {
    const profile = this.profile(entity);
    const current = entity.equipmentIds[slot];
    const elsewhere = entity.equipmentIds.filter((id, index) => index !== slot && id !== null);
    return this.species.equipment.filter(
      (item) =>
        item.id === current ||
        (!elsewhere.includes(item.id) && profile !== undefined && mayCarry(item, this.type, profile)),
    );
  }

  modifiers(item: Equipment): string {
    return modifierSummary(item);
  }

  entityCost(entity: DraftEntity): number {
    return entityCost(this.species, this.type, entity);
  }

  /**
   * Was in einem Waffenslot der Klasse waehlbar ist: was das Profil fuehren
   * darf. Die gewaehlte Waffe (current) bleibt in der Liste, auch wenn sie
   * nicht (mehr) erlaubt ist -- das meldet unitProblems, statt sie still zu leeren.
   */
  weaponOptions(entity: DraftEntity, weaponClass: WeaponClass, current: number | null): Weapon[] {
    const profile = this.profile(entity);
    return weaponsOfClass(this.species, weaponClass).filter(
      (weapon) =>
        weapon.id === current || (profile !== undefined && mayCarry(weapon, this.type, profile)),
    );
  }

  /** Waffen der Spezies nach Klasse, fuer die Referenz "Waffenwerte". */
  weaponGroups(): { label: string; weapons: Weapon[] }[] {
    return (Object.keys(WEAPON_CLASS_LABELS) as WeaponClass[])
      .map((weaponClass) => ({
        label: WEAPON_CLASS_LABELS[weaponClass],
        weapons: weaponsOfClass(this.species, weaponClass),
      }))
      .filter((group) => group.weapons.length > 0);
  }

  addEntity(): void {
    if (this.unit.entities.length < this.type.max_entities) {
      this.unit.entities.push(emptyEntity(profileWithRoom(this.type, this.unit)));
    }
  }

  removeEntity(index: number): void {
    if (this.unit.entities.length > this.type.min_entities) {
      this.unit.entities.splice(index, 1);
    }
  }

  /** Profilwechsel: Slots an das neue Profil anpassen, Belegtes bleibt soweit moeglich. */
  changeProfile(entity: DraftEntity, profileId: number): void {
    const profile = profileOf(this.type, profileId);
    if (!profile) {
      return;
    }
    applyProfile(entity, profile);
  }

  /** Die schweren Klassen, fuer die der Einheitentyp eine Hoechstzahl setzt. */
  limitedClasses() {
    return ENTITY_WEAPON_CLASSES.filter((weaponClass) => weaponClass.unitLimit(this.type) !== null);
  }

  usedOf(weaponClass: (typeof ENTITY_WEAPON_CLASSES)[number]): number {
    return unitWeaponCount(this.unit, weaponClass);
  }

  hasWeaponSlots(entity: DraftEntity): boolean {
    return ENTITY_WEAPON_CLASSES.some((weaponClass) => weaponClass.ids(entity).length > 0);
  }

  sameProfileCount(entity: DraftEntity): number {
    return this.unit.entities.filter((other) => other.profileId === entity.profileId).length;
  }

  /** Waffen und Ausruestung dieser Entitaet auf alle mit demselben Profil kopieren. */
  copyToSameProfile(source: DraftEntity): void {
    for (const entity of this.unit.entities) {
      if (entity !== source && entity.profileId === source.profileId) {
        for (const weaponClass of ENTITY_WEAPON_CLASSES) {
          weaponClass.setIds(entity, [...weaponClass.ids(source)]);
        }
        entity.equipmentIds = [...source.equipmentIds];
      }
    }
  }
}
