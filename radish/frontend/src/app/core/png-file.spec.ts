import { pngRejection } from './png-file';

const MB = 1024 * 1024;

function file(type: string, size: number): File {
  const created = new File(['bild'], 'banner', { type });
  Object.defineProperty(created, 'size', { value: size });
  return created;
}

describe('pngRejection', () => {
  it.each([
    ['image/png', 2 * MB, null],
    ['image/png', 2 * MB + 1, '„banner“ ist größer als 2 MB.'],
    ['image/jpeg', 1, '„banner“ ist keine PNG-Datei.'],
  ])('beurteilt %s mit %d Byte', (type, size, expected) => {
    expect(pngRejection(file(type, size), 2 * MB)).toBe(expected);
  });
});
