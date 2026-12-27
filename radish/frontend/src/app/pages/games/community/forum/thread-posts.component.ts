import { HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnChanges, OnInit, computed, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, ForumPost, ForumPostInput, ForumPostPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { PageLoader } from '../../../../core/page-loader';
import { pageCount } from '../../../../shared/pagination/page-count';
import { PaginationComponent } from '../../../../shared/pagination/pagination.component';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { BylineComponent } from './byline.component';
import { POST_FIELDS } from './forum-fields';
import { PostAttachmentsComponent } from './post-attachments.component';

/**
 * @brief Die Posts unter einem Thread, der aelteste zuerst, seitenweise wie die News.
 *
 * Antworten kann jeder, solange der Thread offen ist; danach steht die letzte Seite mit dem neuen Post da.
 * Aendern und loeschen kann der Autor, solange der Thread offen ist, loeschen immer auch ein Forum-Admin;
 * durchgesetzt wird das im Backend. Es ist
 * hoechstens ein Formular offen, und solange laesst sich weder blaettern noch loeschen, ebenso, solange
 * Bilder hochladen.
 */
@Component({
  selector: 'app-thread-posts',
  imports: [BylineComponent, PaginationComponent, PostAttachmentsComponent, TextFormComponent],
  template: `
    <h3 #top>Posts</h3>
    @if (posts.error(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (posts.page(); as page) {
      @for (post of page.posts; track post.id) {
        @if (editing() === post.id) {
          <app-text-form
            heading="Post ändern"
            [fields]="fields"
            [values]="post"
            [store]="update"
            (saved)="reload()"
            (cancelled)="editing.set(null)"
          />
        } @else {
          <article class="card">
            <app-byline [entry]="post" />
            <p class="text">{{ post.content }}</p>
            <app-post-attachments
              [post]="post"
              [canEdit]="canEdit(post)"
              [disabled]="locked()"
              (busyChange)="attaching.set($event)"
              (changed)="reload()"
            />
            @if (deleteError()?.id === post.id) {
              <p class="error" role="alert">{{ deleteError()?.message }}</p>
            }
            @if (canEdit(post) || auth.isForumAdmin()) {
              <div class="actions">
                @if (canEdit(post)) {
                  <button
                    type="button"
                    class="secondary"
                    [disabled]="locked()"
                    [attr.aria-label]="'Post von ' + post.author_name + ' ändern'"
                    (click)="editing.set(post.id)"
                  >
                    Ändern
                  </button>
                }
                <button
                  type="button"
                  class="secondary danger"
                  [disabled]="locked()"
                  [attr.aria-label]="'Post von ' + post.author_name + ' löschen'"
                  (click)="remove(post)"
                >
                  Löschen
                </button>
              </div>
            }
          </article>
        }
      } @empty {
        <p class="muted">Noch keine Posts.</p>
      }

      @if (page.count > page.page_size) {
        <app-pagination
          [page]="page.page"
          [count]="page.count"
          [pageSize]="page.page_size"
          [disabled]="editing() !== null"
          (pageChange)="goToPage($event, top)"
        />
      }

      @if (!isOpen) {
        <p class="muted">Der Thread ist geschlossen, neue Posts sind nicht möglich.</p>
      } @else if (editing() === 'new') {
        <app-text-form
          heading="Antworten"
          [fields]="fields"
          [store]="create"
          (saved)="showLastPage(page)"
          (cancelled)="editing.set(null)"
        />
      } @else {
        <button type="button" class="new-entry" [disabled]="locked()" (click)="editing.set('new')">Antworten</button>
      }
    } @else if (posts.busy()) {
      <p class="muted">Lade...</p>
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      h3 {
        margin: 0.5rem 0 0;
        font-size: 1rem;
        scroll-margin-top: 4.5rem;
      }
      p {
        margin: 0;
      }
      .text {
        margin-top: 0.5rem;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-top: 0.75rem;
      }
      .danger {
        color: var(--danger);
      }
      .new-entry {
        align-self: center;
      }
    `,
  ],
})
export class ThreadPostsComponent implements OnInit, OnChanges {
  /** @brief Id des Threads; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) threadId!: number;
  /** @brief Ob der Thread offen ist; wird er geschlossen, schliesst sich auch ein offenes Formular. */
  @Input({ required: true }) isOpen!: boolean;

  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly fields = POST_FIELDS;
  protected readonly create = (input: ForumPostInput) => this.api.createForumPost(this.threadId, input);
  protected readonly update = (input: ForumPostInput) => this.api.updateForumPost(this.editing() as number, input);
  protected readonly editing = signal<number | 'new' | null>(null);
  private readonly deleting = signal(false);
  protected readonly attaching = signal(false);
  protected readonly deleteError = signal<{ id: number; message: string } | null>(null);
  protected readonly posts = new PageLoader<ForumPostPage>(
    (page) => this.api.listForumPosts(this.threadId, page),
    'Posts konnten nicht geladen werden.',
  );
  protected readonly locked = computed(
    () => this.editing() !== null || this.deleting() || this.attaching() || this.posts.busy(),
  );

  ngOnInit(): void {
    this.posts.request(1);
  }

  ngOnChanges(): void {
    if (!this.isOpen) {
      this.editing.set(null);
    }
  }

  protected canEdit(post: ForumPost): boolean {
    return this.isOpen && post.is_author;
  }

  protected goToPage(page: number, top: HTMLElement): void {
    this.posts.request(page);
    top.scrollIntoView();
  }

  protected reload(): void {
    this.editing.set(null);
    this.posts.request(this.posts.page()?.page ?? 1);
  }

  protected showLastPage({ count, page_size }: ForumPostPage): void {
    this.editing.set(null);
    this.posts.request(pageCount(count + 1, page_size));
  }

  protected remove({ id }: ForumPost): void {
    if (!window.confirm('Post wirklich löschen?')) {
      return;
    }
    this.deleting.set(true);
    this.deleteError.set(null);
    const deleted = this.auth.isForumAdmin() ? this.api.deleteForumPostAsAdmin(id) : this.api.deleteForumPost(id);
    deleted.subscribe({
      next: () => {
        this.deleting.set(false);
        this.reload();
      },
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        this.deleteError.set({ id, message: apiErrorMessage(err, 'Post konnte nicht gelöscht werden.') });
      },
    });
  }
}
