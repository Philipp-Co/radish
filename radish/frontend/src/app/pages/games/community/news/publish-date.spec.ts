import { isDateTime, isPlanned, publishDate, toDateTimeInput } from './publish-date';

describe('publish-date', () => {
  const stored = new Date(2026, 11, 24, 18, 5, 42).toISOString();

  it('zeigt den Zeitpunkt in der Zeitzone des Browsers', () => {
    expect(toDateTimeInput(stored)).toBe('2026-12-24T18:05');
  });

  it.each([
    ['ein neues Datum', '2026-12-31T23:59', stored, new Date(2026, 11, 31, 23, 59).toISOString()],
    ['das Datum eines neuen Eintrags', '2026-12-24T18:05', null, new Date(2026, 11, 24, 18, 5).toISOString()],
    ['bei unveraendertem Feld den gespeicherten Zeitpunkt samt Sekunden', '2026-12-24T18:05', stored, stored],
  ])('uebernimmt %s', (_, input, before, expected) => {
    expect(publishDate(input, before)).toBe(expected);
  });

  it.each([
    ['2026-12-24T18:05', true],
    ['', false],
    ['20260-12-24T18:05', false],
  ])('erkennt, ob "%s" ein Zeitpunkt ist', (input, expected) => {
    expect(isDateTime(input)).toBe(expected);
  });

  it('nennt nur Eintraege in der Zukunft geplant', () => {
    expect(isPlanned(stored, new Date(2026, 11, 24, 18, 5, 41))).toBe(true);
    expect(isPlanned(stored, new Date(stored))).toBe(false);
  });
});
