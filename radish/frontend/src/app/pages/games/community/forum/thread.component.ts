import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Observable } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, ForumThread, ForumThreadInput, ForumTopic } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { BylineComponent } from './byline.component';
import { THREAD_FIELDS } from './forum-fields';
import { ThreadPostsComponent } from './thread-posts.component';

/**
 * @brief Ein Thread des Forums unter /games/community/forum/:topicId/:threadId, darunter seine Posts.
 *
 * Aendern und loeschen kann ihn der Autor, solange er offen ist, loeschen immer auch ein Forum-Admin; schliessen,
 * oeffnen und verschieben sehen nur Forum-Admins. Durchgesetzt wird das im Backend. Steckt der Thread nicht (mehr)
 * im Topic der Adresse, wird sie berichtigt.
 */
@Component({
  selector: 'app-thread',
  imports: [BylineComponent, FormsModule, TextFormComponent, ThreadPostsComponent],
  template: `
    @if (error(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (thread(); as current) {
      @if (editing()) {
        <app-text-form
          heading="Thread ändern"
          [fields]="fields"
          [values]="current"
          [store]="update"
          (saved)="showChanged($event)"
          (cancelled)="editing.set(false)"
        />
      } @else {
        <article class="card">
          <h2>{{ current.title }}</h2>
          <app-byline [entry]="current" />
          @if (current.is_closed) {
            <p class="closed">Geschlossen</p>
          }
          <p class="text description">{{ current.description }}</p>
          <p class="text">{{ current.content }}</p>

          <div class="actions">
            @if (canEdit()) {
              <button type="button" class="secondary" [disabled]="busy()" (click)="editing.set(true)">
                Thread ändern
              </button>
            }
            @if (auth.isForumAdmin()) {
              <button type="button" class="secondary" [disabled]="busy()" (click)="setClosed(!current.is_closed)">
                {{ current.is_closed ? 'Thread öffnen' : 'Thread schließen' }}
              </button>
            }
            @if (canDelete()) {
              <button type="button" class="secondary danger" [disabled]="busy()" (click)="remove(current)">
                Thread löschen
              </button>
            }
          </div>

          @if (otherTopics().length > 0) {
            <div class="actions move">
              <label>
                Verschieben nach
                <select name="target" [(ngModel)]="targetId">
                  <option [ngValue]="null">Topic wählen</option>
                  @for (topic of otherTopics(); track topic.id) {
                    <option [ngValue]="topic.id">{{ topic.name }}</option>
                  }
                </select>
              </label>
              <button type="button" class="secondary" [disabled]="busy() || targetId() === null" (click)="move()">
                Verschieben
              </button>
            </div>
          }
        </article>
      }

      <app-thread-posts [threadId]="current.id" [isOpen]="!current.is_closed" />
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
      h2 {
        margin: 0 0 0.25rem;
        font-size: 1.25rem;
      }
      p {
        margin: 0;
      }
      .text {
        margin-top: 0.75rem;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .description,
      .closed {
        font-weight: 700;
      }
      .closed {
        margin-top: 0.5rem;
        color: var(--heading);
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-end;
        gap: 0.4rem;
        margin-top: 1rem;
      }
      .actions:empty {
        display: none;
      }
      .move label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        min-width: 0;
        font-size: 0.9rem;
      }
      .danger {
        color: var(--danger);
      }
    `,
  ],
})
export class ThreadComponent implements OnInit {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly threadId = Number(this.route.snapshot.paramMap.get('threadId'));
  protected readonly auth = inject(AuthService);

  protected readonly fields = THREAD_FIELDS;
  protected readonly update = (input: ForumThreadInput) => this.api.updateForumThread(this.threadId, input);
  protected readonly thread = signal<ForumThread | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly editing = signal(false);
  protected readonly busy = signal(false);
  protected readonly targetId = signal<number | null>(null);
  private readonly topics = signal<ForumTopic[]>([]);

  protected readonly canEdit = computed(() => !!this.thread()?.is_author && !this.thread()?.is_closed);
  protected readonly canDelete = computed(() => this.canEdit() || this.auth.isForumAdmin());
  protected readonly otherTopics = computed(() => this.topics().filter(({ id }) => id !== this.thread()?.topic_id));

  ngOnInit(): void {
    this.run(this.api.getForumThread(this.threadId), 'Der Thread konnte nicht geladen werden.', (thread) =>
      this.showInItsTopic(thread),
    );
    if (this.auth.isForumAdmin()) {
      this.api.listForumTopics().subscribe({
        next: (topics) => this.topics.set(topics),
        error: (err: HttpErrorResponse) =>
          this.error.set(apiErrorMessage(err, 'Die Topics zum Verschieben konnten nicht geladen werden.')),
      });
    }
  }

  protected showChanged(thread: ForumThread): void {
    this.thread.set(thread);
    this.editing.set(false);
  }

  protected setClosed(closed: boolean): void {
    this.run(
      this.api.setForumThreadClosed(this.threadId, closed),
      closed ? 'Der Thread konnte nicht geschlossen werden.' : 'Der Thread konnte nicht geöffnet werden.',
      (thread) => this.thread.set(thread),
    );
  }

  protected move(): void {
    const targetId = this.targetId();
    if (targetId === null) {
      return;
    }
    this.run(
      this.api.moveForumThread(this.threadId, targetId),
      'Der Thread konnte nicht verschoben werden.',
      (thread) => {
        this.targetId.set(null);
        this.showInItsTopic(thread);
      },
    );
  }

  protected remove({ title, topic_id }: ForumThread): void {
    if (!window.confirm(`Thread „${title}“ mit allen Posts wirklich löschen?`)) {
      return;
    }
    const deleted = this.auth.isForumAdmin()
      ? this.api.deleteForumThreadAsAdmin(this.threadId)
      : this.api.deleteForumThread(this.threadId);
    this.run(deleted, 'Der Thread konnte nicht gelöscht werden.', () => {
      void this.router.navigate(['/games/community/forum', topic_id]);
    });
  }

  private showInItsTopic(thread: ForumThread): void {
    this.thread.set(thread);
    if (this.route.snapshot.paramMap.get('topicId') !== String(thread.topic_id)) {
      void this.router.navigate(['/games/community/forum', thread.topic_id, thread.id], { replaceUrl: true });
    }
  }

  private run<T>(request: Observable<T>, fallback: string, done: (result: T) => void): void {
    this.busy.set(true);
    this.error.set(null);
    request.subscribe({
      next: (result) => {
        this.busy.set(false);
        done(result);
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        this.error.set(apiErrorMessage(err, fallback));
      },
    });
  }
}
