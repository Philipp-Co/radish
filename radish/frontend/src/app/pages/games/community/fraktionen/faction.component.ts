import { ViewportScroller } from '@angular/common';
import { Component, DestroyRef, Injector, afterNextRender, computed, inject } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { filter, take } from 'rxjs';

import { ApiService, FactionPage } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { ApiImageComponent } from '../../../../shared/api-image/api-image.component';
import { ArticleRef, contentsOf, equipmentEntries, statLegend, unitEntries, weaponEntries } from './arsenal';
import { ArsenalEntriesComponent } from './arsenal-entries.component';
import { ArticleEditorComponent } from './article-editor.component';
import { FactionStore } from './faction-store';
import { FactionUnitsComponent } from './faction-units.component';

const SPACE_BELOW_TOPBAR = 72;

/**
 * @brief Seite einer Fraktion unter /games/community/fraktionen/<name>: Banner, Inhaltsverzeichnis, Text und Arsenal.
 *
 * Die Werte kommen aus dem Armeekatalog, Texte und Bilder pflegen Fluff-Admins gleich hier. Kommt jemand mit einer
 * Sprungmarke, rollt die Seite nach dem ersten Laden dorthin; der Router selbst kann das nicht, weil es das Ziel
 * beim Seitenwechsel noch nicht gibt. Solange die Seite steht, halten alle Sprungmarken Abstand zur mitlaufenden
 * Kopfleiste; scroll-margin-top wertet der Router nicht aus.
 */
@Component({
  selector: 'app-faction',
  imports: [ApiImageComponent, ArsenalEntriesComponent, ArticleEditorComponent, FactionUnitsComponent, RouterLink],
  providers: [FactionStore],
  template: `
    @if (store.loadError(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (view(); as current) {
      @for (id of current.bannerIds; track id) {
        <app-api-image class="banner" [imageId]="id" [load]="loadImage" [label]="'Banner: ' + current.page.name" />
      }

      @if (current.contents.length > 0) {
        <nav class="card contents" aria-labelledby="inhalt">
          <h3 id="inhalt">Inhalt</h3>
          <ol>
            @for (item of current.contents; track item.anchor) {
              <li>
                <a [routerLink]="[]" [fragment]="item.anchor">{{ item.label }}</a>
                @if (item.children.length > 0) {
                  <ol>
                    @for (child of item.children; track child.anchor) {
                      <li><a [routerLink]="[]" [fragment]="child.anchor">{{ child.label }}</a></li>
                    }
                  </ol>
                }
              </li>
            }
          </ol>
        </nav>
      }

      <h2>{{ current.page.name }}</h2>
      @if (current.page.text || auth.isFluffAdmin()) {
        <section class="card description" id="beschreibung" aria-label="Beschreibung">
          @if (current.page.text && !store.isEditing(factionRef)) {
            <p class="text">{{ current.page.text }}</p>
          }
          @if (auth.isFluffAdmin()) {
            <app-article-editor [ref]="factionRef" [title]="current.page.name" [fluff]="current.page" />
          }
        </section>
      }

      <h2>Arsenal</h2>
      @if (current.legend.length > 0) {
        <p class="muted">
          @for (stat of current.legend; track stat.short; let last = $last) {
            <strong>{{ stat.short }}</strong> {{ stat.label }}{{ last ? '' : '\u00a0· ' }}
          }
        </p>
      } @else {
        <p class="muted">Der Armeekatalog enthält zu dieser Fraktion noch keine Einheiten und Waffen.</p>
      }
      <app-faction-units [units]="current.units" />
      <app-arsenal-entries heading="Waffen" anchor="waffen" [entries]="current.weapons" />
      <app-arsenal-entries heading="Ausrüstung" anchor="ausruestung" [entries]="current.equipment" />
    } @else if (!store.loadError()) {
      <p class="muted">Lade...</p>
    }
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }
      h2,
      h3,
      p {
        margin: 0;
      }
      h2 {
        font-size: 1.5rem;
        overflow-wrap: anywhere;
        hyphens: auto;
      }
      .contents h3 {
        margin-bottom: 0.5rem;
        font-size: 1rem;
      }
      .contents ol {
        margin: 0;
        padding-left: 1.25rem;
        line-height: 1.5;
        overflow-wrap: anywhere;
      }
      .contents li {
        margin: 0.2rem 0;
      }
      .description {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      .text {
        line-height: 1.5;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      app-faction-units:empty,
      app-arsenal-entries:empty {
        display: none;
      }
    `,
  ],
})
export class FactionComponent {
  private readonly api = inject(ApiService);
  private readonly injector = inject(Injector);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly scroller = inject(ViewportScroller);
  protected readonly auth = inject(AuthService);
  protected readonly store = inject(FactionStore);

  protected readonly factionRef: ArticleRef = { kind: 'faction', name: '' };
  protected readonly loadImage = (id: string) => this.api.factionImageBlob(id);
  protected readonly view = computed(() => {
    const page = this.store.page();
    return page && this.viewOf(page);
  });

  constructor() {
    this.scroller.setOffset([0, SPACE_BELOW_TOPBAR]);
    inject(DestroyRef).onDestroy(() => this.scroller.setOffset([0, 0]));
    this.route.paramMap
      .pipe(takeUntilDestroyed())
      .subscribe((params) => this.store.open(params.get('name') as string));
    toObservable(this.store.page)
      .pipe(
        filter((page) => page !== null),
        take(1),
      )
      .subscribe(() => this.scrollToLinkedEntry());
  }

  private viewOf(page: FactionPage) {
    return {
      page,
      bannerIds: page.image_id ? [page.image_id] : [],
      contents: contentsOf(page),
      legend: statLegend(page),
      units: unitEntries(page),
      weapons: weaponEntries(page),
      equipment: equipmentEntries(page),
    };
  }

  private scrollToLinkedEntry(): void {
    const { fragment } = this.router.parseUrl(this.router.url);
    if (fragment) {
      afterNextRender(() => this.scroller.scrollToAnchor(fragment), { injector: this.injector });
    }
  }
}
