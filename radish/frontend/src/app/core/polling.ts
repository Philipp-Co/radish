import { Observable, catchError, interval, of, startWith, switchMap } from 'rxjs';

/**
 * @brief Fragt sofort und danach im Takt, bis der Abnehmer das Abo beendet.
 *
 * Eine Anfrage, die beim naechsten Takt noch laeuft, wird durch die neue ersetzt.
 *
 * @param intervalMs Abstand zwischen zwei Anfragen in Millisekunden.
 * @param request Startet eine Anfrage; wird je Takt einmal gerufen.
 * @return Je Anfrage die Antwort oder null, wenn sie fehlschlug. Ein Fehler
 *         beendet die Abfrage nicht.
 */
export function poll<T>(intervalMs: number, request: () => Observable<T>): Observable<T | null> {
  return interval(intervalMs).pipe(
    startWith(0),
    switchMap(() => request().pipe(catchError(() => of(null)))),
  );
}
