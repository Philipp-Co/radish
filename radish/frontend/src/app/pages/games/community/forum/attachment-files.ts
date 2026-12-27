import { FORUM_ATTACHMENTS } from '../../../../core/api.service';

/**
 * @brief Prueft vor dem Hochladen, ob sich Dateien an einen Post haengen lassen.
 *
 * Verbindlich prueft das Backend; hier erspart es nur das vergebliche Hochladen.
 *
 * @param files Die gewaehlten Dateien; leer ist in Ordnung.
 * @param existing Wie viele Bilder der Post schon hat.
 * @return Der erste Grund dagegen als Meldung fuer den Benutzer; null, wenn alle passen.
 */
export function rejectionOf(files: readonly File[], existing: number): string | null {
  const free = FORUM_ATTACHMENTS.maxCount - existing;
  if (files.length > free) {
    return `Höchstens ${FORUM_ATTACHMENTS.maxCount} Bilder je Post, noch frei: ${free}.`;
  }
  const other = files.find((file) => file.type !== 'image/png');
  if (other) {
    return `„${other.name}“ ist keine PNG-Datei.`;
  }
  const big = files.find((file) => file.size > FORUM_ATTACHMENTS.maxBytes);
  return big ? `„${big.name}“ ist größer als ${FORUM_ATTACHMENTS.maxBytes / (1024 * 1024)} MB.` : null;
}
