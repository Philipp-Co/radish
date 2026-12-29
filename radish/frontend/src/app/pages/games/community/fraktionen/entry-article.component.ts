import { Component, Input, inject } from '@angular/core';

import { ApiService, FactionFluff } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ApiImageComponent } from '../../../../shared/api-image/api-image.component';
import { ArticleRef } from './arsenal';
import { ArticleEditorComponent } from './article-editor.component';
import { FactionStore } from './faction-store';

/**
 * @brief Bild und Text zu einem Eintrag des Arsenals; fehlt beides, zeigt er Lesern nichts.
 *
 * Das Bild laedt erst, wenn es in Sicht kommt. Sein Platz hat eine feste Hoehe, damit beim Laden nichts springt.
 * Fluff-Admins koennen beides hier pflegen.
 */
@Component({
  selector: 'app-entry-article',
  imports: [ApiImageComponent, ArticleEditorComponent],
  template: `
    <div class="article">
      @for (id of imageIds; track id) {
        <div class="tile">
          @defer (on viewport) {
            <app-api-image [imageId]="id" [load]="loadImage" [label]="ref.name" />
          } @placeholder {
            <div class="placeholder"></div>
          } @error {
            <p class="error">Bild konnte nicht geladen werden.</p>
          }
        </div>
      }
      @if (fluff.text && !faction.isEditing(ref)) {
        <p class="text">{{ fluff.text }}</p>
      }
    </div>
    @if (auth.isFluffAdmin()) {
      <app-article-editor [ref]="ref" [title]="ref.name" [fluff]="fluff" />
    }
  `,
  styles: [
    `
      /* Ohne eigenen Kasten: sonst bliebe ohne Text und Bild ein doppelter Abstand stehen. */
      :host {
        display: contents;
      }
      .article {
        display: flex;
        gap: 1rem;
      }
      .article:empty {
        display: none;
      }
      .tile {
        flex: 0 0 12rem;
        height: 12rem;
        overflow: hidden;
      }
      .placeholder {
        height: 100%;
        border: 1px solid var(--border);
        border-radius: 6px;
      }
      p {
        margin: 0;
      }
      .text {
        min-width: 0;
        line-height: 1.5;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      @media (max-width: 480px) {
        .article {
          flex-direction: column;
        }
      }
    `,
  ],
})
export class EntryArticleComponent {
  /** @brief Wozu der Artikel gehoert. */
  @Input({ required: true }) ref!: ArticleRef;
  /** @brief Text und Bild, wie sie gespeichert sind. */
  @Input({ required: true }) fluff!: FactionFluff;

  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);
  protected readonly faction = inject(FactionStore);

  protected readonly loadImage = (id: string) => this.api.factionImageBlob(id);

  protected get imageIds(): string[] {
    return this.fluff.image_id ? [this.fluff.image_id] : [];
  }
}
