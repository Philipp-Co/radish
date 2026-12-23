import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { apiErrorMessage } from '../../../core/api-error';
import { ApiService } from '../../../core/api.service';

/** @brief Erstellt ein Spiel; Punkte und Armee waehlt man danach in der Lobby (LobbySetupComponent). */
@Component({
  selector: 'app-game-create',
  imports: [FormsModule],
  template: `
    <section class="card">
      <h2>Spiel erstellen</h2>

      @if (errorMessage(); as message) {
        <p class="error">{{ message }}</p>
      }

      <form (ngSubmit)="createGame()">
        <label>
          Name
          <input type="text" name="name" [(ngModel)]="name" required />
        </label>
        <label>
          Passwort
          <input type="password" name="password" [(ngModel)]="password" required />
        </label>
        <button type="submit" [disabled]="creating() || !canCreate()">Erstellen</button>
      </form>
    </section>
  `,
  styles: [
    `
      form {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
      }
      label {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        font-size: 0.9rem;
      }
    `,
  ],
})
export class GameCreateComponent {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly creating = signal(false);
  readonly errorMessage = signal<string | null>(null);

  name = '';
  password = '';

  canCreate(): boolean {
    return !!this.name && !!this.password;
  }

  createGame(): void {
    if (!this.canCreate()) {
      return;
    }
    this.creating.set(true);
    this.errorMessage.set(null);
    this.api.createGame(this.name, this.password).subscribe({
      next: () => {
        this.creating.set(false);
        // Erst in die Lobby: das Spiel laeuft erst, wenn der Host es gestartet
        // und die Spielinstanz sich bereit gemeldet hat -- dann fuehrt die
        // Lobby selbst weiter auf "Aktuelles Spiel" (siehe LobbyComponent).
        void this.router.navigate(['/games/lobby']);
      },
      error: (err: HttpErrorResponse) => {
        this.creating.set(false);
        this.errorMessage.set(apiErrorMessage(err, 'Spiel konnte nicht erstellt werden.'));
      },
    });
  }
}
