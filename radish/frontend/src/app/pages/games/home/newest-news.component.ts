import { Component, OnInit, inject, signal } from '@angular/core';

import { ApiService, NewsEntry } from '../../../core/api.service';
import { Teaser, TeaserListComponent } from './teaser-list.component';

const NEWEST_COUNT = 3;

/**
 * @brief Abschnitt des Hubs mit den drei neuesten News; jede Kachel fuehrt zu ihrem Eintrag auf der News-Seite.
 *
 * Ohne News und wenn sie sich nicht laden lassen, zeigt er nichts.
 */
@Component({
  selector: 'app-newest-news',
  imports: [TeaserListComponent],
  template: `<app-teaser-list heading="News" [teasers]="teasers()" />`,
  styles: [':host:not(:has(h2)) { display: none; }'],
})
export class NewestNewsComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly teasers = signal<Teaser[]>([]);

  ngOnInit(): void {
    this.api.listNews(1).subscribe({
      next: ({ news }) => this.teasers.set(news.slice(0, NEWEST_COUNT).map(newsTeaser)),
      error: () => this.teasers.set([]),
    });
  }
}

function newsTeaser({ id, title, text, published_at }: NewsEntry): Teaser {
  return { id, title, text, date: published_at, link: '/games/community/news', fragment: `news-${id}` };
}
