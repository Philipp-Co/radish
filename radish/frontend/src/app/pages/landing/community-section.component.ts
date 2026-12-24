import { Component, OnInit, computed, inject, signal } from '@angular/core';

import { ApiService, WantedPost } from '../../core/api.service';
import { PostCardComponent } from '../../shared/post-card/post-card.component';

const NEWEST_COUNT = 3;

/**
 * @brief Abschnitt der Startseite mit den oeffentlichen Beitraegen der Community, auch ohne Anmeldung lesbar.
 *
 * Zeigt zuerst nur die neuesten, auf Knopfdruck alle. Ohne Beitraege und wenn sie sich nicht laden
 * lassen, zeigt er nichts: die Startseite kommt auch ohne ihn aus.
 */
@Component({
  selector: 'app-community-section',
  imports: [PostCardComponent],
  template: `
    @if (posts().length > 0) {
      <section class="community">
        <h2>Community</h2>
        <p class="lead muted">Radish sucht: Wofür wir gerade Leute suchen.</p>
        <div class="posts">
          @for (post of visiblePosts(); track post.id) {
            <app-post-card [post]="post" [date]="post.created_at" />
          }
        </div>
        @if (hasHidden()) {
          <button type="button" class="secondary show-all" (click)="showAll.set(true)">Alle anzeigen</button>
        }
      </section>
    }
  `,
  styles: [
    `
      .community {
        padding: 0 0 4rem;
      }
      h2 {
        margin: 0 0 0.5rem;
        font-size: 1.5rem;
      }
      .lead {
        margin: 0 0 1.5rem;
        line-height: 1.5;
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
export class CommunitySectionComponent implements OnInit {
  private readonly api = inject(ApiService);

  protected readonly posts = signal<WantedPost[]>([]);
  protected readonly showAll = signal(false);
  protected readonly visiblePosts = computed(() =>
    this.showAll() ? this.posts() : this.posts().slice(0, NEWEST_COUNT),
  );
  protected readonly hasHidden = computed(() => this.visiblePosts().length < this.posts().length);

  ngOnInit(): void {
    this.api.listWantedPosts().subscribe({
      next: (posts) => this.posts.set(posts),
      error: () => this.posts.set([]),
    });
  }
}
