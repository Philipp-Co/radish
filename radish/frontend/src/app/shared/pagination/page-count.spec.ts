import { pageCount } from './page-count';

describe('pageCount', () => {
  it.each([
    [0, 1],
    [20, 1],
    [21, 2],
  ])('zaehlt fuer %i Eintraege zu je 20 %i Seiten', (count, pages) => {
    expect(pageCount(count, 20)).toBe(pages);
  });
});
