import { HttpErrorResponse } from '@angular/common/http';
import { Component, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { apiErrorMessage } from '../../../../core/api-error';
import {
  ApiService,
  WANTED_TEXT_MAX_LENGTH,
  WANTED_TITLE_MAX_LENGTH,
  WantedPost,
} from '../../../../core/api.service';

/**
 * @brief Formular fuer einen neuen oder vorhandenen Beitrag von "Radish sucht", nur fuer Admins.
 *
 * Speichert selbst; schlaegt das fehl, bleiben die Eingaben stehen.
 */
@Component({
  selector: 'app-wanted-post-form',
  imports: [FormsModule],
  template: `
    <section class="card">
      <h3>{{ post ? 'Beitrag ändern' : 'Neuer Beitrag' }}</h3>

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
export class WantedPostFormComponent implements OnInit {
  private readonly api = inject(ApiService);

  /** @brief Der Beitrag, der geaendert wird; null fuer einen neuen. */
  @Input({ required: true }) post!: WantedPost | null;
  /** @brief Der Beitrag, wie er jetzt gespeichert ist. */
  @Output() readonly saved = new EventEmitter<WantedPost>();
  /** @brief Der Admin will nicht speichern. */
  @Output() readonly cancelled = new EventEmitter<void>();

  protected readonly titleMaxLength = WANTED_TITLE_MAX_LENGTH;
  protected readonly textMaxLength = WANTED_TEXT_MAX_LENGTH;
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
    return !!this.title.trim() && !!this.text.trim();
  }

  protected save(): void {
    if (this.saving() || !this.canSave()) {
      return;
    }
    this.saving.set(true);
    this.errorMessage.set(null);
    const input = { title: this.title, text: this.text };
    const request = this.post ? this.api.updateWantedPost(this.post.id, input) : this.api.createWantedPost(input);
    request.subscribe({
      next: (post) => this.saved.emit(post),
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.errorMessage.set(
          apiErrorMessage(err, 'Beitrag konnte nicht gespeichert werden.', { title: 'Titel', text: 'Text' }),
        );
      },
    });
  }
}
