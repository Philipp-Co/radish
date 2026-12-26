import { DatePipe } from '@angular/common';
import { Component, EventEmitter, Input, OnDestroy, OnInit, Output, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { EMPTY, Observable, Subscription, expand, reduce, startWith, switchMap } from 'rxjs';

import { ApiService, CHAT_PAGE_SIZE, CHAT_TEXT_MAX_LENGTH, ChatMessage, PlayerIdentity } from '../../../core/api.service';
import { poll } from '../../../core/polling';
import { SocialService } from '../../../core/social.service';
import { hasGap, mergeMessages } from './social';

const POLL_INTERVAL_MS = 60_000;

/**
 * @brief Das Gespraech mit einem Spieler: Verlauf, Eingabe und was man sonst mit ihm tun kann.
 *
 * Laedt neue Nachrichten, solange es offen ist, sobald es Neues geben kann (SocialService.possibleNews),
 * dazu in langem Takt, und merkt sie als gesehen.
 * Der Partner wechselt nicht, solange die Komponente lebt.
 */
@Component({
  selector: 'app-chat',
  imports: [DatePipe, FormsModule],
  template: `
    <div class="actions">
      <button type="button" [disabled]="social.busy()" (click)="invite()">Einladen</button>
      @if (isFriend()) {
        <button type="button" [disabled]="social.busy()" (click)="endFriendship()">Entfernen</button>
      }
      <button type="button" [disabled]="social.busy()" (click)="ignore()">Ignorieren</button>
    </div>

    @if (pollFailed()) {
      <p class="error">Nachrichten konnten nicht geladen werden -- versuche es weiter...</p>
    }
    <div class="history">
      <div class="messages" aria-live="polite">
        @if (hasOlder()) {
          <button type="button" class="older" [disabled]="social.busy()" (click)="loadOlder()">Ältere laden</button>
        }
        @for (message of messages(); track message.id) {
          <div class="message" [class.own]="message.sender !== partner.identifier">
            <span class="entry-meta">
              {{ message.sender === partner.identifier ? partner.name : 'Du' }} ·
              {{ message.sent_at | date: 'dd.MM. HH:mm' }}
            </span>
            <span class="text">{{ message.text }}</span>
          </div>
        } @empty {
          <p class="muted">Noch keine Nachrichten.</p>
        }
      </div>
    </div>

    <form (ngSubmit)="send()">
      <input
        type="text"
        name="text"
        autocomplete="off"
        placeholder="Nachricht"
        aria-label="Nachricht"
        [maxlength]="maxLength"
        [(ngModel)]="text"
      />
      <span class="muted count">{{ text.length }}/{{ maxLength }}</span>
      <button type="submit" [disabled]="social.busy() || !text.trim()">Senden</button>
    </form>
  `,
  styles: [
    `
      :host {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
        min-height: 0;
      }
      .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
      }
      .actions button {
        padding: 0.45rem 0.7rem;
      }
      /* Umgekehrte Spalte um einen einzigen Block: so steht der Verlauf beim
         Oeffnen und bei neuen Nachrichten von selbst am unteren Ende. */
      .history {
        display: flex;
        flex-direction: column-reverse;
        height: 18rem;
        min-height: 6rem;
        overflow-y: auto;
        border-block: 1px solid var(--button-hover);
      }
      .messages {
        display: flex;
        flex-direction: column;
        gap: 0.6rem;
        padding: 0.6rem 0.25rem;
      }
      .older {
        align-self: center;
        padding: 0.45rem 0.7rem;
      }
      .message {
        display: flex;
        flex-direction: column;
        max-width: 85%;
      }
      .own {
        align-self: flex-end;
        text-align: right;
      }
      .text {
        overflow-wrap: anywhere;
      }
      form {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: flex-end;
        gap: 0.5rem;
      }
      form input {
        flex: 1 1 100%;
        min-width: 0;
      }
      .count {
        font-size: 0.8rem;
      }
      p {
        margin: 0;
      }
    `,
  ],
})
export class ChatComponent implements OnInit, OnDestroy {
  private readonly api = inject(ApiService);
  protected readonly social = inject(SocialService);

  /** @brief Der andere Spieler. */
  @Input({ required: true }) partner!: PlayerIdentity;
  /** @brief Das Gespraech soll zugehen, weil der Partner jetzt ignoriert wird. */
  @Output() readonly closed = new EventEmitter<void>();
  /** @brief Der Spieler sitzt jetzt in einer Lobby, weil er den Partner eingeladen hat. */
  @Output() readonly lobbyEntered = new EventEmitter<void>();

  protected readonly maxLength = CHAT_TEXT_MAX_LENGTH;
  protected readonly messages = signal<ChatMessage[]>([]);
  protected readonly hasOlder = signal(false);
  protected readonly pollFailed = signal(false);
  protected readonly isFriend = computed(() =>
    this.social.friends().friends.some((player) => player.identifier === this.partner.identifier),
  );
  protected text = '';

  private pollSubscription: Subscription | null = null;

  ngOnInit(): void {
    this.startPolling();
  }

  ngOnDestroy(): void {
    this.pollSubscription?.unsubscribe();
  }

  protected loadOlder(): void {
    const older = this.api.getMessages(this.partner.identifier, this.messages()[0].id);
    this.social.perform(older, 'Ältere Nachrichten konnten nicht geladen werden.', (page) => {
      this.messages.update((known) => mergeMessages(known, page));
      this.hasOlder.set(page.length === CHAT_PAGE_SIZE);
    });
  }

  protected send(): void {
    const text = this.text.trim();
    if (!text || this.social.busy()) {
      return;
    }
    this.social.perform(
      this.api.sendMessage(this.partner.identifier, text),
      'Nachricht konnte nicht gesendet werden.',
      () => {
        this.text = '';
        this.startPolling();
      },
    );
  }

  protected invite(): void {
    this.social.perform(this.api.invite(this.partner.identifier), 'Einladung konnte nicht gesendet werden.', () =>
      this.lobbyEntered.emit(),
    );
  }

  protected endFriendship(): void {
    if (window.confirm(`${this.partner.name} wirklich aus den Freunden entfernen?`)) {
      this.social.perform(
        this.api.endFriendship(this.partner.identifier),
        'Freundschaft konnte nicht beendet werden.',
      );
    }
  }

  protected ignore(): void {
    if (window.confirm(`${this.partner.name} wirklich ignorieren? Eine Freundschaft endet damit.`)) {
      this.social.perform(this.api.ignorePlayer(this.partner.identifier), 'Ignorieren ist fehlgeschlagen.', () =>
        this.closed.emit(),
      );
    }
  }

  private startPolling(): void {
    this.pollSubscription?.unsubscribe();
    this.pollSubscription = this.social.possibleNews
      .pipe(
        startWith(undefined),
        switchMap(() => poll(POLL_INTERVAL_MS, () => this.loadNew())),
      )
      .subscribe((loaded) => {
        this.pollFailed.set(loaded === null);
        if (loaded !== null) {
          this.showNew(loaded);
        }
      });
  }

  private loadNew(): Observable<ChatMessage[]> {
    const known = this.messages();
    return this.api.getMessages(this.partner.identifier).pipe(
      expand((page) =>
        hasGap(known, page) ? this.api.getMessages(this.partner.identifier, page[page.length - 1].id) : EMPTY,
      ),
      reduce<ChatMessage[], ChatMessage[]>((all, page) => [...all, ...page], []),
    );
  }

  private showNew(loaded: ChatMessage[]): void {
    if (this.messages().length === 0) {
      this.hasOlder.set(loaded.length === CHAT_PAGE_SIZE);
    }
    this.messages.update((known) => mergeMessages(known, loaded));
    const newest = this.messages().at(-1);
    if (newest) {
      this.social.markSeen(this.partner.identifier, newest.id);
    }
  }
}
