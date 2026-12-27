import { chatMessage } from '../../testing/social';
import { MAX_KEPT_MESSAGES, mergeMessages } from './chat-history';

describe('mergeMessages', () => {
  it('fuehrt Nachrichten ohne Doppelte zusammen, die aelteste zuerst', () => {
    const known = [chatMessage(1, 'bert'), chatMessage(2, 'bert')];
    const merged = mergeMessages(known, [chatMessage(3, 'bert'), chatMessage(2, 'bert')]);
    expect(merged.map((message) => message.id)).toEqual([1, 2, 3]);
    expect(known.length).toBe(2);
  });

  it('behaelt nur die neuesten Nachrichten', () => {
    const many = Array.from({ length: MAX_KEPT_MESSAGES }, (_, index) => chatMessage(index + 1, 'bert'));
    const merged = mergeMessages(many, [chatMessage(MAX_KEPT_MESSAGES + 1, 'bert')]);
    expect(merged.length).toBe(MAX_KEPT_MESSAGES);
    expect(merged[0].id).toBe(2);
  });
});
