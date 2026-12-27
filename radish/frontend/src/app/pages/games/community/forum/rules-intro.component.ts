import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService, ForumRulesIntro } from '../../../../core/api.service';
import { AuthService } from '../../../../core/auth.service';
import { TextFormComponent } from '../../../../shared/text-form/text-form.component';
import { RULES_INTRO_FIELDS } from './forum-fields';

/**
 * @brief Der freie Text oben auf der Regelseite des Forums; ohne Text zeigt er normalen Benutzern nichts.
 *
 * Hinzufuegen, aendern und leeren sehen nur Forum-Admins, durchgesetzt wird das im Backend.
 */
@Component({
  selector: 'app-rules-intro',
  imports: [TextFormComponent],
  template: `
    @if (loadError(); as message) {
      <p class="error" role="alert">{{ message }}</p>
    }
    @if (intro(); as current) {
      @if (editing()) {
        <app-text-form
          heading="Text der Regelseite"
          [fields]="fields"
          [values]="current"
          [store]="update"
          (saved)="show($event)"
          (cancelled)="editing.set(false)"
        />
      } @else {
        @if (current.content) {
          <section class="card" aria-label="Einleitung">
            <p class="text">{{ current.content }}</p>
          </section>
        }
        @if (auth.isForumAdmin()) {
          <button type="button" class="edit" (click)="editing.set(true)">
            {{ current.content ? 'Text ändern' : 'Text hinzufügen' }}
          </button>
        }
      }
    }
  `,
  styles: [
    `
      /* Ohne eigenen Kasten: sonst bliebe ohne Text ein doppelter Abstand stehen. */
      :host {
        display: contents;
      }
      p {
        margin: 0;
      }
      .text {
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .edit {
        align-self: center;
      }
    `,
  ],
})
export class RulesIntroComponent implements OnInit {
  private readonly api = inject(ApiService);
  protected readonly auth = inject(AuthService);

  protected readonly fields = RULES_INTRO_FIELDS;
  protected readonly update = (input: ForumRulesIntro) => this.api.updateForumRulesIntro(input);
  protected readonly intro = signal<ForumRulesIntro | null>(null);
  protected readonly loadError = signal<string | null>(null);
  protected readonly editing = signal(false);

  ngOnInit(): void {
    this.api.getForumRulesIntro().subscribe({
      next: (intro) => this.intro.set(intro),
      error: (err: HttpErrorResponse) =>
        this.loadError.set(apiErrorMessage(err, 'Der Text konnte nicht geladen werden.')),
    });
  }

  protected show(intro: ForumRulesIntro): void {
    this.intro.set(intro);
    this.editing.set(false);
  }
}
