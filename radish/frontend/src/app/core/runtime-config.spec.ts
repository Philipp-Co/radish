import { loadRuntimeConfig } from './runtime-config';

describe('loadRuntimeConfig', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function answer(status: number, body: unknown) {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
    vi.stubGlobal('fetch', fetchMock);
    return fetchMock;
  }

  it('liest den Keycloak-Issuer aus /config.json', async () => {
    const fetchMock = answer(200, { keycloak: { issuer: 'https://radish.example/auth/realms/radish' } });

    await expect(loadRuntimeConfig()).resolves.toEqual({
      keycloak: { issuer: 'https://radish.example/auth/realms/radish' },
    });
    expect(fetchMock).toHaveBeenCalledWith('/config.json', { cache: 'no-cache' });
  });

  it('scheitert, wenn das Backend die Konfiguration nicht liefert', async () => {
    answer(502, {});

    await expect(loadRuntimeConfig()).rejects.toThrow('HTTP 502');
  });

  it('scheitert ohne Issuer', async () => {
    answer(200, { keycloak: {} });

    await expect(loadRuntimeConfig()).rejects.toThrow('Keycloak-Issuer');
  });
});
