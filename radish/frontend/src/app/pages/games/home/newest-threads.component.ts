import { Component, OnInit, inject, signal } from '@angular/core';

import { ApiService, ForumThread } from '../../../core/api.service';
import { Teaser, TeaserListComponent } from './teaser-list.component';

/**
 * @brief Abschnitt des Hubs mit den neuesten offenen Threads aus allen Topics; jede Kachel fuehrt zu ihrem Thread.
 *
 * Ohne Threads und wenn sie sich nicht laden lassen, zeigt er nichts. Nur fuer Nutzer mit Zugang zum Forum
 * (AuthService.canUseForum), sonst antwortet das Backend mit 403.
 */
@Component({
  selector: 'app-newest-threads',
  imports: [TeaserListComponent],
  template: `<app-teaser-list heading="Neueste Threads" [teasers]="teasers()" />`,
  styles: [':host:not(:has(h2)) { display: none; }'],
})
export class NewestThreadsComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly teasers = signal<Teaser[]>([]);

  ngOnInit(): void {
    this.api.listNewestForumThreads().subscribe({
      next: (threads) => this.teasers.set(threads.map(threadTeaser)),
      error: () => this.teasers.set([]),
    });
  }
}

function threadTeaser({ id, topic_id, title, content }: ForumThread): Teaser {
  return { id, title, text: content, link: `/games/community/forum/${topic_id}/${id}` };
}
