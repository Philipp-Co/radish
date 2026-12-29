import { HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnInit, computed, inject, signal } from '@angular/core';
import { forkJoin, of } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import {
  ApiService,
  FACTION_ARTICLE_LIMITS,
  FactionArticle,
  FactionArticleInput,
  FactionArticleKind,
  FactionEntry,
} from '../../../../core/api.service';
import { TextField, TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { orphanedArticles } from './arsenal';

type Names = Pick<FactionArticleInput, 'faction' | 'name'>;

const KIND_LABELS: Record<FactionArticleKind, string> = {
  faction: 'Fraktion',
  unit: 'Einheit',
  weapon: 'Waffe',
  equipment: 'Ausrüstung',
};

const FACTION_FIELD: TextField<keyof Names> = {
  name: 'faction',
  label: 'Fraktion',
  maxLength: FACTION_ARTICLE_LIMITS.nameLength,
};

const FACTION_FIELDS = [FACTION_FIELD];

const ENTRY_FIELDS: TextField<keyof Names>[] = [
  FACTION_FIELD,
  { name: 'name', label: 'Name', maxLength: FACTION_ARTICLE_LIMITS.nameLength },
];

/**
 * @brief Texte und Bilder, zu denen der Armeekatalog nichts mehr enthaelt; ohne solche zeigt der Abschnitt nichts.
 *
 * Das geschieht, wenn im Katalog etwas umbenannt oder geloescht wird. Nur fuer Fluff-Admins gedacht: Sie passen die
 * Namen an oder loeschen den Artikel. Laedt dafuer alle Fraktionen und nach jeder Aenderung alles neu.
 */
@Component({
  selector: 'app-orphaned-articles',
  imports: [TextFormComponent],
  template: `
    @if (errorMessage(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (orphans().length > 0) {
      <section class="card">
        <h3>Ohne Eintrag im Armeekatalog</h3>
        <p class="muted">
          Diese Texte und Bilder erscheinen auf keiner Seite. Trage den Namen ein, der jetzt im Armeekatalog steht, oder
          lösche sie.
        </p>
        <ul class="entry-list">
          @for (article of orphans(); track article.id) {
            <li class="entry">
              @if (editing() === article.id) {
                <app-text-form
                  heading="Zuordnung ändern"
                  [fields]="fieldsOf(article)"
                  [values]="article"
                  [store]="rename"
                  (saved)="load()"
                  (cancelled)="editing.set(null)"
                />
              } @else {
                <div class="entry-info">
                  <span class="entry-title">{{ article.name || article.faction }}</span>
                  <span class="entry-meta">{{ describe(article) }}</span>
                </div>
                <div class="entry-actions">
                  <button
                    type="button"
                    class="secondary"
                    [disabled]="locked()"
                    [attr.aria-label]="'Zuordnen: ' + (article.name || article.faction)"
                    (click)="editing.set(article.id)"
                  >
                    Zuordnen
                  </button>
                  <button
                    type="button"
                    class="secondary danger"
                    [disabled]="locked()"
                    [attr.aria-label]="'Löschen: ' + (article.name || article.faction)"
                    (click)="remove(article)"
                  >
                    Löschen
                  </button>
                </div>
              }
            </li>
          }
        </ul>
      </section>
    }
  `,
  styles: [
    `
      :host {
        display: block;
        margin-top: 1.25rem;
      }
      h3,
      p {
        margin: 0 0 0.5rem;
      }
      h3 {
        font-size: 1rem;
      }
      .entry {
        flex-wrap: wrap;
      }
      .entry-info {
        flex-basis: 12rem;
      }
      app-text-form {
        flex: 1;
        min-width: 0;
      }
      .danger {
        color: var(--danger);
      }
    `,
  ],
})
export class OrphanedArticlesComponent implements OnInit {
  /** @brief Alle Fraktionen des Armeekatalogs; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) factions!: FactionEntry[];

  private readonly api = inject(ApiService);

  protected readonly orphans = signal<FactionArticle[]>([]);
  protected readonly errorMessage = signal<string | null>(null);
  protected readonly editing = signal<number | null>(null);
  private readonly busy = signal(false);
  protected readonly locked = computed(() => this.editing() !== null || this.busy());
  protected readonly rename = (names: Partial<Names>) => {
    const { id, kind, faction, name, text } = this.orphans().find(({ id }) => id === this.editing()) as FactionArticle;
    return this.api.updateFactionArticle(id, { kind, faction, name, text, ...names });
  };

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.busy.set(true);
    const pages = this.factions.map(({ name }) => this.api.getFaction(name));
    forkJoin({ articles: this.api.listFactionArticles(), pages: pages.length > 0 ? forkJoin(pages) : of([]) }).subscribe({
      next: ({ articles, pages }) => {
        this.orphans.set(orphanedArticles(articles, pages));
        this.editing.set(null);
        this.busy.set(false);
      },
      error: (err: HttpErrorResponse) => this.showError(err, 'Die Texte ohne Eintrag konnten nicht geladen werden.'),
    });
  }

  protected fieldsOf({ kind }: FactionArticle): readonly TextField<keyof Names>[] {
    return kind === 'faction' ? FACTION_FIELDS : ENTRY_FIELDS;
  }

  protected describe({ kind, faction, text, image_id }: FactionArticle): string {
    const parts = [KIND_LABELS[kind], kind !== 'faction' && faction, text && 'mit Text', image_id && 'mit Bild'];
    return parts.filter(Boolean).join(' · ');
  }

  protected remove(article: FactionArticle): void {
    const title = article.name || article.faction;
    if (!window.confirm(`Text und Bild zu „${title}“ endgültig löschen?`)) {
      return;
    }
    this.busy.set(true);
    this.errorMessage.set(null);
    this.api.deleteFactionArticle(article.id).subscribe({
      next: () => this.load(),
      error: (err: HttpErrorResponse) => this.showError(err, 'Löschen ist fehlgeschlagen.'),
    });
  }

  private showError(err: HttpErrorResponse, fallback: string): void {
    this.busy.set(false);
    this.editing.set(null);
    this.errorMessage.set(apiErrorMessage(err, fallback));
  }
}
