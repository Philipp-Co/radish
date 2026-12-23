import { GameDetail } from '../../../core/api.service';

const WAIT_FOR_START = 'Warte, bis der Host das Spiel startet...';

/**
 * @brief Sagt dem Spieler, worauf die Lobby gerade wartet.
 *
 * @param game Das eigene Spiel, aus Sicht des angemeldeten Spielers.
 * @param starting Ob der Start-Aufruf gerade laeuft.
 * @return Der Text fuer den Benutzer, nie leer.
 */
export function lobbyStatus(game: GameDetail, starting: boolean): string {
  if (game.status === 'running') {
    return 'Spiel ist bereit.';
  }
  if (starting) {
    return 'Spielinstanz wird vorbereitet...';
  }
  if (!game.second_player_identifier) {
    return 'Warte auf Gegner...';
  }
  return game.is_host ? hostStatus(game) : guestStatus(game);
}

function hostStatus(game: GameDetail): string {
  if (!game.host_army_name) {
    return 'Wähle noch eine Armee.';
  }
  if (!game.second_player_army_name) {
    return 'Warte, bis dein Gegner eine Armee wählt...';
  }
  return 'Beide Spieler sind da -- du kannst das Spiel starten.';
}

function guestStatus(game: GameDetail): string {
  return game.second_player_army_name ? WAIT_FOR_START : `Wähle noch eine Armee. ${WAIT_FOR_START}`;
}
