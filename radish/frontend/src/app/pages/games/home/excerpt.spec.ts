import { excerpt } from './excerpt';

describe('excerpt', () => {
  it('laesst einen Text bis zur Grenze ganz und kuerzt laengere mit drei Punkten', () => {
    expect(excerpt('x'.repeat(128), 128)).toBe('x'.repeat(128));
    expect(excerpt('x'.repeat(129), 128)).toBe(`${'x'.repeat(128)}...`);
  });

  it('zerschneidet kein Emoji', () => {
    expect(excerpt('ab🎲cd', 3)).toBe('ab🎲...');
  });
});
