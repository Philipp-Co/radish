import { NgTemplateOutlet, formatDate } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, Injector, OnInit, afterNextRender, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { EMPTY, Observable, Subject, catchError, switchMap } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import {
  ApiService,
  NEWS_TEXT_MAX_LENGTH,
  NEWS_TITLE_MAX_LENGTH,
  NewsEntry,
  NewsInput,
  NewsPage,
  PostInput,
} from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { PaginationComponent } from '../../../../shared/pagination/pagination.component';
import { PostCardComponent } from '../../../../shared/post-card/post-card.component';
import { PostFormComponent } from '../../../../shared/post-form/post-form.component';
import { LATEST_DATE_TIME_INPUT, isDateTime, isPlanned, publishDate, toDateTimeInput } from './publish-date';

/**
 * @brief Seite "News" unter /games/community/news: Ankuendigungen und Patchnotes, der neueste Eintrag zuerst.
 *
 * Admins sehen auch geplante Eintraege, alle anderen nur veroeffentlichte. Haelt immer nur eine Seite
 * des Backends; beim Blaettern ersetzt die neu geladene die alte. Nur mit der Rolle "Radish-Admin" gibt
 * es Knoepfe zum Anlegen, Aendern und Loeschen; durchgesetzt wird die Rolle im Backend. Es ist hoechstens
 * ein Formular offen. Solange laesst sich weder blaettern noch loeschen, und waehrend eine Seite laedt
 * oder geloescht wird, laesst sich keines oeffnen: Eine neu geladene Seite koennte den Eintrag nicht mehr
 * enthalten, und die Eingabe ginge verloren.
 *
 * Mit der Sprungmarke "news-<id>" rollt die Seite nach dem ersten Laden zu diesem Eintrag; der Router
 * selbst kann das nicht, weil es den Eintrag beim Seitenwechsel noch nicht gibt.
 */
@Component({
  selector: 'app-news',
  imports: [FormsModule, NgTemplateOutlet, PaginationComponent, PostCardComponent, PostFormComponent],
  template: `
    <section class="intro" #top>
      <h2>News</h2>
      <p class="muted">Ankündigungen und Patchnotes.</p>
    </section>

    @if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    }
    @if (loading()) {
      <p class="muted">Lade...</p>
    }
    @if (page(); as current) {
      @for (entry of current.news; track entry.id) {
        @if (editing() === entry.id) {
          <app-post-form
            [post]="entry"
            heading="News ändern"
            [titleMaxLength]="titleMaxLength"
            [textMaxLength]="textMaxLength"
            [blocked]="!hasPublishDate()"
            [extraLabels]="{ published_at: 'Veröffentlichen am' }"
            [store]="update"
            (saved)="showSaved($event, current.page)"
            (cancelled)="editing.set(null)"
          >
            <ng-container [ngTemplateOutlet]="publishAtField" />
          </app-post-form>
        } @else {
          <app-post-card [id]="'news-' + entry.id" [post]="entry" [date]="entry.published_at">
            @if (auth.isAdmin()) {
              @if (isPlanned(entry)) {
                <p class="planned">Geplant, für Leser noch nicht sichtbar.</p>
              }
              @if (deleteError()?.id === entry.id) {
                <p class="error">{{ deleteError()?.message }}</p>
              }
              <div class="entry-actions">
                <button
                  type="button"
                  class="secondary"
                  [disabled]="editingLocked()"
                  [attr.aria-label]="'News „' + entry.title + '“ ändern'"
                  (click)="edit(entry.id, entry.published_at)"
                >
                  Ändern
                </button>
                <button
                  type="button"
                  class="secondary danger"
                  [disabled]="editingLocked()"
                  [attr.aria-label]="'News „' + entry.title + '“ löschen'"
                  (click)="remove(entry)"
                >
                  Löschen
                </button>
              </div>
            }
          </app-post-card>
        }
      } @empty {
        <p class="muted">Noch keine News.</p>
      }

      @if (current.count > current.page_size) {
        <app-pagination
          [page]="current.page"
          [count]="current.count"
          [pageSize]="current.page_size"
          [disabled]="editing() !== null || deleting()"
          (pageChange)="goToPage($event, top)"
        />
      }

      @if (auth.isAdmin()) {
        @if (editing() === 'new') {
          <app-post-form
            [post]="null"
            heading="Neue News"
            [titleMaxLength]="titleMaxLength"
            [textMaxLength]="textMaxLength"
            [blocked]="!hasPublishDate()"
            [extraLabels]="{ published_at: 'Veröffentlichen am' }"
            [store]="create"
            (saved)="showSaved($event, 1)"
            (cancelled)="editing.set(null)"
          >
            <ng-container [ngTemplateOutlet]="publishAtField" />
          </app-post-form>
        } @else {
          @if (savedMessage(); as message) {
            <p role="status">{{ message }}</p>
          }
          <button type="button" class="new-entry" [disabled]="editingLocked()" (click)="editNew()">
            Neue News
          </button>
        }
      }
    }

    <ng-template #publishAtField>
      <label class="publish-at">
        Veröffentlichen am
        <input type="datetime-local" name="publishAt" required [max]="latestDate" [(ngModel)]="publishAt" />
      </label>
    </ng-template>
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .intro,
      app-post-card {
        scroll-margin-top: 4.5rem;
      }
      .intro h2 {
        margin: 0 0 0.25rem;
        font-size: 1.5rem;
      }
      p {
        margin: 0;
      }
      .publish-at {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
      .publish-at input {
        min-width: 0;
        color-scheme: dark;
      }
      .planned {
        font-weight: 700;
      }
      app-post-card .planned,
      app-post-card .error,
      .entry-actions {
        margin-top: 1rem;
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
export class NewsComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly injector = inject(Injector);
  private readonly router = inject(Router);
  protected readonly auth = inject(AuthService);

  protected readonly titleMaxLength = NEWS_TITLE_MAX_LENGTH;
  protected readonly textMaxLength = NEWS_TEXT_MAX_LENGTH;
  protected readonly create = (input: PostInput) => this.api.createNews(this.withPublishDate(input, null));
  protected readonly update = (input: PostInput) =>
    this.api.updateNews(this.editing() as number, this.withPublishDate(input, this.storedDate));

  protected readonly page = signal<NewsPage | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly loading = computed(() => this.page() === null && this.loadError() === null);
  protected readonly editing = signal<number | 'new' | null>(null);
  protected readonly publishAt = signal('');
  protected readonly hasPublishDate = computed(() => isDateTime(this.publishAt()));
  protected readonly latestDate = LATEST_DATE_TIME_INPUT;
  protected readonly savedMessage = signal<string | null>(null);
  private storedDate: string | null = null;
  protected readonly deleting = signal(false);
  private readonly requesting = signal(false);
  protected readonly editingLocked = computed(() => this.editing() !== null || this.deleting() || this.requesting());
  protected readonly deleteError = signal<{ id: number; message: string } | null>(null);

  private readonly pageRequests = new Subject<number>();
  private readonly loadedPages = this.pageRequests.pipe(
    switchMap((page) => this.loadPage(page).pipe(catchError((err: HttpErrorResponse) => this.showLoadError(err)))),
    takeUntilDestroyed(),
  );

  ngOnInit(): void {
    let linkedEntry = this.router.parseUrl(this.router.url).fragment;
    this.loadedPages.subscribe((page) => {
      this.page.set(page);
      this.scrollTo(linkedEntry);
      linkedEntry = null;
      this.loadError.set(null);
      this.requesting.set(false);
      this.deleting.set(false);
    });
    this.requestPage(1);
  }

  protected goToPage(page: number, top: HTMLElement): void {
    this.savedMessage.set(null);
    this.requestPage(page);
    top.scrollIntoView();
  }

  protected isPlanned({ published_at }: NewsEntry): boolean {
    return isPlanned(published_at, new Date());
  }

  protected edit(id: number, published_at: string): void {
    this.storedDate = published_at;
    this.openForm(id, published_at);
  }

  protected editNew(): void {
    this.openForm('new', new Date().toISOString());
  }

  protected showSaved(entry: NewsEntry, page: number): void {
    this.editing.set(null);
    this.savedMessage.set(
      this.isPlanned(entry)
        ? `News geplant für ${formatDate(entry.published_at, 'dd.MM.yyyy HH:mm', 'en')}.`
        : 'News veröffentlicht.',
    );
    this.requestPage(page);
  }

  protected remove({ id, title }: NewsEntry): void {
    if (!window.confirm(`News „${title}“ wirklich löschen?`)) {
      return;
    }
    this.savedMessage.set(null);
    this.deleting.set(true);
    this.deleteError.set(null);
    this.api.deleteNews(id).subscribe({
      next: () => this.requestPage(this.page()?.page ?? 1),
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        this.deleteError.set({ id, message: apiErrorMessage(err, 'News konnte nicht gelöscht werden.') });
      },
    });
  }

  private scrollTo(elementId: string | null): void {
    if (elementId !== null) {
      afterNextRender(() => document.getElementById(elementId)?.scrollIntoView(), { injector: this.injector });
    }
  }

  private openForm(target: number | 'new', date: string): void {
    this.savedMessage.set(null);
    this.publishAt.set(toDateTimeInput(date));
    this.editing.set(target);
  }

  private withPublishDate(input: PostInput, stored: string | null): NewsInput {
    return { ...input, published_at: publishDate(this.publishAt(), stored) };
  }

  private loadPage(page: number): Observable<NewsPage> {
    return this.auth.isAdmin() ? this.api.listAllNews(page) : this.api.listNews(page);
  }

  private requestPage(page: number): void {
    this.requesting.set(true);
    this.pageRequests.next(page);
  }

  private showLoadError(err: HttpErrorResponse): typeof EMPTY {
    this.loadError.set(apiErrorMessage(err, 'News konnten nicht geladen werden.'));
    this.requesting.set(false);
    this.deleting.set(false);
    return EMPTY;
  }
}
