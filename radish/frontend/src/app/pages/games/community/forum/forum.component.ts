import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, ForumTopic, ForumTopicInput } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { TOPIC_FIELDS } from './forum-fields';

/**
 * @brief Seite "Forum" unter /games/community/forum: je Topic eine Kachel, nach Namen, darunter die zu den Regeln.
 *
 * Nur Forum-Admins sehen "Neues Topic"; durchgesetzt wird die Rolle im Backend.
 */
@Component({
  selector: 'app-forum',
  imports: [RouterLink, TextFormComponent],
  template: `
    <h2>Forum</h2>

    @if (loadError(); as message) {
      <p class="error">{{ message }}</p>
    }
    @if (topics(); as all) {
      <nav class="tiles" aria-label="Topics">
        @for (topic of all; track topic.id) {
          <a class="card tile" [routerLink]="['/games/community/forum', topic.id]">
            <strong>{{ topic.name }}</strong>
            <span class="muted description">{{ topic.description }}</span>
            <span class="muted">Offene Threads: {{ topic.open_thread_count }}</span>
          </a>
        }
      </nav>
      @if (all.length === 0) {
        <p class="muted">Noch keine Topics.</p>
      }

      @if (auth.isForumAdmin()) {
        @if (creating()) {
          <app-text-form
            heading="Neues Topic"
            [fields]="fields"
            [store]="create"
            (saved)="showNew()"
            (cancelled)="creating.set(false)"
          />
        } @else {
          <button type="button" class="new-entry" (click)="creating.set(true)">Neues Topic</button>
        }
      }

      <nav class="tiles" aria-label="Regeln">
        <a class="card tile" routerLink="/games/community/forum/regeln">
          <strong>Regeln</strong>
          <span class="muted">Was im Forum gilt</span>
        </a>
      </nav>
    } @else if (!loadError()) {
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
        margin: 0;
        font-size: 1.5rem;
      }
      p {
        margin: 0;
      }
      .tile {
        min-width: 0;
        overflow-wrap: anywhere;
      }
      .description {
        display: -webkit-box;
        -webkit-box-orient: vertical;
        -webkit-line-clamp: 3;
        overflow: hidden;
      }
      .new-entry {
        align-self: center;
      }
    `,
  ],
})
export class ForumComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly fields = TOPIC_FIELDS;
  protected readonly create = (input: ForumTopicInput) => this.api.createForumTopic(input);
  protected readonly topics = signal<ForumTopic[] | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly creating = signal(false);

  ngOnInit(): void {
    this.load();
  }

  protected showNew(): void {
    this.creating.set(false);
    this.load();
  }

  private load(): void {
    this.api.listForumTopics().subscribe({
      next: (topics) => {
        this.topics.set(topics);
        this.loadError.set(null);
      },
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Topics konnten nicht geladen werden.')),
    });
  }
}
