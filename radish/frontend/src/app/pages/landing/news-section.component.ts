import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { EMPTY, Subject, catchError, switchMap } from 'rxjs';

import { ApiService, NewsPage } from '../../core/api.service';
import { PaginationComponent } from '../../shared/pagination/pagination.component';
import { PostCardComponent } from '../../shared/post-card/post-card.component';

const NEWEST_COUNT = 3;

/**
 * @brief Abschnitt der Startseite mit den News, auch ohne Anmeldung lesbar.
 *
 * Zeigt zuerst nur die neuesten, auf Knopfdruck die ganze Seite des Backends mit Blaettern; dabei
 * ersetzt jede neu geladene Seite die alte. Ohne News und wenn sie sich nicht laden lassen, zeigt er
 * nichts: die Startseite kommt auch ohne ihn aus.
 */
@Component({
  selector: 'app-news-section',
  imports: [PaginationComponent, PostCardComponent],
  template: `
    @if (page(); as current) {
      @if (current.news.length > 0) {
        <section class="news" #top>
          <h2>News</h2>
          <div class="posts">
            @for (entry of visibleNews(); track entry.id) {
              <app-post-card [post]="entry" [date]="entry.published_at" />
            }
          </div>
          @if (hasHidden()) {
            <button type="button" class="secondary show-all" (click)="showAll.set(true)">Alle anzeigen</button>
          } @else if (current.count > current.page_size) {
            <app-pagination
              [page]="current.page"
              [count]="current.count"
              [pageSize]="current.page_size"
              (pageChange)="goToPage($event, top)"
            />
          }
        </section>
      }
    }
  `,
  styles: [
    `
      .news {
        padding: 0 0 4rem;
        scroll-margin-top: 4.5rem;
      }
      h2 {
        margin: 0 0 1.5rem;
        font-size: 1.5rem;
      }
      .posts {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
        align-items: start;
        gap: 1rem;
      }
      .show-all {
        display: block;
        margin: 1.5rem auto 0;
      }
    `,
  ],
})
export class NewsSectionComponent implements OnInit {
  private readonly api = inject(ApiService);

  protected readonly page = signal<NewsPage | null>(null);
  protected readonly showAll = signal(false);
  protected readonly visibleNews = computed(() => {
    const news = this.page()?.news ?? [];
    return this.showAll() ? news : news.slice(0, NEWEST_COUNT);
  });
  protected readonly hasHidden = computed(() => !this.showAll() && (this.page()?.count ?? 0) > NEWEST_COUNT);

  private readonly pageRequests = new Subject<number>();
  private readonly loadedPages = this.pageRequests.pipe(
    switchMap((page) => this.api.listNews(page).pipe(catchError(() => EMPTY))),
    takeUntilDestroyed(),
  );

  ngOnInit(): void {
    this.loadedPages.subscribe((page) => this.page.set(page));
    this.pageRequests.next(1);
  }

  protected goToPage(page: number, top: HTMLElement): void {
    this.pageRequests.next(page);
    top.scrollIntoView();
  }
}
