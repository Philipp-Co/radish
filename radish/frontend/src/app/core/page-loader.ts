import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { EMPTY, Observable, Subject, catchError, switchMap } from 'rxjs';

import { apiErrorMessage } from './api-error';

/**
 * @brief Haelt eine Seite einer Liste, die das Backend seitenweise liefert; eine neue ersetzt die alte.
 *
 * Nur in einem Injektionskontext erzeugen, z.B. als Feld einer Komponente: Mit ihr endet auch das Laden.
 */
export class PageLoader<P> {
  private readonly requests = new Subject<number>();
  private readonly loaded = signal<P | null>(null);
  private readonly failure = signal<string | null>(null);
  private readonly loading = signal(false);

  /** @brief Die zuletzt geladene Seite; null, solange noch keine da ist. */
  readonly page = this.loaded.asReadonly();
  /** @brief Warum das letzte Laden fehlschlug, sonst null; die alte Seite bleibt dann stehen. */
  readonly error = this.failure.asReadonly();
  /** @brief Ob gerade eine Seite unterwegs ist. */
  readonly busy = this.loading.asReadonly();

  /**
   * @brief Bereitet das Laden vor, laedt aber noch nichts.
   *
   * @param load Holt die Seite mit dieser Nummer (ab 1).
   * @param fallback Fehlermeldung, wenn das Backend keine nennt.
   */
  constructor(load: (page: number) => Observable<P>, fallback: string) {
    this.requests
      .pipe(
        switchMap((page) => load(page).pipe(catchError((err: HttpErrorResponse) => this.fail(err, fallback)))),
        takeUntilDestroyed(),
      )
      .subscribe((page) => {
        this.loaded.set(page);
        this.failure.set(null);
        this.loading.set(false);
      });
  }

  /**
   * @brief Laedt eine Seite; eine noch laufende Anfrage wird verworfen.
   *
   * @param page Nummer der Seite, ab 1.
   */
  request(page: number): void {
    this.loading.set(true);
    this.requests.next(page);
  }

  private fail(err: HttpErrorResponse, fallback: string): typeof EMPTY {
    this.failure.set(apiErrorMessage(err, fallback));
    this.loading.set(false);
    return EMPTY;
  }
}
