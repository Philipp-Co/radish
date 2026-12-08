import { InjectionToken } from '@angular/core';

/*
 * Laufzeit-Konfiguration: was das Frontend erst im Betrieb erfaehrt, nicht
 * beim Build. Das Backend liefert sie unter /config.json aus seinen
 * Umgebungsvariablen aus (radish/backend/web/interfaces/config_view.py,
 * RADISH_KEYCLOAK_BASE_URL und RADISH_KEYCLOAK_REALM) -- so laeuft dasselbe
 * Image lokal und auf jedem Server. main.ts laedt sie vor dem Start der App.
 */

/** Der Inhalt von /config.json. */
export interface RuntimeConfig {
  keycloak: {
    /** Der Realm, bei dem sich der Browser anmeldet, z.B. "https://…/auth/realms/radish". */
    issuer: string;
  };
}

export const RUNTIME_CONFIG = new InjectionToken<RuntimeConfig>('RUNTIME_CONFIG');

/** Holt /config.json; ohne gueltigen Issuer laesst sich nicht anmelden, dann scheitert es. */
export async function loadRuntimeConfig(): Promise<RuntimeConfig> {
  const response = await fetch('/config.json', { cache: 'no-cache' });
  if (!response.ok) {
    throw new Error(`/config.json nicht ladbar: HTTP ${response.status}`);
  }
  const config = (await response.json()) as Partial<RuntimeConfig> | null;
  const issuer = config?.keycloak?.issuer;
  if (typeof issuer !== 'string' || issuer === '') {
    throw new Error('/config.json nennt keinen Keycloak-Issuer.');
  }
  return { keycloak: { issuer } };
}
