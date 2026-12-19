import { TestBed } from '@angular/core/testing';

import { GameSocketService } from '../../core/game-socket.service';
import { GameCanvasComponent } from './game-canvas.component';

describe('GameCanvasComponent', () => {
  let wasmModule: { ccall: ReturnType<typeof vi.fn> };
  let createModule: ReturnType<typeof vi.fn>;
  let socket: {
    setWasmEventHandler: ReturnType<typeof vi.fn>;
    setPlayerIdHandler: ReturnType<typeof vi.fn>;
    setConnectionStateHandler: ReturnType<typeof vi.fn>;
  };

  // jsdom laedt keine Skripte: das Laden von client.js spielt der Test selbst.
  const clientJsGeladen = () =>
    Array.from(document.querySelectorAll('script[src$="client.js"]')).forEach((script) =>
      script.dispatchEvent(new Event('load')),
    );

  const shutdownAufrufe = () => wasmModule.ccall.mock.calls.filter(([name]) => name === 'RAD_ClientShutdown');

  beforeEach(() => {
    wasmModule = { ccall: vi.fn() };
    createModule = vi.fn(() => Promise.resolve(wasmModule));
    window.createZucchiniModule = createModule;
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, json: () => Promise.resolve({}) } as Response)));
    socket = {
      setWasmEventHandler: vi.fn(),
      setPlayerIdHandler: vi.fn(),
      setConnectionStateHandler: vi.fn(),
    };
    TestBed.configureTestingModule({ providers: [{ provide: GameSocketService, useValue: socket }] });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    delete window.createZucchiniModule;
  });

  const oeffneAnsicht = () => {
    const fixture = TestBed.createComponent(GameCanvasComponent);
    fixture.detectChanges();
    return fixture;
  };

  it('beendet den Client beim Verlassen und laedt client.js beim naechsten Besuch nicht erneut', async () => {
    const erste = oeffneAnsicht();
    clientJsGeladen();
    await vi.waitFor(() => expect(socket.setWasmEventHandler).toHaveBeenCalledWith(expect.any(Function)));

    erste.destroy();
    expect(shutdownAufrufe()).toHaveLength(1);
    expect(socket.setWasmEventHandler).toHaveBeenLastCalledWith(null);

    oeffneAnsicht();
    await vi.waitFor(() => expect(createModule).toHaveBeenCalledTimes(2));
    expect(document.querySelectorAll('script[src$="client.js"]')).toHaveLength(1);
  });

  it('meldet nach dem Verlassen waehrend des Ladens nichts an und beendet den Client gleich', async () => {
    const fixture = oeffneAnsicht();
    fixture.destroy();
    clientJsGeladen();

    await vi.waitFor(() => expect(shutdownAufrufe()).toHaveLength(1));
    expect(socket.setWasmEventHandler).not.toHaveBeenCalledWith(expect.any(Function));
    expect(socket.setPlayerIdHandler).not.toHaveBeenCalledWith(expect.any(Function));
    expect(socket.setConnectionStateHandler).not.toHaveBeenCalledWith(expect.any(Function));
  });
});
