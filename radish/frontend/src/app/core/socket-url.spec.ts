import { socketUrl } from './socket-url';

describe('socketUrl', () => {
  it.each([
    ['http:', 'ws'],
    ['https:', 'wss'],
  ])('folgt dem Protokoll der App (%s)', (protocol, expected) => {
    const url = socketUrl('/ws/echo/', 'access-token', { protocol, host: 'radish.test:8000' });

    expect(url).toBe(`${expected}://radish.test:8000/ws/echo/?token=access-token`);
  });

  it('kodiert das Token und nimmt sonst die Adresse der Seite', () => {
    expect(socketUrl('/ws/echo/', 'a+b/c=&d')).toBe(`ws://${window.location.host}/ws/echo/?token=a%2Bb%2Fc%3D%26d`);
  });
});
