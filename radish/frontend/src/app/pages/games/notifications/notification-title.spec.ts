import { notificationTitle } from './notification-title';

describe('notificationTitle', () => {
  it.each([
    ['social.chat', 'Nachricht'],
    ['social.friends', 'Freundschaft'],
    ['social.invitations', 'Einladung'],
    ['community.news', 'News'],
    ['wartung', 'Wartung'],
  ])('macht aus %s die Ueberschrift %s', (sender, title) => {
    expect(notificationTitle(sender)).toBe(title);
  });
});
