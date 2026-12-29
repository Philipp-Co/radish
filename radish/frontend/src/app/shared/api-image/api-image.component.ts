import { Component, DestroyRef, Input, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable } from 'rxjs';

import { ImageLightboxComponent } from '../image-lightbox/image-lightbox.component';

/**
 * @brief Ein Bild, das nur mit Token zu laden ist; ein Klick zeigt es gross.
 *
 * Laedt beim Erzeugen das ganze Bild, eine kleinere Fassung liefert das Backend nicht. Wer es erst in Sicht
 * laden will, erzeugt die Komponente erst dann (@defer). Hat der Rahmen darum eine Hoehe, passt sich das Bild
 * unbeschnitten ein; sonst ist es so breit wie der Rahmen und so hoch, wie sein Seitenverhaeltnis verlangt.
 */
@Component({
  selector: 'app-api-image',
  imports: [ImageLightboxComponent],
  template: `
    @if (url(); as src) {
      <button type="button" title="Groß anzeigen" (click)="opened.set(true)">
        <img [src]="src" [alt]="label" />
      </button>
      @if (opened()) {
        <app-image-lightbox [src]="src" [name]="label" [fit]="true" (closed)="opened.set(false)" />
      }
    } @else if (failed()) {
      <p class="error">Bild konnte nicht geladen werden.</p>
    } @else {
      <p class="muted">Lade...</p>
    }
  `,
  styles: [
    `
      :host {
        display: block;
        height: 100%;
      }
      button {
        display: block;
        width: 100%;
        height: 100%;
        padding: 0;
        overflow: hidden;
        cursor: zoom-in;
      }
      img {
        display: block;
        width: 100%;
        height: 100%;
        object-fit: contain;
      }
      p {
        margin: 0;
        font-size: 0.8rem;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class ApiImageComponent implements OnInit {
  /** @brief Id des Bilds; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) imageId!: string;
  /** @brief Laedt das Bild zu einer Id, z.B. eine Methode von ApiService. */
  @Input({ required: true }) load!: (imageId: string) => Observable<Blob>;
  /** @brief Was Vorleseprogramme zum Bild sagen; steht auch ueber dem grossen. */
  @Input({ required: true }) label!: string;

  private readonly destroyRef = inject(DestroyRef);

  protected readonly url = signal<string | null>(null);
  protected readonly failed = signal(false);
  protected readonly opened = signal(false);

  ngOnInit(): void {
    this.load(this.imageId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({ next: (image) => this.show(image), error: () => this.failed.set(true) });
  }

  private show(image: Blob): void {
    const url = URL.createObjectURL(image);
    this.destroyRef.onDestroy(() => URL.revokeObjectURL(url));
    this.url.set(url);
  }
}
