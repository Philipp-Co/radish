import { HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { EMPTY, Observable, Subject, catchError, defer, finalize, forkJoin, of, switchMap } from 'rxjs';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, FactionArticle, FactionPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ArticleRef, sameArticle } from './arsenal';

/**
 * @brief Zustand der Seite einer Fraktion: was sie zeigt und was ein Fluff-Admin gerade daran pflegt.
 *
 * Die Seite stellt den Store bereit, er lebt so lange wie sie. Nach jedem Speichern laedt er neu, auch nach einem
 * Fehler: Nach einem Timeout kann die Aenderung trotzdem gespeichert sein.
 */
@Injectable()
export class FactionStore {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);
  private readonly requests = new Subject<string>();
  private readonly articles = signal<FactionArticle[]>([]);
  private readonly editing = signal<ArticleRef | null>(null);
  private readonly saving = signal(false);
  private readonly loading = signal(false);
  private name = '';

  /** @brief Die Fraktion; null, solange sie noch nicht geladen ist. */
  readonly page = signal<FactionPage | null>(null);
  /** @brief Warum sie nicht zu laden war, auch weil der Armeekatalog sie nicht kennt; sonst null. */
  readonly loadError = signal<string | null>(null);
  /**
   * @brief Ob gerade nichts Weiteres gepflegt werden darf.
   *
   * Auch solange geladen wird und nach einem Fehler dabei: Ein Formular begaenne sonst mit einem alten Text.
   */
  readonly locked = computed(
    () => this.editing() !== null || this.saving() || this.loading() || this.loadError() !== null,
  );

  constructor() {
    this.requests
      .pipe(
        switchMap((name) => this.request(name)),
        takeUntilDestroyed(),
      )
      .subscribe(({ page, articles }) => {
        this.page.set(page);
        this.articles.set(articles.filter(({ faction }) => faction === page.name));
        this.loading.set(false);
      });
  }

  /** @brief Zeigt eine andere Fraktion; was zur bisherigen geladen ist, verschwindet sofort. */
  open(name: string): void {
    this.name = name;
    this.page.set(null);
    this.reload();
  }

  /** @brief Ob das Formular zu diesem Eintrag offen ist; es ist hoechstens eines offen. */
  isEditing(ref: ArticleRef): boolean {
    const current = this.editing();
    return current !== null && sameArticle(current, ref);
  }

  /** @brief Oeffnet das Formular zu einem Eintrag. */
  edit(ref: ArticleRef): void {
    this.editing.set(ref);
  }

  /** @brief Schliesst das Formular zu diesem Eintrag; ein anderes bleibt offen. */
  stopEditing(ref: ArticleRef): void {
    if (this.isEditing(ref)) {
      this.editing.set(null);
    }
  }

  /** @brief Speichert den Text zu einem Eintrag, leer nimmt ihn zurueck; Fehler wie bei ApiService.createFactionArticle. */
  saveText(ref: ArticleRef, text: string): Observable<FactionArticle> {
    return this.save(() => {
      const article = this.articleOf(ref);
      return article ? this.api.updateFactionArticle(article.id, this.input(ref, text)) : this.create(ref, text);
    });
  }

  /** @brief Setzt das Bild zu einem Eintrag, bei der Fraktion ihr Banner; Fehler wie bei ApiService.uploadFactionArticleImage. */
  saveImage(ref: ArticleRef, file: File): Observable<FactionArticle> {
    return this.save(() => {
      const article = this.articleOf(ref);
      const target = article ? of(article) : this.create(ref, '');
      return target.pipe(switchMap(({ id }) => this.api.uploadFactionArticleImage(id, file)));
    });
  }

  /** @brief Entfernt das Bild zu einem Eintrag; ohne Artikel geschieht nichts. */
  removeImage(ref: ArticleRef): Observable<void> {
    return this.save(() => {
      const article = this.articleOf(ref);
      return article ? this.api.deleteFactionArticleImage(article.id) : EMPTY;
    });
  }

  private save<T>(action: () => Observable<T>): Observable<T> {
    return defer(() => {
      this.saving.set(true);
      return action();
    }).pipe(
      finalize(() => {
        this.saving.set(false);
        this.reload();
      }),
    );
  }

  private create(ref: ArticleRef, text: string): Observable<FactionArticle> {
    return this.api.createFactionArticle(this.input(ref, text));
  }

  private input({ kind, name }: ArticleRef, text: string) {
    return { kind, faction: this.name, name, text };
  }

  private articleOf(ref: ArticleRef): FactionArticle | undefined {
    return this.articles().find((article) => sameArticle(article, ref));
  }

  private reload(): void {
    this.loading.set(true);
    this.loadError.set(null);
    this.requests.next(this.name);
  }

  private request(name: string): Observable<{ page: FactionPage; articles: FactionArticle[] }> {
    const articles = this.auth.isFluffAdmin() ? this.api.listFactionArticles() : of([]);
    return forkJoin({ page: this.api.getFaction(name), articles }).pipe(
      catchError((err: HttpErrorResponse) => {
        this.loadError.set(apiErrorMessage(err, 'Die Fraktion konnte nicht geladen werden.'));
        this.loading.set(false);
        return EMPTY;
      }),
    );
  }
}
