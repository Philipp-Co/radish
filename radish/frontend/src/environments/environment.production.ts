export const environment = {
  production: true,
  apiBaseUrl: '',
  wasmBaseUrl: '/wasm',
  keycloak: {
    // Die Adresse des Keycloak kommt nicht aus dem Build, sondern zur Laufzeit
    // aus /config.json (siehe core/runtime-config.ts); die Redirects gehen an
    // die eigene Origin (core/auth.service.ts).
    clientId: 'radish-web',
  },
};
