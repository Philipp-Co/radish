import { Component, inject } from '@angular/core';

import { ApiService } from '../../../../core/api.service';
import { NumberedEntriesComponent, NumberedEntrySource } from './numbered-entries.component';
import { RulesIntroComponent } from './rules-intro.component';

/**
 * @brief Die Regelseite des Forums unter /games/community/forum/regeln: ein freier Text, die Regeln und die Konsequenzen.
 *
 * Regeln und Konsequenzen sind zwei unabhaengige, gleich aufgebaute Listen.
 */
@Component({
  selector: 'app-rules',
  imports: [NumberedEntriesComponent, RulesIntroComponent],
  template: `
    <app-rules-intro />

    <h2>Regeln</h2>
    <app-numbered-entries [source]="rules" />

    <h2 class="next">Konsequenzen</h2>
    <app-numbered-entries [source]="consequences" />
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      h2 {
        margin: 0;
        font-size: 1.5rem;
        overflow-wrap: anywhere;
      }
      .next {
        margin-top: 1.25rem;
      }
    `,
  ],
})
export class RulesComponent {
  private readonly api = inject(ApiService);

  protected readonly rules: NumberedEntrySource = {
    singular: 'Regel',
    plural: 'Regeln',
    list: () => this.api.listForumRules(),
    create: (input) => this.api.createForumRule(input),
    update: (id, input) => this.api.updateForumRule(id, input),
    remove: (id) => this.api.deleteForumRule(id),
  };
  protected readonly consequences: NumberedEntrySource = {
    singular: 'Konsequenz',
    plural: 'Konsequenzen',
    list: () => this.api.listForumConsequences(),
    create: (input) => this.api.createForumConsequence(input),
    update: (id, input) => this.api.updateForumConsequence(id, input),
    remove: (id) => this.api.deleteForumConsequence(id),
  };
}
