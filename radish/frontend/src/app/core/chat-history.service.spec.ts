import { TestBed } from '@angular/core/testing';

import { chatMessage, fullStorage, player } from '../../testing/social';
import { CHAT_HISTORY_KEY } from './chat-history';
import { ChatHistoryService } from './chat-history.service';

describe('ChatHistoryService', () => {
  /** Ein neuer Service, wie nach dem Neuladen der Seite. */
  function reload(): ChatHistoryService {
    TestBed.resetTestingModule();
    return TestBed.inject(ChatHistoryService);
  }

  afterEach(() => {
    vi.unstubAllGlobals();
    sessionStorage.clear();
  });

  it('behaelt den Verlauf je Spieler ueber das Neuladen, bis er entfernt wird', () => {
    reload().add(player('bert'), [chatMessage(2, 'ich'), chatMessage(1, 'bert')]);
    reload().add(player('carl'), [chatMessage(3, 'carl')]);

    const history = reload();
    expect(history.messagesWith('id-bert').map((message) => message.id)).toEqual([1, 2]);
    expect(history.conversations().map((entry) => entry.player.name)).toEqual(['carl', 'bert']);

    history.remove('id-bert');
    expect(reload().messagesWith('id-bert')).toEqual([]);
    expect(history.messagesWith('id-carl').length).toBe(1);
  });

  it('beginnt leer, wenn der Speicher unlesbar ist', () => {
    sessionStorage.setItem(CHAT_HISTORY_KEY, '{kaputt');
    expect(reload().conversations()).toEqual([]);
  });

  it('meldet, wenn sich eine Nachricht nicht speichern laesst, und zeigt sie nicht', () => {
    const history = reload();
    vi.stubGlobal('sessionStorage', fullStorage());
    expect(() => history.add(player('bert'), [chatMessage(1, 'bert')])).toThrow();
    expect(history.conversations()).toEqual([]);
  });
});
