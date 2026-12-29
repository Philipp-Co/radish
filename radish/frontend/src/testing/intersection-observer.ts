/**
 * @brief Ersetzt IntersectionObserver, den jsdom nicht hat, fuer Tests mit "@defer (on viewport)".
 *
 * Danach mit vi.unstubAllGlobals() aufraeumen.
 *
 * @return Meldet ein Element als sichtbar.
 */
export function stubIntersectionObserver(): (element: Element) => void {
  const observers: ((entries: { target: Element; isIntersecting: boolean }[]) => void)[] = [];
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      constructor(report: (entries: { target: Element; isIntersecting: boolean }[]) => void) {
        observers.push(report);
      }
      observe = vi.fn();
      unobserve = vi.fn();
      disconnect = vi.fn();
    },
  );
  return (target) => observers.forEach((report) => report([{ target, isIntersecting: true }]));
}
