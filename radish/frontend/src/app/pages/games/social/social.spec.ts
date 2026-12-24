import { chat, chatMessage, friendLists, player } from '../../../../testing/social';
import { hasGap, mergeMessages, otherChats } from './social';

/** Nachrichten mit den Ids von newest abwaerts, wie das Backend sie liefert. */
const page = (newest: number, count: number) =>
  Array.from({ length: count }, (_, index) => chatMessage(newest - index, 'bert'));

describe('social', () => {
  it('fuehrt Nachrichten ohne Doppelte zusammen, die aelteste zuerst', () => {
    const known = [chatMessage(1, 'bert'), chatMessage(2, 'bert')];
    expect(mergeMessages(known, page(3, 2)).map((message) => message.id)).toEqual([1, 2, 3]);
    expect(known.length).toBe(2);
  });

  it('erkennt eine Luecke nur, wenn eine volle Seite nicht bis zum Bekannten reicht', () => {
    const known = [chatMessage(5, 'bert')];
    expect(hasGap(known, page(40, 20))).toBe(true);
    expect(hasGap(known, page(24, 20))).toBe(false);
    expect(hasGap(known, page(40, 3))).toBe(false);
    expect(hasGap([], page(40, 20))).toBe(false);
  });

  it('nennt nur Gespraeche mit Spielern, die weder Freunde noch ignoriert sind', () => {
    const lists = friendLists({ friends: [player('bert')], ignored: [player('carl')] });
    const others = otherChats([chat('bert', 1), chat('dora', 2), chat('carl', 3)], lists);
    expect(others.map((entry) => entry.player.name)).toEqual(['dora']);
  });
});
