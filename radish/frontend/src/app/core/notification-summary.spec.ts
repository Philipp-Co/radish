import friendship from '../../../../backend/schema/examples/notification-payload/valid/anfrage_und_bestaetigung.json';
import chat from '../../../../backend/schema/examples/notification-payload/valid/chat_von_mehreren.json';
import invitation from '../../../../backend/schema/examples/notification-payload/valid/einladung.json';
import crowded from '../../../../backend/schema/examples/notification-payload/valid/nicht_alle_passen_hinein.json';
import { MAX_EVENTS, NotificationSummary, countEvents, mergeSummaries, parseSummary } from './notification-summary';

function chatFrom(...senders: [player: string, count: number][]): NotificationSummary {
  return { events: senders.map(([player, count]) => ({ event: 'message', player, count })), omitted: 0 };
}

describe('notification-summary', () => {
  it.each<[string, NotificationSummary]>([
    ['Chat', chat],
    ['Freundschaft', friendship],
    ['Einladung', invitation],
    ['mit weggelassenen Ereignissen', crowded],
  ])('packt das Beispiel des Backends aus: %s', (_name, example) => {
    expect(parseSummary(JSON.stringify(example))).toEqual(example);
  });

  it('zaehlt dasselbe Ereignis desselben Spielers zusammen und stellt Neues nach vorn', () => {
    const open: NotificationSummary = {
      events: [
        { event: 'request', player: 'Anna', count: 1 },
        { event: 'request', player: 'Bert', count: 2 },
      ],
      omitted: 3,
    };
    const newer: NotificationSummary = {
      events: [
        { event: 'request', player: 'Bert', count: 1 },
        { event: 'confirmed', player: 'Anna', count: 1 },
      ],
      omitted: 4,
    };

    expect(mergeSummaries(open, newer)).toEqual({
      events: [
        { event: 'request', player: 'Bert', count: 3 },
        { event: 'confirmed', player: 'Anna', count: 1 },
        { event: 'request', player: 'Anna', count: 1 },
      ],
      omitted: 7,
    });
  });

  it('haelt die Grenze ein, ohne ein Ereignis aus der Zaehlung zu verlieren', () => {
    let summary = chatFrom(['Spieler 0', 5]);
    for (let number = 1; number <= MAX_EVENTS + 1; number++) {
      summary = mergeSummaries(summary, chatFrom([`Spieler ${number}`, 2]));
    }

    expect(summary.events).toHaveLength(MAX_EVENTS);
    expect(summary.events[0].player).toBe(`Spieler ${MAX_EVENTS + 1}`);
    expect(summary.omitted).toBe(5 + 2);
    expect(countEvents(summary.events) + summary.omitted).toBe(5 + 2 * (MAX_EVENTS + 1));
  });
});
