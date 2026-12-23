import { GameDetail } from '../app/core/api.service';

/** Ein Spiel in der Lobby aus Sicht des Hosts, noch ohne Gegner. */
export function gameDetail(overrides: Partial<GameDetail> = {}): GameDetail {
  return {
    id: 1,
    name: 'Alpha',
    host_identifier: 'anna',
    second_player_identifier: null,
    points_limit: 500,
    host_army_name: null,
    second_player_army_name: null,
    status: 'lobby',
    is_host: true,
    own_army_id: null,
    ...overrides,
  };
}
