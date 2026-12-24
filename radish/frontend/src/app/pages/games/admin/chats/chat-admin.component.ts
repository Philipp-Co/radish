import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';

import { apiErrorMessage } from '../../../../core/api-error';
import { ApiService } from '../../../../core/api.service';

/**
 * @brief Loescht nach Rueckfrage alle Chatnachrichten aller Spieler.
 *
 * Gelesen werden sie hier nicht; einen Endpunkt dafuer gibt es bewusst nicht
 * (radish/backend/api/interfaces/admin/views/admin_chat_views.py).
 */
@Component({
  selector: 'app-chat-admin',
  template: `
    <section class="card">
      <div class="list-header">
        <h2>Chats</h2>
        <button type="button" class="danger" [disabled]="deleting()" (click)="deleteAll()">Alle löschen</button>
      </div>
      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }
      @if (deleted()) {
        <p role="status">Alle Nachrichten sind gelöscht.</p>
      }
      <p class="muted">
        Nachrichten zwischen Spielern bleiben gespeichert, bis sie hier gelöscht werden. Löschen lassen sich nur
        alle auf einmal, und nichts davon lässt sich wiederherstellen.
      </p>
    </section>
  `,
  styles: [
    `
      .danger {
        color: var(--danger);
      }
    `,
  ],
})
export class ChatAdminComponent {
  private readonly api = inject(ApiService);

  protected readonly deleting = signal(false);
  protected readonly deleted = signal(false);
  protected readonly errorMessage = signal<string | null>(null);

  protected deleteAll(): void {
    if (!window.confirm('Alle Chatnachrichten aller Spieler endgültig löschen?')) {
      return;
    }
    this.deleting.set(true);
    this.deleted.set(false);
    this.errorMessage.set(null);
    this.api.deleteAllChats().subscribe({
      next: () => {
        this.deleting.set(false);
        this.deleted.set(true);
      },
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        this.errorMessage.set(apiErrorMessage(err, 'Nachrichten konnten nicht gelöscht werden.'));
      },
    });
  }
}
