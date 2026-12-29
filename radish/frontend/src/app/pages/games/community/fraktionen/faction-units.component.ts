import { Component, Input } from '@angular/core';
import { RouterLink } from '@angular/router';

import { UnitEntry } from './arsenal';
import { EntryArticleComponent } from './entry-article.component';

/**
 * @brief Die Einheiten einer Fraktion als Karten: Werte, Profile und was sie tragen kann; ohne Einheiten nichts.
 *
 * Die Namen der Waffen und Gegenstaende springen zu ihrem Eintrag weiter unten auf der Seite.
 */
@Component({
  selector: 'app-faction-units',
  imports: [EntryArticleComponent, RouterLink],
  template: `
    @if (units.length > 0) {
      <h3 id="einheiten">Einheiten</h3>
    }
    @for (entry of units; track entry.anchor) {
      <article class="card" [id]="entry.anchor">
        <h4>{{ entry.ref.name }}</h4>
        <p class="muted">{{ entry.facts }}</p>
        <app-entry-article [ref]="entry.ref" [fluff]="entry.unit" />

        @if (entry.profiles.length > 0) {
          <h5>Profile</h5>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  @for (stat of entry.profiles[0].stats; track stat.short) {
                    <th [title]="stat.label">{{ stat.short }}</th>
                  }
                  <th>je Einheit</th>
                  <th>Punkte</th>
                  <th>Slots</th>
                </tr>
              </thead>
              <tbody>
                @for (profile of entry.profiles; track profile.id) {
                  <tr>
                    <td>{{ profile.name }}</td>
                    @for (stat of profile.stats; track stat.short) {
                      <td>{{ stat.value }}</td>
                    }
                    <td>{{ profile.count }}</td>
                    <td>{{ profile.cost }}</td>
                    <td class="slots">{{ profile.slots }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        } @else {
          <p class="muted">Noch keine Profile.</p>
        }

        @if (entry.weapons.length > 0) {
          <h5>Waffen</h5>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Klasse</th>
                  @for (stat of entry.weapons[0].stats; track stat.short) {
                    <th [title]="stat.label">{{ stat.short }}</th>
                  }
                  <th>Punkte</th>
                  <th>Besonderheiten</th>
                </tr>
              </thead>
              <tbody>
                @for (weapon of entry.weapons; track weapon.anchor) {
                  <tr>
                    <td><a [routerLink]="[]" [fragment]="weapon.anchor">{{ weapon.ref.name }}</a></td>
                    <td>{{ weapon.weaponClass }}</td>
                    @for (stat of weapon.stats; track stat.short) {
                      <td>{{ stat.value }}</td>
                    }
                    <td>{{ weapon.cost }}</td>
                    <td>{{ weapon.effect || '–' }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        } @else {
          <p class="muted">Trägt keine Waffen.</p>
        }

        @if (entry.equipment.length > 0) {
          <h5>Ausrüstung</h5>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Wirkung</th>
                  <th>Punkte</th>
                </tr>
              </thead>
              <tbody>
                @for (item of entry.equipment; track item.anchor) {
                  <tr>
                    <td><a [routerLink]="[]" [fragment]="item.anchor">{{ item.ref.name }}</a></td>
                    <td>{{ item.effect || '–' }}</td>
                    <td>{{ item.cost }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        } @else {
          <p class="muted">Trägt keine Ausrüstung.</p>
        }
      </article>
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      h3,
      h4,
      h5,
      p {
        margin: 0;
      }
      h4 {
        overflow-wrap: anywhere;
        hyphens: auto;
      }
      h5 {
        font-size: 0.85rem;
      }
      .card {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .table-wrap {
        overflow-x: auto;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.85rem;
      }
      th,
      td {
        padding: 0.4rem;
        border-bottom: 1px solid var(--button-hover);
        text-align: left;
        white-space: nowrap;
      }
      .slots {
        min-width: 10rem;
        white-space: normal;
      }
      th {
        color: var(--heading);
        font-weight: 600;
      }
    `,
  ],
})
export class FactionUnitsComponent {
  /** @brief Die Einheiten in der Reihenfolge, in der sie erscheinen. */
  @Input({ required: true }) units!: UnitEntry[];
}
