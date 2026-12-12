#ifndef __RAD_IO_NET_EVENT_HANDLER_COMMON_H__
#define __RAD_IO_NET_EVENT_HANDLER_COMMON_H__

#include <radish/io/net_event_handler.h>

///
/// Was sich mehrere Handler in io/net_event_handler/ teilen. Nicht unter
/// include/: ausserhalb dieses Verzeichnisses braucht es niemand.
///

///
/// Platz fuer den Text aus RAD_IoNetDiscoverAnswerText() samt Null.
///
#define RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE 96

///
/// Platz fuer den Text aus RAD_IoNetTileText() samt Null.
///
#define RAD_IO_NET_TILE_TEXT_SIZE 192

///
/// Der Anfang jeder Logzeile einer Discover-Antwort, ohne Doppelpunkt. Ohne
/// eigene Anfrage steht das dabei, statt einen Ausschnitt zu nennen, nach dem
/// niemand gefragt hat.
///
/// Gibt "out" zurueck, damit es gleich in einer Meldung stehen kann.
///
const char *RAD_IoNetDiscoverAnswerText(const RAD_IoNetEventHandlerContext_t *context,
                                        char out[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE]);

///
/// Die Attribute eines Feldes in einer Form -- fuer die Discover-Antwort und die
/// Tile-Ereignisse gleich, damit ein Feld im Log immer gleich aussieht.
///
/// Gibt "out" zurueck, damit es gleich in einer Meldung stehen kann.
///
const char *RAD_IoNetTileText(const RAD_NetTile_t *tile, char out[RAD_IO_NET_TILE_TEXT_SIZE]);

///
/// Haengt an den Text in "text" an, was "format" ergibt; was nicht mehr in
/// "size" Bytes passt, faellt weg. Fuer Meldungen mit einer Liste, die erst
/// ganz gebaut und dann in einer Zeile gemeldet werden.
///
void RAD_IoNetAppendText(char *text, size_t size, const char *format, ...)
    __attribute__((format(printf, 3, 4)));

///
/// Eine Einheit, wie sie der Server schickt (RAD_NetUnit_t), als Einheit des
/// Modells: Id, Besitzer, Name, Bewegung und alle Mitglieder mit ihren Waffen.
/// "out" ist danach eine eigenstaendige Einheit ohne Beobachter, zum Uebernehmen
/// in die Welt (RAD_ClientWorldAddUnit, RAD_ClientWorldAddReserveUnit).
///
/// Was das Modell nicht kennt, faellt weg: Transportkapazitaet, ob die Einheit
/// einnehmen kann, und die Waffenklasse. Die hoechsten Lebenspunkte schickt der
/// Server nicht; solange es keinen Schaden gibt, sind es die jetzigen.
///
void RAD_IoNetUnitToClient(const RAD_NetUnit_t *unit, RAD_ClientUnit_t *out);

///
/// Ein Feld, wie es der Server schickt, in Weltzustand und Darstellung.
///
void RAD_IoNetApplyTile(RAD_IoNetEventHandlerContext_t *context, const RAD_NetTile_t *tile);

#endif
