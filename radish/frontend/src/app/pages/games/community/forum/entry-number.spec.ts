import { forumRule } from '../../../../../testing/forum';
import { isEntryNumber, nextEntryNumber } from './entry-number';

describe('entry-number', () => {
  it('nimmt nur ganze Zahlen von 1 bis 999 an', () => {
    expect([1, 42, 999].every(isEntryNumber)).toBe(true);
    expect([null, 0, -1, 1.5, 1000].some(isEntryNumber)).toBe(false);
  });

  it('schlaegt die hoechste Nummer plus eins vor und fuellt keine Luecken', () => {
    expect(nextEntryNumber([])).toBe(1);
    expect(nextEntryNumber([forumRule(7), forumRule(2)])).toBe(8);
    expect(nextEntryNumber([forumRule(999)])).toBe(999);
  });
});
