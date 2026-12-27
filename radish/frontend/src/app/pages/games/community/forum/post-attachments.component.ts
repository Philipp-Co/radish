import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, EventEmitter, Input, Output, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable, catchError, concatMap, from, throwError } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, FORUM_ATTACHMENTS, ForumPost } from '../../../../core/api.service';
import { rejectionOf } from './attachment-files';
import { AttachmentImageComponent } from './attachment-image.component';

/**
 * @brief Die Bilder unter einem Post; der Autor kann welche hinzufuegen und entfernen.
 *
 * Jedes Bild laedt erst, wenn es in Sicht kommt. Mehrere gewaehlte Dateien gehen nacheinander hoch; nach dem
 * ersten Fehler wird keine weitere geschickt. Welche Bilder der Post hat, sagt allein post: Nach jeder
 * Aenderung, auch nach einem Fehler, bittet changed darum, ihn neu zu laden.
 */
@Component({
  selector: 'app-post-attachments',
  imports: [AttachmentImageComponent],
  template: `
    @if (post.attachments.length > 0) {
      <ul>
        @for (id of post.attachments; track id) {
          <li>
            <div class="tile">
              @defer (on viewport) {
                <app-attachment-image [attachmentId]="id" [label]="label($index)" />
              } @placeholder {
                <div class="placeholder"></div>
              } @error {
                <p class="error">Bild konnte nicht geladen werden.</p>
              }
            </div>
            @if (canEdit) {
              <button
                type="button"
                class="secondary"
                [disabled]="disabled"
                [attr.aria-label]="label($index) + ' entfernen'"
                (click)="remove(id)"
              >
                Entfernen
              </button>
            }
          </li>
        }
      </ul>
    }
    @if (errorMessage(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    <p class="muted" role="status">{{ progress() }}</p>
    @if (canEdit && post.attachments.length < maxCount) {
      <label [class.disabled]="disabled">
        Bilder hinzufügen
        <input type="file" accept="image/png" multiple [disabled]="disabled" (change)="upload($event)" />
      </label>
    }
  `,
  styles: [
    `
      :host {
        display: block;
      }
      ul {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(5.5rem, 1fr));
        gap: 0.5rem;
        margin: 0.75rem 0 0;
        padding: 0;
        list-style: none;
      }
      li {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        min-width: 0;
      }
      .tile {
        height: 6rem;
        overflow: hidden;
      }
      .placeholder {
        height: 100%;
        border: 1px solid var(--border);
        border-radius: 6px;
      }
      li > button {
        padding: 0.35rem 0.25rem;
        font-size: 0.8rem;
      }
      p {
        margin: 0.5rem 0 0;
      }
      p:empty {
        margin: 0;
      }
      label {
        position: relative;
        display: inline-block;
        margin-top: 0.75rem;
        padding: 0.6rem 1.1rem;
        border: 1px solid var(--button-hover);
        border-radius: 6px;
        background: var(--button-bg);
        color: var(--button-text);
        font-weight: 600;
        cursor: pointer;
      }
      label:hover:not(.disabled) {
        background: var(--button-hover);
      }
      label:focus-within {
        outline: 2px solid var(--tile-hover);
      }
      label.disabled {
        opacity: 0.5;
        cursor: not-allowed;
      }
      input {
        position: absolute;
        width: 1px;
        height: 1px;
        opacity: 0;
        pointer-events: none;
      }
    `,
  ],
})
export class PostAttachmentsComponent {
  /** @brief Der Post, dessen Bilder erscheinen. */
  @Input({ required: true }) post!: ForumPost;
  /** @brief Ob der Benutzer Bilder hinzufuegen und entfernen darf; durchgesetzt wird das im Backend. */
  @Input() canEdit = false;
  /** @brief Sperrt Hinzufuegen und Entfernen, z.B. solange anderswo etwas gespeichert wird. */
  @Input() disabled = false;
  /** @brief Ob gerade hochgeladen oder entfernt wird; solange darf der Post nicht verschwinden. */
  @Output() readonly busyChange = new EventEmitter<boolean>();
  /** @brief Der Post hat womoeglich andere Bilder und muss neu geladen werden. */
  @Output() readonly changed = new EventEmitter<void>();

  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly maxCount = FORUM_ATTACHMENTS.maxCount;
  protected readonly progress = signal<string | null>(null);
  protected readonly errorMessage = signal<string | null>(null);

  protected label(index: number): string {
    return `Bild ${index + 1} von ${this.post.attachments.length} im Post von ${this.post.author_name}`;
  }

  protected upload(event: Event): void {
    const input = event.target as HTMLInputElement;
    const files = Array.from(input.files ?? []);
    input.value = '';
    const rejection = rejectionOf(files, this.post.attachments.length);
    this.errorMessage.set(rejection);
    if (files.length > 0 && !rejection) {
      this.run(from(files).pipe(concatMap((file, index) => this.uploadOne(file, index + 1, files.length))));
    }
  }

  protected remove(id: string): void {
    if (window.confirm('Bild wirklich entfernen?')) {
      this.errorMessage.set(null);
      this.run(this.api.deleteForumAttachment(id).pipe(this.failWith('Bild konnte nicht entfernt werden.')));
    }
  }

  private uploadOne(file: File, number: number, count: number): Observable<unknown> {
    this.progress.set(`Bild ${number} von ${count} wird hochgeladen...`);
    return this.api
      .uploadForumAttachment(this.post.id, file)
      .pipe(this.failWith('Hochladen ist fehlgeschlagen.', `„${file.name}“: `));
  }

  private failWith<T>(fallback: string, prefix = ''): (source: Observable<T>) => Observable<T> {
    return catchError((err: HttpErrorResponse) => throwError(() => prefix + apiErrorMessage(err, fallback)));
  }

  private run(action: Observable<unknown>): void {
    this.busyChange.emit(true);
    action.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      error: (message: string) => {
        this.errorMessage.set(message);
        this.finish();
      },
      complete: () => this.finish(),
    });
  }

  private finish(): void {
    this.progress.set(null);
    this.busyChange.emit(false);
    this.changed.emit();
  }
}
