import { Component, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-login',
  imports: [RouterLink],
  template: `
    <main class="login-page">
      <div class="card">
        <h1>radish</h1>
        <p class="muted">
          Melde dich an, um Spiele zu erstellen, ihnen beizutreten und zu spielen.
        </p>
        <button (click)="login()">Mit Keycloak einloggen</button>
        <a routerLink="/" class="back">&larr; Zur Startseite</a>
      </div>
    </main>
  `,
  styles: [
    `
      :host {
        flex: 1;
        display: flex;
      }
      .login-page {
        flex: 1;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 1rem;
      }
      .card {
        max-width: 360px;
        width: 100%;
        text-align: center;
      }
      button {
        width: 100%;
        margin-top: 1rem;
      }
      .back {
        display: inline-block;
        margin-top: 1rem;
        font-size: 0.875rem;
      }
    `,
  ],
})
export class LoginComponent {
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);

  login(): void {
    // "redirect" wird vom authGuard gesetzt, wenn ein Aufruf einer
    // geschuetzten Route (z.B. /games) hierher umgeleitet hat.
    const redirect = this.route.snapshot.queryParamMap.get('redirect') ?? '/games';
    void this.auth.login(redirect);
  }
}
