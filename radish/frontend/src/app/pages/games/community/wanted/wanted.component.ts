import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../../../core/api-error';
import {
  ApiService,
  PostInput,
  WANTED_TEXT_MAX_LENGTH,
  WANTED_TITLE_MAX_LENGTH,
  WantedPost,
} from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { PostCardComponent } from '../../../../shared/post-card/post-card.component';
import { PostFormComponent } from '../../../../shared/post-form/post-form.component';

/**
 * @brief Seite "Radish sucht" unter /games/community/radish-sucht: alle Beitraege, der neueste zuerst.
 *
 * Laedt sie einmal beim Oeffnen. Nur mit der Rolle "Radish-Admin" gibt es Knoepfe zum Anlegen,
 * Aendern und Loeschen; durchgesetzt wird die Rolle im Backend. Es ist hoechstens ein Formular
 * offen, damit keine Eingabe verloren geht.
 */
@Component({
  selector: 'app-wanted',
  imports: [PostCardComponent, PostFormComponent],
  template: `
    <section class="intro">
      <h2>Radish sucht</h2>
      <p class="muted">Wofür wir gerade Leute suchen. Wie du dich meldest, steht im jeweiligen Beitrag.</p>
    </section>

    @if (loading()) {
      <p class="muted">Lade...</p>
    } @else if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    } @else {
      @for (post of posts(); track post.id) {
        @if (editing() === post.id) {
          <app-post-form
            [post]="post"
            heading="Beitrag ändern"
            [titleMaxLength]="titleMaxLength"
            [textMaxLength]="textMaxLength"
            [store]="update"
            (saved)="showChanged($event)"
            (cancelled)="editing.set(null)"
          />
        } @else {
          <app-post-card [post]="post" [date]="post.created_at">
            @if (auth.isAdmin()) {
              @if (deleteError()?.id === post.id) {
                <p class="error">{{ deleteError()?.message }}</p>
              }
              <div class="entry-actions">
                <button
                  type="button"
                  class="secondary"
                  [disabled]="editing() !== null"
                  [attr.aria-label]="'Beitrag „' + post.title + '“ ändern'"
                  (click)="edit(post.id)"
                >
                  Ändern
                </button>
                <button
                  type="button"
                  class="secondary danger"
                  [disabled]="deletingId() === post.id"
                  [attr.aria-label]="'Beitrag „' + post.title + '“ löschen'"
                  (click)="remove(post)"
                >
                  Löschen
                </button>
              </div>
            }
          </app-post-card>
        }
      } @empty {
        <p class="muted">Gerade suchen wir niemanden.</p>
      }

      @if (auth.isAdmin()) {
        @if (editing() === 'new') {
          <app-post-form
            [post]="null"
            heading="Neuer Beitrag"
            [titleMaxLength]="titleMaxLength"
            [textMaxLength]="textMaxLength"
            [store]="create"
            (saved)="showNew($event)"
            (cancelled)="editing.set(null)"
          />
        } @else {
          @if (published()) {
            <p role="status">Beitrag veröffentlicht. Er steht ganz oben.</p>
          }
          <button type="button" class="new-post" [disabled]="editing() !== null" (click)="edit('new')">
            Neuer Beitrag
          </button>
        }
      }
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .intro h2 {
        margin: 0 0 0.25rem;
        font-size: 1.5rem;
      }
      p {
        margin: 0;
      }
      app-post-card .error,
      .entry-actions {
        margin-top: 1rem;
      }
      .danger {
        color: var(--danger);
      }
      .new-post {
        align-self: center;
      }
    `,
  ],
})
export class WantedComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly titleMaxLength = WANTED_TITLE_MAX_LENGTH;
  protected readonly textMaxLength = WANTED_TEXT_MAX_LENGTH;
  protected readonly create = (input: PostInput) => this.api.createWantedPost(input);
  protected readonly update = (input: PostInput) => this.api.updateWantedPost(this.editing() as number, input);
  protected readonly posts = signal<WantedPost[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadError = signal<string | null>(null);
  protected readonly editing = signal<number | 'new' | null>(null);
  protected readonly published = signal(false);
  protected readonly deletingId = signal<number | null>(null);
  protected readonly deleteError = signal<{ id: number; message: string } | null>(null);

  ngOnInit(): void {
    this.api.listWantedPosts().subscribe({
      next: (posts) => {
        this.posts.set(posts);
        this.loading.set(false);
      },
      error: (err: HttpErrorResponse) => {
        this.loadError.set(apiErrorMessage(err, 'Beiträge konnten nicht geladen werden.'));
        this.loading.set(false);
      },
    });
  }

  protected edit(target: number | 'new'): void {
    this.published.set(false);
    this.editing.set(target);
  }

  protected showNew(post: WantedPost): void {
    this.posts.update((posts) => [post, ...posts]);
    this.editing.set(null);
    this.published.set(true);
  }

  protected showChanged(changed: WantedPost): void {
    this.posts.update((posts) => posts.map((post) => (post.id === changed.id ? changed : post)));
    this.editing.set(null);
  }

  protected remove({ id, title }: WantedPost): void {
    if (!window.confirm(`Beitrag „${title}“ wirklich löschen?`)) {
      return;
    }
    this.published.set(false);
    this.deletingId.set(id);
    this.deleteError.set(null);
    this.api.deleteWantedPost(id).subscribe({
      next: () => {
        this.deletingId.set(null);
        this.posts.update((posts) => posts.filter((post) => post.id !== id));
      },
      error: (err: HttpErrorResponse) => {
        this.deletingId.set(null);
        this.deleteError.set({ id, message: apiErrorMessage(err, 'Beitrag konnte nicht gelöscht werden.') });
      },
    });
  }
}
