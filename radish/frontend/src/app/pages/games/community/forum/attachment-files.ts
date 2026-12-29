import { FORUM_ATTACHMENTS } from '../../../../core/api.service';
import { pngRejection } from '../../../../core/png-file';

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
  const rejections = files.map((file) => pngRejection(file, FORUM_ATTACHMENTS.maxBytes));
  return rejections.find((rejection) => rejection !== null) ?? null;
}
