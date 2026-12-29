/**
 * @brief Prueft vor dem Hochladen, ob eine Datei eine PNG in der erlaubten Groesse ist.
 *
 * Verbindlich prueft das Backend; hier erspart es nur das vergebliche Hochladen.
 *
 * @param file Die gewaehlte Datei.
 * @param maxBytes Wie viele Bytes sie hoechstens haben darf, ein Vielfaches von 1 MB.
 * @return Der Grund dagegen als Meldung fuer den Benutzer; null, wenn sie passt.
 */
export function pngRejection(file: File, maxBytes: number): string | null {
  if (file.type !== 'image/png') {
    return `„${file.name}“ ist keine PNG-Datei.`;
  }
  return file.size > maxBytes ? `„${file.name}“ ist größer als ${maxBytes / (1024 * 1024)} MB.` : null;
}
