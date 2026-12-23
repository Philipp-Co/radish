import { Component, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { PlayerIdentity } from '../../../core/api.service';
import { SocialService } from '../../../core/social.service';
import { ChatComponent } from './chat.component';
import { FriendListComponent } from './friend-list.component';

/**
 * @brief Das einklappbare Freunde-Panel unten rechts auf jeder Seite unter /games.
 *
 * Eingeklappt nur ein Knopf mit der Zahl dessen, was auf den Spieler wartet;
 * aufgeklappt die Freundesliste oder ein Gespraech. Solange das Panel lebt, fragt
 * SocialService ab. Braucht die Rolle "Player" (siehe GamesShellComponent).
 */
@Component({
  selector: 'app-social-panel',
  imports: [ChatComponent, FriendListComponent],
  template: `
    @if (open()) {
      <section class="card panel" aria-label="Freunde">
        <div class="list-header">
          @if (partner(); as player) {
            <button type="button" aria-label="Zurück zur Liste" (click)="show(null)">←</button>
            <h2 class="partner" [title]="player.name">{{ player.name }}</h2>
          } @else {
            <h2>Freunde</h2>
          }
          <button type="button" aria-label="Einklappen" (click)="open.set(false)">–</button>
        </div>
        @if (social.errorMessage(); as message) {
          <p class="error" role="alert">{{ message }}</p>
        }
        @if (partner(); as player) {
          <app-chat [partner]="player" (closed)="show(null)" (lobbyEntered)="goToLobby()" />
        } @else {
          <app-friend-list (openChat)="show($event)" (lobbyEntered)="goToLobby()" />
        }
      </section>
    } @else {
      <button type="button" class="toggle" (click)="open.set(true)">
        Freunde
        @if (social.attentionCount(); as count) {
          ({{ count }})
        }
      </button>
    }
  `,
  styles: [
    `
      :host {
        position: fixed;
        right: 1rem;
        bottom: 1rem;
        z-index: 20;
        max-width: calc(100vw - 2rem);
      }
      .panel {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
        width: 22rem;
        max-width: 100%;
        max-height: calc(100dvh - 5rem);
        padding: 1rem;
        border-color: var(--button-hover);
      }
      .list-header h2 {
        margin: 0;
        font-size: 1rem;
      }
      .partner {
        flex: 1;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        text-transform: none;
      }
      .list-header button {
        padding: 0.45rem 0.9rem;
      }
      .error {
        margin: 0;
      }
      @media (max-width: 480px) {
        :host {
          right: 0.5rem;
          bottom: 0.5rem;
          max-width: calc(100vw - 1rem);
        }
        .panel {
          width: calc(100vw - 1rem);
        }
      }
    `,
  ],
})
export class SocialPanelComponent implements OnInit, OnDestroy {
  protected readonly social = inject(SocialService);
  private readonly router = inject(Router);

  protected readonly open = signal(false);
  protected readonly partner = signal<PlayerIdentity | null>(null);

  ngOnInit(): void {
    this.social.start();
  }

  ngOnDestroy(): void {
    this.social.stop();
  }

  protected show(partner: PlayerIdentity | null): void {
    this.social.errorMessage.set(null);
    this.partner.set(partner);
  }

  protected goToLobby(): void {
    this.open.set(false);
    void this.router.navigate(['/games/lobby']);
  }
}
