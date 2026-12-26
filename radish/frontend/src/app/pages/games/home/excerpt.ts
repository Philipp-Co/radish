/**
 * @brief Kuerzt einen Text auf seine ersten Zeichen.
 *
 * @param text Der Text, reiner Text; darf leer sein.
 * @param maxLength So viele Zeichen bleiben hoechstens stehen, die drei Punkte nicht mitgezaehlt.
 * @return Der Text selbst, wenn er hoechstens so lang ist, sonst sein Anfang mit "..." dahinter.
 */
export function excerpt(text: string, maxLength: number): string {
  const characters = Array.from(text);
  return characters.length <= maxLength ? text : `${characters.slice(0, maxLength).join('')}...`;
}
