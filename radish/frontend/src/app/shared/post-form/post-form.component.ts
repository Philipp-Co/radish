import { Component, EventEmitter, Input, OnInit, Output } from '@angular/core';
import { Observable } from 'rxjs';

import { Post, PostInput } from '../../core/api.service';
import { TextField, TextFormComponent } from '../text-form/text-form.component';

/**
 * @brief Formular mit Titel und Text fuer einen neuen oder vorhandenen Beitrag der Community, nur fuer Admins.
 *
 * Speichert selbst ueber store; schlaegt das fehl, bleiben die Eingaben stehen. Was zwischen den Tags
 * steht (z.B. weitere Felder), erscheint ueber den Knoepfen; seinen Wert ergaenzt store.
 */
@Component({
  selector: 'app-post-form',
  imports: [TextFormComponent],
  template: `
    <app-text-form
      [heading]="heading"
      [fields]="fields"
      [values]="post"
      [blocked]="blocked"
      [extraLabels]="extraLabels"
      failureMessage="Beitrag konnte nicht gespeichert werden."
      [store]="store"
      (saved)="saved.emit($event)"
      (cancelled)="cancelled.emit()"
    >
      <ng-content />
    </app-text-form>
  `,
})
export class PostFormComponent<T extends Post> implements OnInit {
  /** @brief Der Beitrag, der geaendert wird; null fuer einen neuen. */
  @Input({ required: true }) post!: T | null;
  /** @brief Die Ueberschrift ueber dem Formular. */
  @Input({ required: true }) heading!: string;
  /** @brief So viele Zeichen darf der Titel haben. */
  @Input({ required: true }) titleMaxLength!: number;
  /** @brief So viele Zeichen darf der Text haben. */
  @Input({ required: true }) textMaxLength!: number;
  /** @brief Sperrt das Speichern, z.B. solange ein weiteres Feld leer ist. */
  @Input() blocked = false;
  /** @brief Namen weiterer Felder fuer Fehlermeldungen, zum Feldnamen der API. */
  @Input() extraLabels: Record<string, string> = {};
  /** @brief Speichert die Eingabe und liefert den Beitrag, wie er dann gespeichert ist. */
  @Input({ required: true }) store!: (input: PostInput) => Observable<T>;
  /** @brief Der Beitrag, wie er jetzt gespeichert ist. */
  @Output() readonly saved = new EventEmitter<T>();
  /** @brief Der Admin will nicht speichern. */
  @Output() readonly cancelled = new EventEmitter<void>();

  protected fields: TextField<keyof PostInput>[] = [];

  ngOnInit(): void {
    this.fields = [
      { name: 'title', label: 'Titel', maxLength: this.titleMaxLength },
      { name: 'text', label: 'Text', maxLength: this.textMaxLength, rows: 8 },
    ];
  }
}
