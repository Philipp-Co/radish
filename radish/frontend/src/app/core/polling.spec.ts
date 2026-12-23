import { Observable, of, throwError } from 'rxjs';

import { poll } from './polling';

describe('poll', () => {
  beforeEach(() => vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] }));
  afterEach(() => vi.useRealTimers());

  it('fragt sofort und im Takt, laeuft nach einem Fehler weiter und endet mit dem Abo', () => {
    const answers: Observable<string>[] = [of('a'), throwError(() => new Error('weg')), of('c')];
    const request = vi.fn(() => answers.shift()!);
    const received: (string | null)[] = [];

    const subscription = poll(1000, request).subscribe((answer) => received.push(answer));
    expect(received).toEqual(['a']);

    vi.advanceTimersByTime(2000);
    expect(received).toEqual(['a', null, 'c']);

    subscription.unsubscribe();
    vi.advanceTimersByTime(5000);
    expect(request).toHaveBeenCalledTimes(3);
  });
});
