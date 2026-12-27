import { chat, chatMessage, friendLists, player } from '../../../../testing/social';
import { otherPartners } from './social';

describe('otherPartners', () => {
  it('nennt wartende und bekannte Gespraeche einmal, ohne Freunde und Ignorierte', () => {
    const lists = friendLists({ friends: [player('bert')], ignored: [player('carl')] });
    const waiting = [chat('bert', 1), chat('dora', 2)];
    const known = ['emil', 'carl', 'dora'].map((name) => ({ player: player(name), messages: [chatMessage(1, name)] }));
    expect(otherPartners(waiting, known, lists).map((entry) => entry.name)).toEqual(['dora', 'emil']);
  });
});
