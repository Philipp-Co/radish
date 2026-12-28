import { NotificationEvent } from '../../../core/notification-summary';
import { notificationLines } from './notification-lines';

function messagesFrom(...players: string[]): NotificationEvent[] {
  return players.map((player) => ({ event: 'message', player, count: 2 }));
}

describe('notificationLines', () => {
  it.each([
    ['message', 1, 'Anna hat dir eine Nachricht geschrieben.'],
    ['message', 2, 'Anna hat dir 2 Nachrichten geschrieben.'],
    ['invitation', 1, 'Anna hat dich zum Spielen aufgefordert.'],
    ['request', 2, 'Anna möchte mit dir befreundet sein.'],
    ['confirmed', 1, 'Anna hat deine Freundschaftsanfrage angenommen.'],
    ['unbekannt', 1, 'Neues von Anna.'],
  ])('macht aus %s (%i-mal) den Satz "%s"', (event, count, line) => {
    expect(notificationLines({ events: [{ event, player: 'Anna', count }], omitted: 0 })).toEqual([line]);
  });

  it('zeigt die ersten drei und zaehlt die uebrigen Ereignisse', () => {
    const three = messagesFrom('Anna', 'Bert', 'Carl');

    expect(notificationLines({ events: three, omitted: 0 })).toHaveLength(3);
    expect(notificationLines({ events: [...three, ...messagesFrom('Dora', 'Emil')], omitted: 3 })).toEqual([
      'Anna hat dir 2 Nachrichten geschrieben.',
      'Bert hat dir 2 Nachrichten geschrieben.',
      'Carl hat dir 2 Nachrichten geschrieben.',
      'und 7 weitere',
    ]);
  });

  it('kuerzt nur Nicknamen mit mehr als 20 Zeichen, nie den Satz', () => {
    const [fitting, tooLong, emoji] = notificationLines({
      events: messagesFrom('x'.repeat(20), 'x'.repeat(21), '🥕'.repeat(21)),
      omitted: 0,
    });

    expect(fitting).toBe(`${'x'.repeat(20)} hat dir 2 Nachrichten geschrieben.`);
    expect(tooLong).toBe(`${'x'.repeat(20)}… hat dir 2 Nachrichten geschrieben.`);
    expect(emoji).toBe(`${'🥕'.repeat(20)}… hat dir 2 Nachrichten geschrieben.`);
  });
});
