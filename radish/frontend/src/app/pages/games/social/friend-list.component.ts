import { Component, EventEmitter, Output, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService, PlayerIdentity } from '../../../core/api.service';
import { ChatHistoryService } from '../../../core/chat-history.service';
import { SocialService } from '../../../core/social.service';
import { otherPartners } from './social';

/**
 * @brief Die Listenansicht des Freunde-Panels: Suche, Einladungen, Anfragen, Freunde und uebrige Gespraeche.
 *
 * Leere Abschnitte fehlen. Fehler der Aktionen stehen in SocialService.errorMessage.
 */
@Component({
  selector: 'app-friend-list',
  imports: [FormsModule],
  template: `
    <form class="search" (ngSubmit)="search()">
      <input
        type="text"
        name="playerName"
        placeholder="Ganzer Name"
        aria-label="Name des Spielers"
        [(ngModel)]="searchName"
      />
      <button type="submit" [disabled]="social.busy() || !searchName.trim()">Suchen</button>
    </form>
    @if (found(); as player) {
      <ul class="entry-list found">
        <li class="entry">
          <button type="button" class="name entry-title" (click)="openChat.emit(player)">{{ player.name }}</button>
          @if (canRequest()) {
            <div class="entry-actions">
              <button type="button" [disabled]="social.busy()" (click)="request(player)">Anfrage senden</button>
            </div>
          }
        </li>
      </ul>
    }

    @if (social.invitations().length > 0) {
      <h3>Einladungen</h3>
      <ul class="entry-list invitations">
        @for (player of social.invitations(); track player.identifier) {
          <li class="entry">
            <button type="button" class="name entry-title" (click)="openChat.emit(player)">{{ player.name }}</button>
            <div class="entry-actions">
              <button type="button" [disabled]="social.busy()" (click)="acceptInvitation(player)">Annehmen</button>
              <button type="button" [disabled]="social.busy()" (click)="declineInvitation(player)">Nein</button>
            </div>
          </li>
        }
      </ul>
    }

    @if (social.friends().incoming.length > 0) {
      <h3>Anfragen</h3>
      <ul class="entry-list incoming">
        @for (player of social.friends().incoming; track player.identifier) {
          <li class="entry">
            <button type="button" class="name entry-title" (click)="openChat.emit(player)">{{ player.name }}</button>
            <div class="entry-actions">
              <button type="button" [disabled]="social.busy()" (click)="request(player)">Annehmen</button>
              <button type="button" [disabled]="social.busy()" (click)="endFriendship(player)">Nein</button>
            </div>
          </li>
        }
      </ul>
    }

    @if (social.friends().friends.length > 0) {
      <h3>Freunde</h3>
      <ul class="entry-list friends">
        @for (player of social.friends().friends; track player.identifier) {
          <li class="entry">
            <button type="button" class="name entry-title" (click)="openChat.emit(player)">
              {{ player.name }}
              @if (social.newsFrom().has(player.identifier)) {
                <span class="news" role="img" aria-label="neue Nachricht">●</span>
              }
            </button>
            <div class="entry-actions">
              <button type="button" [disabled]="social.busy()" (click)="invite(player)">Einladen</button>
            </div>
          </li>
        }
      </ul>
    } @else {
      <p class="muted">Du hast noch keine Freunde. Suche nach dem ganzen Namen eines Spielers.</p>
    }

    @if (others().length > 0) {
      <h3>Andere Gespräche</h3>
      <ul class="entry-list others">
        @for (player of others(); track player.identifier) {
          <li class="entry">
            <button type="button" class="name entry-title" (click)="openChat.emit(player)">
              {{ player.name }}
              @if (social.newsFrom().has(player.identifier)) {
                <span class="news" role="img" aria-label="neue Nachricht">●</span>
              }
            </button>
          </li>
        }
      </ul>
    }

    @if (social.friends().outgoing.length > 0) {
      <details>
        <summary>Gesendet ({{ social.friends().outgoing.length }})</summary>
        <ul class="entry-list outgoing">
          @for (player of social.friends().outgoing; track player.identifier) {
            <li class="entry">
              <span class="entry-info entry-title">{{ player.name }}</span>
              <div class="entry-actions">
                <button type="button" [disabled]="social.busy()" (click)="endFriendship(player)">Zurückziehen</button>
              </div>
            </li>
          }
        </ul>
      </details>
    }
    @if (social.friends().ignored.length > 0) {
      <details>
        <summary>Ignoriert ({{ social.friends().ignored.length }})</summary>
        <ul class="entry-list ignored">
          @for (player of social.friends().ignored; track player.identifier) {
            <li class="entry">
              <span class="entry-info entry-title">{{ player.name }}</span>
              <div class="entry-actions">
                <button type="button" [disabled]="social.busy()" (click)="stopIgnoring(player)">Aufheben</button>
              </div>
            </li>
          }
        </ul>
      </details>
    }
  `,
  styles: [
    `
      :host {
        display: block;
        overflow-y: auto;
      }
      .search {
        display: flex;
        gap: 0.5rem;
      }
      .search input {
        flex: 1;
        min-width: 0;
      }
      h3 {
        margin: 1rem 0 0;
        font-size: 0.8rem;
      }
      /* Der Name ist ein Knopf (oeffnet das Gespraech), sieht aber aus wie ein Titel. */
      .name {
        flex: 1;
        min-width: 0;
        padding: 0.6rem 0;
        border: none;
        background: none;
        color: var(--accent);
        text-align: left;
      }
      .entry {
        padding: 0.25rem 0;
      }
      .news {
        color: var(--heading);
      }
      .entry-actions button {
        padding: 0.45rem 0.7rem;
      }
      details {
        margin-top: 1rem;
      }
      summary {
        padding: 0.4rem 0;
        cursor: pointer;
      }
    `,
  ],
})
export class FriendListComponent {
  private readonly api = inject(ApiService);
  private readonly history = inject(ChatHistoryService);
  protected readonly social = inject(SocialService);

  /** @brief Der Spieler, dessen Gespraech geoeffnet werden soll. */
  @Output() readonly openChat = new EventEmitter<PlayerIdentity>();
  /** @brief Der Spieler sitzt jetzt in einer Lobby, weil er eingeladen oder angenommen hat. */
  @Output() readonly lobbyEntered = new EventEmitter<void>();

  protected searchName = '';
  protected readonly found = signal<PlayerIdentity | null>(null);
  protected readonly others = computed(() =>
    otherPartners(this.social.chats(), this.history.conversations(), this.social.friends()),
  );
  protected readonly canRequest = computed(() => {
    const { friends, outgoing } = this.social.friends();
    return ![...friends, ...outgoing].some((player) => player.identifier === this.found()?.identifier);
  });

  protected search(): void {
    this.found.set(null);
    this.social.perform(this.api.findPlayer(this.searchName.trim()), 'Suche ist fehlgeschlagen.', (player) =>
      this.found.set(player),
    );
  }

  protected request(player: PlayerIdentity): void {
    this.social.perform(this.api.befriend(player.identifier), 'Anfrage konnte nicht gesendet werden.');
  }

  protected endFriendship(player: PlayerIdentity): void {
    this.social.perform(this.api.endFriendship(player.identifier), 'Anfrage konnte nicht entfernt werden.');
  }

  protected stopIgnoring(player: PlayerIdentity): void {
    this.social.perform(this.api.stopIgnoring(player.identifier), 'Ignorieren konnte nicht aufgehoben werden.');
  }

  protected invite(player: PlayerIdentity): void {
    this.social.perform(this.api.invite(player.identifier), 'Einladung konnte nicht gesendet werden.', () =>
      this.lobbyEntered.emit(),
    );
  }

  protected acceptInvitation(player: PlayerIdentity): void {
    this.social.perform(
      this.api.acceptInvitation(player.identifier),
      'Einladung konnte nicht angenommen werden.',
      () => this.lobbyEntered.emit(),
    );
  }

  protected declineInvitation(player: PlayerIdentity): void {
    this.social.perform(this.api.declineInvitation(player.identifier), 'Einladung konnte nicht abgelehnt werden.');
  }
}
