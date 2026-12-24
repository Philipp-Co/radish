import { DatePipe } from '@angular/common';
import { Component, Input } from '@angular/core';

import { Post } from '../../core/api.service';

/**
 * @brief Ein Beitrag der Community (News, "Radish sucht") als Karte: Titel, Zeitpunkt und Text.
 *
 * Der Text erscheint als reiner Text mit seinen Zeilenumbruechen. Der Titel ist eine h3; die
 * Ueberschrift darueber gehoert der Seite. Was zwischen den Tags steht (z.B. Knoepfe), erscheint
 * unter dem Text.
 */
@Component({
  selector: 'app-post-card',
  imports: [DatePipe],
  template: `
    <article class="card text-card">
      <h3>{{ post.title }}</h3>
      <p class="entry-meta">
        <time [attr.datetime]="date">{{ date | date: 'dd.MM.yyyy HH:mm' }}</time>
      </p>
      <p class="text">{{ post.text }}</p>
      <ng-content />
    </article>
  `,
  styles: [
    `
      h3 {
        margin: 0 0 0.25rem;
        font-size: 1rem;
      }
      .text {
        margin-top: 0.75rem;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class PostCardComponent {
  /** @brief Der Beitrag. */
  @Input({ required: true }) post!: Post;
  /** @brief Der Zeitpunkt unter dem Titel, in ISO 8601. */
  @Input({ required: true }) date!: string;
}
