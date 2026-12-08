/*
 * Entwicklungs-Konfiguration (Default, wird von `ng serve` genutzt --
 * siehe angular.json, "development" ist dort defaultConfiguration fuer
 * serve). apiBaseUrl/wasmBaseUrl bleiben bewusst relative Pfade: sowohl
 * proxy.conf.json (ng serve) als auch radish/backend/web/ (Djangos eigenes
 * Ausliefern, im Container wie im Produktivbetrieb -- es gibt keinen
 * separaten Webserver-Container mehr) binden /api und /wasm unter
 * derselben Origin ein wie die Angular-App selbst -- dadurch braucht die
 * eigene API keine CORS-Sonderbehandlung. Nur Keycloak liegt lokal auf einer
 * anderen Origin (eigener Port), das ist beim OIDC-Redirect-Flow so
 * vorgesehen.
 *
 * Die Adresse des Keycloak steht nicht hier: das Backend nennt sie zur
 * Laufzeit unter /config.json (siehe core/runtime-config.ts, Umgebungsvariable
 * RADISH_KEYCLOAK_BASE_URL in radish/backend/config/settings.py). Die
 * Redirects nach Login und Logout gehen an die eigene Origin
 * (core/auth.service.ts).
 */
export const environment = {
  production: false,
  apiBaseUrl: '',
  wasmBaseUrl: '/wasm',
  keycloak: {
    // Oeffentlicher Client mit PKCE (siehe docker/keycloak/realm-radish.json,
    // Client "radish-web") -- kein Client-Secret im Frontend.
    clientId: 'radish-web',
  },
};
