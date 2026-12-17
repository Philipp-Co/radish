#ifndef __RAD_VIEW_END_TURN_VIEW_H__
#define __RAD_VIEW_END_TURN_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/io/net_session.h>
#include <radish/model/world.h>

///
/// @file end_turn_view.h
/// @brief Ein runder Knopf zum Abgeben des eigenen Zuges.
///
/// Er traegt das Symbol "Weiter" (#RAD_ICON_END_TURN, view/rendering/icon.h)
/// und benimmt sich wie jeder Knopf des Clients (view/state/button.h,
/// view/button_view.h): oliv unter der Maus und gedrueckt.
///
/// @par Frei nur, solange man selbst dran ist.
/// Wer dran ist, liest sie bei jedem Update aus der Welt
/// (RAD_ClientWorldCurrentPlayer, model/world.h), wer man selbst ist, aus der
/// Session (own_player_id, io/net_session.h). Ist ein anderer dran, hat der
/// Server noch keinen genannt oder ist das Spiel vorbei, ist der Knopf gesperrt
/// und gedaempft.
///
/// @par Ein Klick gibt den Zug ab.
/// Dann geht das Kommando an den Server (control/end_turn.h). Ob der Zug
/// wirklich weitergeht, entscheidet er; der Knopf sperrt sich erst, wenn er
/// meldet, wer jetzt dran ist.
///
/// @par Maus-Ereignisse bekommt sie vom Aufrufer (view/view.h).
/// In Fensterkoordinaten, wie SDL sie liefert. Den Renderer haelt sie nicht
/// selbst, sie bekommt ihn bei jedem Update.
///

///
/// @brief Die Komponente selbst: nur ein Name. Was sie haelt, steht in
///        view/end_turn_view.c.
///
typedef struct RAD_EndTurnView RAD_EndTurnView_t;

///
/// @brief Legt eine EndTurnView an.
///
/// @param[in] center_x Der Mittelpunkt des Knopfs, waagerecht, in Fensterpixeln.
/// @param[in] center_y Der Mittelpunkt des Knopfs, senkrecht, in Fensterpixeln.
/// @param[in] radius   Sein Radius, in Pixeln.
/// @param[in] world    Woraus sie liest, wer dran ist und ob das Spiel vorbei ist.
/// @param[in] session  Woraus sie liest, wer man selbst ist; darueber geht das
///                     Kommando hinaus.
///
/// "world" und "session" gehoeren dem Aufrufer und muessen die EndTurnView
/// ueberleben.
///
/// @return Die EndTurnView; NULL, wenn kein Speicher da ist.
///
RAD_EndTurnView_t* RAD_CreateEndTurnView(int32_t center_x, int32_t center_y, int32_t radius,
                                         const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session);

///
/// @brief Baut die EndTurnView ab.
///
/// @param[in,out] end_turn_view Der Zeiger des Aufrufers; danach NULL. Zeigt er
///                              schon auf NULL, tut es nichts.
///
void RAD_DestroyEndTurnView(RAD_EndTurnView_t **end_turn_view);

///
/// @brief Wertet das Druecken oder Loslassen einer Maustaste aus.
///
/// Schliesst es einen Klick ab, solange man dran ist, geht das Kommando hinaus.
///
/// @param[in,out] end_turn_view Die EndTurnView.
/// @param[in]     button        Das Ereignis, in Fensterkoordinaten, wie SDL es
///                              liefert.
///
/// @return true, wenn es den Knopf trifft -- dann sollte der Aufrufer es nicht
///         an das weitergeben, was unter ihm liegt. Das gilt auch, wenn man nicht
///         dran ist: ein Klick auf den gedaempften Knopf waehlt nicht das Feld
///         darunter aus.
///
bool RAD_EndTurnViewHandleMouseButton(RAD_EndTurnView_t *end_turn_view, const SDL_MouseButtonEvent *button);

///
/// @brief Wertet eine Mausbewegung aus: ob die Maus ueber dem Knopf steht.
///
/// Nimmt die Bewegung nicht fuer sich: der Aufrufer gibt sie weiter wie zuvor.
///
/// @param[in,out] end_turn_view Die EndTurnView.
/// @param[in]     motion        Die Bewegung, in Fensterkoordinaten, wie SDL sie
///                              liefert.
///
void RAD_EndTurnViewHandleMouseMotion(RAD_EndTurnView_t *end_turn_view, const SDL_MouseMotionEvent *motion);

///
/// @brief Die Maus hat das Fenster verlassen.
///
/// Dann kommt keine Bewegung mehr, die den Knopf verliesse; ein Druck, der
/// gerade laeuft, verfaellt.
///
/// @param[in,out] end_turn_view Die EndTurnView.
///
void RAD_EndTurnViewHandleMouseLeave(RAD_EndTurnView_t *end_turn_view);

///
/// @brief Sperrt oder gibt den Knopf frei, je nachdem, wer dran ist, und
///        zeichnet ihn. Einmal je Frame zu rufen.
///
/// @param[in,out] end_turn_view Die EndTurnView.
/// @param[in]     renderer      Der Renderer, auf den gezeichnet wird.
///
void RAD_UpdateEndTurnView(RAD_EndTurnView_t *end_turn_view, SDL_Renderer *renderer);

#endif
