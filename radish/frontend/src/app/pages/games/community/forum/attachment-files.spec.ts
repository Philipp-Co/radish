import { FORUM_ATTACHMENTS } from '../../../../core/api.service';
import { rejectionOf } from './attachment-files';

function png(name: string, size = 3): File {
  const file = new File(['png'], name, { type: 'image/png' });
  Object.defineProperty(file, 'size', { value: size });
  return file;
}

describe('rejectionOf', () => {
  it('laesst PNGs bis zur Grenze durch', () => {
    expect(rejectionOf([], 5)).toBeNull();
    expect(rejectionOf([png('a.png'), png('b.png', FORUM_ATTACHMENTS.maxBytes)], 3)).toBeNull();
  });

  it('zaehlt die vorhandenen Bilder mit', () => {
    expect(rejectionOf([png('a.png'), png('b.png')], 4)).toBe('Höchstens 5 Bilder je Post, noch frei: 1.');
  });

  it('nennt die Datei, die nicht passt', () => {
    const photo = new File(['jpg'], 'foto.jpg', { type: 'image/jpeg' });

    expect(rejectionOf([png('a.png'), photo], 0)).toBe('„foto.jpg“ ist keine PNG-Datei.');
    expect(rejectionOf([png('gross.png', FORUM_ATTACHMENTS.maxBytes + 1)], 0)).toBe(
      '„gross.png“ ist größer als 5 MB.',
    );
  });
});
