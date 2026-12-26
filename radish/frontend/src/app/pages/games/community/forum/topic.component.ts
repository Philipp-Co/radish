import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import {
  ApiService,
  ForumThread,
  ForumThreadInput,
  ForumThreadPage,
  ForumTopic,
  ForumTopicInput,
} from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { PageLoader } from '../../../../core/page-loader';
import { PaginationComponent } from '../../../../shared/pagination/pagination.component';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { BylineComponent } from './byline.component';
import { THREAD_FIELDS, TOPIC_FIELDS } from './forum-fields';

/**
 * @brief Ein Topic des Forums unter /games/community/forum/:topicId: Beschreibung und Threads, der neueste zuerst.
 *
 * Zeigt zuerst die offenen Threads, auf Wunsch die geschlossenen, und blaettert wie die News. Einen Thread
 * anlegen kann jeder; Topic aendern und loeschen sehen nur Forum-Admins, durchgesetzt wird das im Backend.
 * Es ist hoechstens ein Formular offen, und solange laesst sich nicht blaettern.
 */
@Component({
  selector: 'app-topic',
  imports: [BylineComponent, PaginationComponent, RouterLink, TextFormComponent],
  template: `
    @if (error(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (topic(); as current) {
      @if (editing() === 'topic') {
        <app-text-form
          heading="Topic ändern"
          [fields]="topicFields"
          [values]="current"
          [store]="updateTopic"
          (saved)="showTopic($event)"
          (cancelled)="editing.set(null)"
        />
      } @else {
        <section class="card">
          <h2>{{ current.name }}</h2>
          <p class="text">{{ current.description }}</p>
          @if (auth.isForumAdmin()) {
            <div class="actions">
              <button type="button" class="secondary" [disabled]="locked()" (click)="editing.set('topic')">
                Topic ändern
              </button>
              <button type="button" class="secondary danger" [disabled]="locked()" (click)="remove(current)">
                Topic löschen
              </button>
            </div>
          }
        </section>
      }

      <section class="card threads" #top>
        <div class="list-header">
          <h3>Threads</h3>
          <div class="actions filter">
            @for (filter of filters; track filter.label) {
              <button
                type="button"
                class="secondary"
                [attr.aria-pressed]="closed() === filter.closed"
                [disabled]="editing() !== null"
                (click)="show(filter.closed)"
              >
                {{ filter.label }}
              </button>
            }
          </div>
        </div>

        @if (threads.error(); as message) {
          <p class="error">{{ message }}</p>
        }
        @if (threads.page(); as page) {
          <ul class="entry-list">
            @for (thread of page.threads; track thread.id) {
              <li class="entry">
                <div class="entry-info">
                  <a class="entry-title" [routerLink]="['/games/community/forum', current.id, thread.id]">{{
                    thread.title
                  }}</a>
                  <span class="description">{{ thread.description }}</span>
                  <app-byline [entry]="thread" />
                  <span class="entry-meta">Posts: {{ thread.post_count }}</span>
                </div>
              </li>
            } @empty {
              <li class="muted empty">{{ closed() ? 'Keine geschlossenen Threads.' : 'Noch keine offenen Threads.' }}</li>
            }
          </ul>
          @if (page.count > page.page_size) {
            <app-pagination
              [page]="page.page"
              [count]="page.count"
              [pageSize]="page.page_size"
              [disabled]="editing() !== null"
              (pageChange)="goToPage($event, top)"
            />
          }
        } @else if (threads.busy()) {
          <p class="muted">Lade...</p>
        }
      </section>

      @if (editing() === 'thread') {
        <app-text-form
          heading="Neuer Thread"
          [fields]="threadFields"
          [store]="createThread"
          (saved)="open($event)"
          (cancelled)="editing.set(null)"
        />
      } @else {
        <button type="button" class="new-entry" [disabled]="locked()" (click)="editing.set('thread')">
          Neuen Thread erstellen
        </button>
      }
    } @else if (!error()) {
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
      h2,
      h3 {
        margin: 0;
      }
      h2 {
        font-size: 1.25rem;
      }
      h3 {
        font-size: 1rem;
      }
      p {
        margin: 0;
      }
      .text {
        margin-top: 0.75rem;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin-top: 1rem;
      }
      .filter {
        justify-content: flex-end;
        margin-top: 0;
      }
      .filter [aria-pressed='true'] {
        background: var(--button-hover);
      }
      .threads {
        scroll-margin-top: 4.5rem;
      }
      .list-header {
        flex-wrap: wrap;
      }
      .description {
        display: -webkit-box;
        -webkit-box-orient: vertical;
        -webkit-line-clamp: 2;
        overflow: hidden;
        overflow-wrap: anywhere;
        font-size: 0.9rem;
      }
      .empty {
        padding-top: 0.75rem;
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
export class TopicComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly topicId = Number(inject(ActivatedRoute).snapshot.paramMap.get('topicId'));
  protected readonly auth = inject(AuthService);

  protected readonly topicFields = TOPIC_FIELDS;
  protected readonly threadFields = THREAD_FIELDS;
  protected readonly filters = [
    { label: 'Offene', closed: false },
    { label: 'Geschlossene', closed: true },
  ];
  protected readonly updateTopic = (input: ForumTopicInput) => this.api.updateForumTopic(this.topicId, input);
  protected readonly createThread = (input: ForumThreadInput) => this.api.createForumThread(this.topicId, input);

  protected readonly topic = signal<ForumTopic | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly closed = signal(false);
  protected readonly editing = signal<'topic' | 'thread' | null>(null);
  private readonly deleting = signal(false);
  protected readonly locked = computed(() => this.editing() !== null || this.deleting());
  protected readonly threads = new PageLoader<ForumThreadPage>(
    (page) => this.api.listForumThreads(this.topicId, this.closed(), page),
    'Threads konnten nicht geladen werden.',
  );

  ngOnInit(): void {
    this.api.getForumTopic(this.topicId).subscribe({
      next: (topic) => {
        this.topic.set(topic);
        this.threads.request(1);
      },
      error: (err: HttpErrorResponse) =>
        this.error.set(apiErrorMessage(err, 'Das Topic konnte nicht geladen werden.')),
    });
  }

  protected show(closed: boolean): void {
    this.closed.set(closed);
    this.threads.request(1);
  }

  protected goToPage(page: number, top: HTMLElement): void {
    this.threads.request(page);
    top.scrollIntoView();
  }

  protected showTopic(topic: ForumTopic): void {
    this.topic.set(topic);
    this.editing.set(null);
  }

  protected open({ id }: ForumThread): void {
    void this.router.navigate(['/games/community/forum', this.topicId, id]);
  }

  protected remove({ id, name }: ForumTopic): void {
    if (!window.confirm(`Topic „${name}“ mit allen Threads und Posts wirklich löschen?`)) {
      return;
    }
    this.deleting.set(true);
    this.error.set(null);
    this.api.deleteForumTopic(id).subscribe({
      next: () => void this.router.navigate(['/games/community/forum']),
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        this.error.set(apiErrorMessage(err, 'Das Topic konnte nicht gelöscht werden.'));
      },
    });
  }
}
