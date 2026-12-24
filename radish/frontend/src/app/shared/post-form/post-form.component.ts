import { HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, OnInit, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';

import { apiErrorMessage } from '../../core/api-error';
import { Post, PostInput } from '../../core/api.service';

/**
 * @brief Formular mit Titel und Text fuer einen neuen oder vorhandenen Beitrag der Community, nur fuer Admins.
 *
 * Speichert selbst ueber store; schlaegt das fehl, bleiben die Eingaben stehen. Was zwischen den Tags
 * steht (z.B. weitere Felder), erscheint ueber den Knoepfen; seinen Wert ergaenzt store.
 */
@Component({
  selector: 'app-post-form',
  imports: [FormsModule],
  template: `
    <section class="card">
      <h3>{{ heading }}</h3>

      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }

      <form (ngSubmit)="save()">
        <label>
          Titel
          <input type="text" name="title" autocomplete="off" [maxlength]="titleMaxLength" [(ngModel)]="title" />
        </label>
        <label>
          Text
          <textarea name="text" rows="8" [maxlength]="textMaxLength" [(ngModel)]="text"></textarea>
        </label>
        <span class="muted count">{{ text.length }}/{{ textMaxLength }}</span>
        <ng-content />
        <div class="entry-actions">
          <button type="submit" [disabled]="saving() || !canSave()">Speichern</button>
          <button type="button" class="secondary" [disabled]="saving()" (click)="cancelled.emit()">Abbrechen</button>
        </div>
      </form>
    </section>
  `,
  styles: [
    `
      h3 {
        margin: 0 0 0.75rem;
        font-size: 1rem;
      }
      form,
      label {
        display: flex;
        flex-direction: column;
      }
      form {
        gap: 0.75rem;
      }
      label {
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .count {
        align-self: flex-end;
        font-size: 0.8rem;
      }
    `,
  ],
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

  protected readonly saving = signal(false);
  protected readonly errorMessage = signal<string | null>(null);
  protected title = '';
  protected text = '';

  ngOnInit(): void {
    if (this.post) {
      this.title = this.post.title;
      this.text = this.post.text;
    }
  }

  protected canSave(): boolean {
    return !this.blocked && !!this.title.trim() && !!this.text.trim();
  }

  protected save(): void {
    if (this.saving() || !this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.errorMessage.set(null);
    this.store({ title: this.title, text: this.text }).subscribe({
      next: (post) => this.saved.emit(post),
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.errorMessage.set(
          apiErrorMessage(err, 'Beitrag konnte nicht gespeichert werden.', {
            title: 'Titel',
            text: 'Text',
            ...this.extraLabels,
          }),
        );
      },
    });
  }
}
