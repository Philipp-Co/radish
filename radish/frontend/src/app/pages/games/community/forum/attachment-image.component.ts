import { Component, Input, inject } from '@angular/core';

import { ApiService } from '../../../../core/api.service';
import { ApiImageComponent } from '../../../../shared/api-image/api-image.component';

/**
 * @brief Ein Bild eines Posts als kleine Vorschau; ein Klick zeigt es gross.
 *
 * Laedt beim Erzeugen das ganze Bild (ApiImageComponent). Wer es erst in Sicht laden will, erzeugt die
 * Komponente erst dann (PostAttachmentsComponent).
 */
@Component({
  selector: 'app-attachment-image',
  imports: [ApiImageComponent],
  template: `<app-api-image [imageId]="attachmentId" [load]="load" [label]="label" />`,
  styles: [
    `
      :host {
        display: block;
        height: 100%;
      }
    `,
  ],
})
export class AttachmentImageComponent {
  /** @brief Id des Bilds; aendert sich nicht, solange die Komponente steht. */
  @Input({ required: true }) attachmentId!: string;
  /** @brief Was Vorleseprogramme zum Bild sagen; steht auch ueber dem grossen. */
  @Input({ required: true }) label!: string;

  private readonly api = inject(ApiService);

  protected readonly load = (id: string) => this.api.forumAttachmentBlob(id);
}
