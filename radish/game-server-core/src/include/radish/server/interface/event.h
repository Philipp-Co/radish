#ifndef __RAD_SERVER_INTERFACE_EVENT_H__
#define __RAD_SERVER_INTERFACE_EVENT_H__

#include <stddef.h>
#include <stdint.h>
#include <radish/game/control/command/command.h>
#include <radish/game/control/events/event_manager.h>
#include <radish/game/model/tile/tile.h>
#include <radish/game/model/unit/unit.h>
#include <radish/server/interface/codec.h>

///
/// @file event.h
/// @brief Schreibt die Ereignisse des Spiels als Nachrichten an einen Client.
///
/// Jedes Ereignis ist eine eigene Nachricht: NetServerMessage -> NetEvent ->
/// NetGameEvent mit dem Zweig des Ereignisses (protobuf/game.proto).
///
/// @par Wer was sehen darf, steht nicht hier.
/// Ob eine Einheit wirklich in der Reserve steht, wem sie gehoert und ob der
/// Empfaenger sie sehen darf, entscheidet der Aufrufer -- dieses Modul deutet
/// keinen Zustand.
///
/// @par Ausgabe und Fehler sind bei allen gleich.
/// @c out_message nimmt die Bytes auf, @c capacity ist der Platz darin, @c out_size
/// die geschriebene Laenge. Beide Ausgaben werden nur bei #RAD_NET_CODEC_OK
/// beschrieben. Reicht @c capacity nicht, kommt #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
/// erkannt, bevor geschrieben wird. Spieler-Ids gehen ungekuerzt als uint64 hinaus,
/// Koordinaten als uint32.
///
/// @par Was nicht passt, geht nicht hinaus.
/// Eine negative Koordinate oder mehr Felder bzw. Spieler, als eine Nachricht
/// traegt, ergeben #RAD_NET_CODEC_ERROR_OUT_OF_RANGE -- statt einer Zahl, die beim
/// Umwandeln eine andere wird. Feste Obergrenzen statt Arrays variabler Laenge
/// halten den Stapel klein, egal was der Aufrufer uebergibt.
///
/// @par Die Correlation-Id kommt aus dem Log.
/// Jedes Ereignis traegt in NetServerMessage.correlation_id die Id, die beim Packen
/// gilt (RAD_LogCorrelationId()): waehrend der Bearbeitung einer Anfrage deren Id,
/// beim Spielstart oder bei Zeitereignissen keine. Kein Parameter dafuer -- die
/// Ereignisse entstehen in den Abonnenten des Spiels, die die Anfrage nicht kennen.
///

///
/// @brief Wie viele Felder ein Ereignis hoechstens traegt
///        (RAD_SerializeTilesEventToMessage()).
///
/// Der Server schickt sie einzeln; mehr ergibt #RAD_NET_CODEC_ERROR_OUT_OF_RANGE.
///
#define RAD_NET_MAX_TILES_PER_EVENT 64

///
/// @brief Wie viele Spieler das Ende hoechstens nennt
///        (RAD_SerializeGameFinishedEventToMessage()).
///
/// Wenigstens RAD_MAX_PLAYERS des Spiels (8, game_definitions.h); mehr ergibt
/// #RAD_NET_CODEC_ERROR_OUT_OF_RANGE.
///
#define RAD_NET_MAX_PLAYERS_PER_EVENT 16

///
/// @brief Schreibt, wer am Zug ist (current_player).
///
/// @param[in]  user        Der Spieler am Zug; RAD_USER_NONE, wenn niemand dran ist.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeCurrentPlayerEventToMessage(RAD_UserId_t user,
                                                                uint8_t *out_message,
                                                                uint16_t capacity,
                                                                uint16_t *out_size);

///
/// @brief Schreibt die Mitspieler (players).
///
/// @param[in]  users           Die Spieler in Zugreihenfolge; nur gelesen. Darf NULL
///                             sein, wenn @p number_of_users 0 ist.
/// @param[in]  number_of_users Wie viele, auch 0.
/// @param[out] out_message     Nimmt die Bytes auf.
/// @param[in]  capacity        Der Platz in @p out_message.
/// @param[out] out_size        Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializePlayersEventToMessage(const RAD_UserId_t *users,
                                                          size_t number_of_users,
                                                          uint8_t *out_message,
                                                          uint16_t capacity,
                                                          uint16_t *out_size);

///
/// @brief Schreibt die Groesse der Welt (world_size).
///
/// @param[in]  width       Breite in Feldern.
/// @param[in]  height      Hoehe in Feldern.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeWorldSizeEventToMessage(uint32_t width,
                                                            uint32_t height,
                                                            uint8_t *out_message,
                                                            uint16_t capacity,
                                                            uint16_t *out_size);

///
/// @brief Schreibt die Runde (round).
///
/// @param[in]  round       Die laufende Runde.
/// @param[in]  rounds      Nach wie vielen Runden gewertet wird.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeRoundEventToMessage(uint32_t round,
                                                        uint32_t rounds,
                                                        uint8_t *out_message,
                                                        uint16_t capacity,
                                                        uint16_t *out_size);

///
/// @brief Schreibt die Aufstellzone eines Spielers (deploy_zone).
///
/// Beide Ecken gehoeren zur Zone (RAD_GameDeployZone()).
///
/// @param[in]  user        Wessen Zone es ist.
/// @param[in]  min_x       Linke Spalte.
/// @param[in]  min_y       Obere Zeile.
/// @param[in]  max_x       Rechte Spalte.
/// @param[in]  max_y       Untere Zeile.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeDeployZoneEventToMessage(RAD_UserId_t user,
                                                             uint32_t min_x,
                                                             uint32_t min_y,
                                                             uint32_t max_x,
                                                             uint32_t max_y,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size);

///
/// @brief Schreibt Felder als NetTile (tiles, protobuf/tile.proto).
///
/// Attribut fuer Attribut:
///
/// @code{.unparsed}
///   x, y, z    unveraendert
///   type       RAD_TileType_t auf NetTileType, VOID eingeschlossen
///   unit_id    die Id der Figur, unveraendert, RAD_UNIT_NONE (-1)
///              eingeschlossen -- welche Ids es gibt, bestimmt das Spiel
///   victory    ob es ein Siegfeld ist
///   terrain    Bewegung, Deckung, unbegehbar, sichtblockierend
/// @endcode
///
/// Wie viele Felder in eine Nachricht passen, entscheidet der Aufrufer ueber
/// @p number_of_tiles, hoechstens #RAD_NET_MAX_TILES_PER_EVENT; reicht @p capacity
/// nicht, schickt er kleinere Stuecke.
///
/// @param[in]  tiles           Die Felder; nur gelesen. Darf NULL sein, wenn
///                             @p number_of_tiles 0 ist.
/// @param[in]  number_of_tiles Wie viele, auch 0.
/// @param[out] out_message     Nimmt die Bytes auf.
/// @param[in]  capacity        Der Platz in @p out_message.
/// @param[out] out_size        Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer mehr als
///         #RAD_NET_MAX_TILES_PER_EVENT Felder oder eines mit negativer Lage oder
///         Hoehe; sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeTilesEventToMessage(const RAD_Tile_t *tiles,
                                                        size_t number_of_tiles,
                                                        uint8_t *out_message,
                                                        uint16_t capacity,
                                                        uint16_t *out_size);

///
/// @brief Schreibt eine Einheit der Reserve (reserve_unit).
///
/// Die ganze Einheit: Id, Besitzer, Name, ihre Werte und alle Mitglieder mit ihren
/// Waffen.
///
/// @note Eine volle Einheit passt nicht immer in einen Ringpuffer-Platz (game.proto
///       NetUnit); dass sie es tut, stellt der Server sicher, wenn er Einheiten
///       aufnimmt.
///
/// @param[in]  unit        Die Einheit; nur gelesen.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeReserveUnitEventToMessage(const RAD_Unit_t *unit,
                                                              uint8_t *out_message,
                                                              uint16_t capacity,
                                                              uint16_t *out_size);

///
/// @brief Schreibt eine Einheit (unit), ohne zu sagen, wo sie steht.
///
/// Dieselbe Einheit wie bei RAD_SerializeReserveUnitEventToMessage().
///
/// @param[in]  unit        Die Einheit; nur gelesen.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitEventToMessage(const RAD_Unit_t *unit,
                                                      uint8_t *out_message,
                                                      uint16_t capacity,
                                                      uint16_t *out_size);

///
/// @brief Schreibt eine Einheit, die jetzt auf einem Feld steht (unit_deployed).
///
/// Geschickt, wenn das Spiel meldet, dass eine Figur aufgestellt wurde
/// (RAD_OnUnitSpawned_t). Die Einheit wie bei der Reserve, dazu das Feld.
///
/// @param[in]  unit        Die Einheit; nur gelesen.
/// @param[in]  x           Spalte des Feldes.
/// @param[in]  y           Zeile des Feldes.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Feld mit negativer Koordinate;
///         sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitDeployedEventToMessage(const RAD_Unit_t *unit,
                                                               int32_t x,
                                                               int32_t y,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size);

///
/// @brief Schreibt, dass eine Einheit gezogen ist (unit_moved).
///
/// Geschickt, wenn das Spiel einen Zug meldet, der wenigstens ein Feld weit kam
/// (RAD_OnUnitMoved_t): ihre Id und der Weg, den sie wirklich gegangen ist.
///
/// @param[in]  unit        Die Id der Einheit.
/// @param[in]  path        Der Weg, Feld fuer Feld; nur gelesen.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT fuer einen Weg
///         ausserhalb von [2, RAD_PATH_MAX_STEPS] -- ein Weg aus einem Feld ist kein
///         Zug --; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Feld mit negativer
///         Koordinate; sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitMovedEventToMessage(RAD_UnitId_t unit,
                                                           const RAD_Path_t *path,
                                                           uint8_t *out_message,
                                                           uint16_t capacity,
                                                           uint16_t *out_size);

///
/// @brief Schreibt einen Angriff auf ein Feld (unit_attacked).
///
/// Geschickt, wenn das Spiel einen angenommenen Angriff meldet
/// (RAD_OnUnitAttacked_t): wer, wohin und was es bewirkt hat. Ein Ziel nur, wenn
/// eines da war (has_target). Ein unbekannter Schuetze (RAD_UNIT_NONE) geht als
/// 4294967295 hinaus.
///
/// Die Eintraege je Waffe (weapons) fallen weg, wenn die Nachricht mit ihnen nicht
/// in @p capacity passt -- die Zaehler des ganzen Angriffs gehen immer hinaus.
///
/// @param[in]  result      Was der Angriff bewirkt hat; nur gelesen.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Zielfeld mit
///         negativer Koordinate; #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn es auch
///         ohne die Waffen nicht passt.
///
RAD_NetCodecResult_t RAD_SerializeUnitAttackedEventToMessage(const RAD_AttackResult_t *result,
                                                              uint8_t *out_message,
                                                              uint16_t capacity,
                                                              uint16_t *out_size);

///
/// @brief Schreibt, dass eine Einheit zerstoert und vom Feld genommen ist
///        (unit_destroyed).
///
/// Geschickt, wenn das Spiel es meldet (RAD_OnUnitDestroyed_t) -- das tut es nur
/// fuer Einheiten auf dem Feld.
///
/// @param[in]  unit        Die Id der Einheit.
/// @param[in]  x           Spalte, auf der sie stand.
/// @param[in]  y           Zeile, auf der sie stand.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Feld mit negativer Koordinate;
///         sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitDestroyedEventToMessage(RAD_UnitId_t unit,
                                                               int32_t x,
                                                               int32_t y,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size);

///
/// @brief Schreibt, dass eine fremde Einheit in die Sicht gekommen ist
///        (unit_sighted).
///
/// Geschickt, wenn das Spiel es meldet (RAD_OnUnitSighted_t): die ganze Einheit,
/// wie beim Aufstellen, und das Feld, auf dem sie steht.
///
/// @param[in]  unit        Die Einheit; nur gelesen.
/// @param[in]  x           Spalte, auf der sie steht.
/// @param[in]  y           Zeile, auf der sie steht.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Feld mit negativer Koordinate;
///         sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitSightedEventToMessage(const RAD_Unit_t *unit,
                                                             int32_t x,
                                                             int32_t y,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size);

///
/// @brief Schreibt, dass eine fremde Einheit aus der Sicht verschwunden ist
///        (unit_lost).
///
/// Geschickt, wenn das Spiel es meldet (RAD_OnUnitLost_t).
///
/// @param[in]  unit        Die Id der Einheit.
/// @param[in]  x           Spalte, auf der der Spieler sie zuletzt sah.
/// @param[in]  y           Zeile, auf der der Spieler sie zuletzt sah.
/// @param[out] out_message Nimmt die Bytes auf.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer ein Feld mit negativer Koordinate;
///         sonst #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeUnitLostEventToMessage(RAD_UnitId_t unit,
                                                          int32_t x,
                                                          int32_t y,
                                                          uint8_t *out_message,
                                                          uint16_t capacity,
                                                          uint16_t *out_size);

///
/// @brief Schreibt das Ende des Spiels (finished).
///
/// @param[in]  winner            Der Sieger; RAD_USER_NONE bei einem Unentschieden.
/// @param[in]  reason            Warum es endet; die Nummern sind die von game.proto.
/// @param[in]  users             Die Mitspieler; nur gelesen. Darf NULL sein, wenn
///                               @p number_of_players 0 ist.
/// @param[in]  scores            Ihre Punkte, gleich lang wie @p users; negative
///                               gehen als 0 hinaus.
/// @param[in]  number_of_players Wie viele, auch 0, hoechstens
///                               #RAD_NET_MAX_PLAYERS_PER_EVENT.
/// @param[out] out_message       Nimmt die Bytes auf.
/// @param[in]  capacity          Der Platz in @p out_message.
/// @param[out] out_size          Die geschriebene Laenge.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_OUT_OF_RANGE fuer mehr als
///         #RAD_NET_MAX_PLAYERS_PER_EVENT Spieler; sonst
///         #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL.
///
RAD_NetCodecResult_t RAD_SerializeGameFinishedEventToMessage(RAD_UserId_t winner,
                                                               RAD_GameEndReason_t reason,
                                                               const RAD_UserId_t *users,
                                                               const int32_t *scores,
                                                               size_t number_of_players,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size);

#endif
