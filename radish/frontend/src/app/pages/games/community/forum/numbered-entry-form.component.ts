import { Component, EventEmitter, Input, OnInit, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';

import { FORUM_ENTRY_NUMBER_MAX, ForumNumberedEntry, ForumNumberedEntryInput } from '../../../../core/api.service';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { isEntryNumber } from './entry-number';
import { ENTRY_FIELDS } from './forum-fields';

/**
 * @brief Formular fuer eine neue oder vorhandene Regel oder Konsequenz des Forums, nur fuer Forum-Admins.
 *
 * Speichert selbst ueber store; schlaegt das fehl, z.B. weil die Nummer vergeben ist, bleiben die Eingaben stehen.
 */
@Component({
  selector: 'app-numbered-entry-form',
  imports: [FormsModule, TextFormComponent],
  template: `
    <app-text-form
      [heading]="entry ? label + ' ändern' : 'Neue ' + label"
      [fields]="fields"
      [values]="entry"
      [blocked]="!isEntryNumber(number())"
      [extraLabels]="{ number: 'Nummer' }"
      [store]="storeWithNumber"
      (saved)="saved.emit()"
      (cancelled)="cancelled.emit()"
    >
      <label>
        Nummer (1 bis {{ numberMax }})
        <input type="number" name="number" required min="1" [max]="numberMax" step="1" [(ngModel)]="number" />
      </label>
    </app-text-form>
  `,
  styles: [
    `
      label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
    `,
  ],
})
export class NumberedEntryFormComponent implements OnInit {
  /** @brief Der Eintrag, der geaendert wird; null fuer einen neuen. */
  @Input({ required: true }) entry!: ForumNumberedEntry | null;
  /** @brief Wie ein Eintrag in der Ueberschrift heisst, z.B. "Regel"; ein weibliches Wort. */
  @Input({ required: true }) label!: string;
  /** @brief Die Nummer, mit der das Formular eines neuen Eintrags beginnt. */
  @Input() suggestedNumber = 1;
  /** @brief Speichert die Eingabe und liefert den Eintrag, wie er dann gespeichert ist. */
  @Input({ required: true }) store!: (input: ForumNumberedEntryInput) => Observable<ForumNumberedEntry>;
  /** @brief Der Eintrag ist gespeichert. */
  @Output() readonly saved = new EventEmitter<void>();
  /** @brief Der Admin will nicht speichern. */
  @Output() readonly cancelled = new EventEmitter<void>();

  protected readonly fields = ENTRY_FIELDS;
  protected readonly numberMax = FORUM_ENTRY_NUMBER_MAX;
  protected readonly isEntryNumber = isEntryNumber;
  protected readonly number = signal<number | null>(null);
  protected readonly storeWithNumber = (texts: Omit<ForumNumberedEntryInput, 'number'>) =>
    this.store({ ...texts, number: Number(this.number()) });

  ngOnInit(): void {
    this.number.set(this.entry?.number ?? this.suggestedNumber);
  }
}
