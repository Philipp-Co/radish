import { Component, DestroyRef, Input, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';

import { ApiService } from '../../../../core/api.service';
import { ImageLightboxComponent } from '../../../../shared/image-lightbox/image-lightbox.component';

/**
 * @brief Ein Bild eines Posts als kleine Vorschau; ein Klick zeigt es gross.
 *
 * Laedt beim Erzeugen das ganze Bild, eine kleinere Fassung liefert das Backend nicht. Wer es erst in Sicht
 * laden will, erzeugt die Komponente erst dann (PostAttachmentsComponent).
 */
@Component({
  selector: 'app-attachment-image',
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
export class AttachmentImageComponent implements OnInit {
  /** @brief Id des Bilds; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) attachmentId!: string;
  /** @brief Was Vorleseprogramme zum Bild sagen; steht auch ueber dem grossen. */
  @Input({ required: true }) label!: string;

  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly url = signal<string | null>(null);
  protected readonly failed = signal(false);
  protected readonly opened = signal(false);

  ngOnInit(): void {
    this.api
      .forumAttachmentBlob(this.attachmentId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({ next: (image) => this.show(image), error: () => this.failed.set(true) });
  }

  private show(image: Blob): void {
    const url = URL.createObjectURL(image);
    this.destroyRef.onDestroy(() => URL.revokeObjectURL(url));
    this.url.set(url);
  }
}
