import { gameDetail } from '../../../../testing/games';
import { lobbyStatus } from './lobby-status';

describe('lobbyStatus', () => {
  const both = { second_player_identifier: 'bert', host_army_name: 'Vorhut', second_player_army_name: 'Horde' };

  it.each([
    ['ohne Gegner', {}, 'Warte auf Gegner...'],
    ['Host ohne Armee', { ...both, host_army_name: null }, 'Wähle noch eine Armee.'],
    ['Gegner ohne Armee', { ...both, second_player_army_name: null }, 'Warte, bis dein Gegner eine Armee wählt...'],
    ['Host kann starten', both, 'Beide Spieler sind da -- du kannst das Spiel starten.'],
    [
      'Gast ohne Armee',
      { ...both, is_host: false, second_player_army_name: null },
      'Wähle noch eine Armee. Warte, bis der Host das Spiel startet...',
    ],
    ['Gast mit Armee', { ...both, is_host: false }, 'Warte, bis der Host das Spiel startet...'],
    ['laeuft', { ...both, status: 'running' as const }, 'Spiel ist bereit.'],
  ])('%s', (_label, overrides, expected) => {
    expect(lobbyStatus(gameDetail(overrides), false)).toBe(expected);
  });

  it('meldet den laufenden Start-Aufruf', () => {
    expect(lobbyStatus(gameDetail(both), true)).toBe('Spielinstanz wird vorbereitet...');
  });
});
