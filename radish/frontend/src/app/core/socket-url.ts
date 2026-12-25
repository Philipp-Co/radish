/**
 * @brief Baut die Adresse eines WebSockets des Backends.
 *
 * Zeigt auf dieselbe Origin wie die App, unter ng serve ueber proxy.conf.json. Das
 * Token steht in der Adresse, weil Browser beim Handshake keine eigenen Header
 * erlauben (radish/backend/api/interfaces/auth/middleware.py).
 *
 * @param path Pfad der Route mit Schraegstrich am Anfang und am Ende, z.B. "/ws/echo/".
 * @param token Ein gueltiges Access-Token.
 * @param location Die Adresse der App; nur Specs geben eine andere an.
 * @return Die Adresse, mit wss, wenn die App ueber https laeuft, sonst mit ws.
 */
export function socketUrl(
  path: string,
  token: string,
  location: Pick<Location, 'protocol' | 'host'> = window.location,
): string {
  const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
  return `${protocol}://${location.host}${path}?token=${encodeURIComponent(token)}`;
}
