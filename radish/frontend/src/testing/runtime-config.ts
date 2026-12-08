import { RuntimeConfig } from '../app/core/runtime-config';

/** Die Laufzeit-Konfiguration aller Tests (test-providers.ts): Keycloak wie in docker compose. */
export const TEST_RUNTIME_CONFIG: RuntimeConfig = {
  keycloak: { issuer: 'http://localhost:8081/realms/radish' },
};
