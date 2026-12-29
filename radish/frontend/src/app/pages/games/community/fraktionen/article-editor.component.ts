import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, Input, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable, finalize } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import { FACTION_ARTICLE_LIMITS, FactionFluff } from '../../../../core/api.service';
import { pngRejection } from '../../../../core/png-file';
import { TextField, TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { ArticleRef } from './arsenal';
import { FactionStore } from './faction-store';

interface ArticleRules {
  image: string;
  imageBytes: number;
  fields: readonly TextField<'text'>[];
}

const FACTION_RULES: ArticleRules = {
  image: 'Banner',
  imageBytes: FACTION_ARTICLE_LIMITS.bannerBytes,
  fields: [{ name: 'text', label: 'Text', maxLength: FACTION_ARTICLE_LIMITS.factionTextLength, rows: 12, optional: true }],
};

const ENTRY_RULES: ArticleRules = {
  image: 'Bild',
  imageBytes: FACTION_ARTICLE_LIMITS.entryImageBytes,
  fields: [{ name: 'text', label: 'Text', maxLength: FACTION_ARTICLE_LIMITS.entryTextLength, rows: 6, optional: true }],
};

/**
 * @brief Pflegt Text und Bild einer Fraktion oder eines Eintrags ihres Arsenals; anzeigen muss sie der Aufrufer.
 *
 * Nur fuer Fluff-Admins gedacht, durchgesetzt wird das im Backend. Gespeichert wird ueber den FactionStore der Seite;
 * er sperrt alle Knoepfe, solange irgendwo ein Formular offen ist oder gespeichert wird.
 */
@Component({
  selector: 'app-article-editor',
  imports: [TextFormComponent],
  template: `
    @if (faction.isEditing(ref)) {
      <app-text-form
        [heading]="'Text zu „' + title + '“'"
        [fields]="rules.fields"
        [values]="fluff"
        [store]="saveText"
        (saved)="faction.stopEditing(ref)"
        (cancelled)="faction.stopEditing(ref)"
      />
    } @else {
      @if (errorMessage(); as message) {
        <p class="error" role="alert">{{ message }}</p>
      }
      <p class="muted" role="status">{{ progress() }}</p>
      <div class="actions">
        <button
          type="button"
          class="secondary"
          [disabled]="faction.locked()"
          [attr.aria-label]="textAction + ': ' + title"
          (click)="faction.edit(ref)"
        >
          {{ textAction }}
        </button>
        <button
          type="button"
          class="secondary"
          [disabled]="faction.locked()"
          [attr.aria-label]="imageAction + ': ' + title"
          (click)="picker.click()"
        >
          {{ imageAction }}
        </button>
        <input #picker type="file" accept="image/png" hidden (change)="chooseImage($event)" />
        @if (fluff.image_id) {
          <button
            type="button"
            class="secondary danger"
            [disabled]="faction.locked()"
            [attr.aria-label]="rules.image + ' entfernen: ' + title"
            (click)="removeImage()"
          >
            {{ rules.image }} entfernen
          </button>
        }
      </div>
    }
  `,
  styles: [
    `
      :host {
        display: block;
      }
      p {
        margin: 0 0 0.5rem;
      }
      p:empty {
        margin: 0;
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
      }
      .danger {
        color: var(--danger);
      }
    `,
  ],
})
export class ArticleEditorComponent implements OnInit {
  /** @brief Wozu der Artikel gehoert; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) ref!: ArticleRef;
  /** @brief Wie der Eintrag fuer den Benutzer heisst. */
  @Input({ required: true }) title!: string;
  /** @brief Was gerade gespeichert ist. */
  @Input({ required: true }) fluff!: FactionFluff;

  protected readonly faction = inject(FactionStore);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly saveText = ({ text }: { text: string }) => this.faction.saveText(this.ref, text);
  protected readonly errorMessage = signal<string | null>(null);
  protected readonly progress = signal<string | null>(null);

  ngOnInit(): void {
    this.destroyRef.onDestroy(() => this.faction.stopEditing(this.ref));
  }

  protected get rules(): ArticleRules {
    return this.ref.kind === 'faction' ? FACTION_RULES : ENTRY_RULES;
  }

  protected get textAction(): string {
    return this.fluff.text ? 'Text ändern' : 'Text hinzufügen';
  }

  protected get imageAction(): string {
    return `${this.rules.image} ${this.fluff.image_id ? 'ersetzen' : 'hinzufügen'}`;
  }

  protected chooseImage(event: Event): void {
    const input = event.target as HTMLInputElement;
    const files = Array.from(input.files ?? []);
    input.value = '';
    files.forEach((file) => this.uploadImage(file));
  }

  protected removeImage(): void {
    const image = this.rules.image;
    if (window.confirm(`${image} von „${this.title}“ wirklich entfernen?`)) {
      this.run(this.faction.removeImage(this.ref), `${image} konnte nicht entfernt werden.`);
    }
  }

  private uploadImage(file: File): void {
    const rejection = pngRejection(file, this.rules.imageBytes);
    if (rejection) {
      this.errorMessage.set(rejection);
      return;
    }
    this.progress.set(`${this.rules.image} wird hochgeladen...`);
    this.run(this.faction.saveImage(this.ref, file), 'Hochladen ist fehlgeschlagen.');
  }

  private run(action: Observable<unknown>, failureMessage: string): void {
    this.errorMessage.set(null);
    action
      .pipe(
        finalize(() => this.progress.set(null)),
        takeUntilDestroyed(this.destroyRef),
      )
      .subscribe({
        error: (err: HttpErrorResponse) => this.errorMessage.set(apiErrorMessage(err, failureMessage)),
      });
  }
}
