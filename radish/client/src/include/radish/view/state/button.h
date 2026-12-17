#ifndef __RAD_VIEW_STATE_BUTTON_H__
#define __RAD_VIEW_STATE_BUTTON_H__

#include <stdbool.h>
#include <stdint.h>

///
/// @file button.h
/// @brief Das Verhalten eines runden Knopfs als Zustandsmaschine.
///
/// Der Halter meldet ihm, was die Maus tut -- hinein, hinaus, die Taste
/// gedrueckt oder losgelassen -- und liest danach seinen Zustand
/// (RAD_ButtonState()). Es gibt eine Taste; welche Maustaste das ist,
/// entscheidet der Halter.
///
/// @code{.unparsed}
///   NORMAL <-> HOVERED          MouseIn / MouseOut
///   HOVERED -> PRESSED          Taste gedrueckt
///   PRESSED -> CLICKED          Taste losgelassen
///   PRESSED -> NORMAL           MouseOut: der Druck ist abgebrochen
///   CLICKED -> wie HOVERED      beim naechsten Ereignis
///   jeder <-> DISABLED          RAD_ButtonSetEnabled()
/// @endcode
///
/// @par Ein Klick ist ein Zustand.
/// Die Ereignisse geben nichts zurueck: ob eines einen Klick abgeschlossen hat,
/// sagt #RAD_BUTTON_STATE_CLICKED. Der gilt bis zum naechsten Ereignis; der
/// Halter fragt ihn deshalb gleich danach ab.
///
/// @par Nur ununterbrochen ueber ihm.
/// Ein Klick ist Druecken und Loslassen, ohne dass die Maus ihn dazwischen
/// verlaesst. Zieht sie hinaus, ist der Druck abgebrochen -- auch wenn sie
/// zurueckkommt, bevor die Taste losgelassen wird.
///
/// @par Wo die Maus steht, sagt der Halter.
/// Gedrueckt wird nur, was die Maus ueber ihm trifft: eine Taste, die
/// gedrueckt wird, solange er NORMAL ist, aendert nichts. Ob ein Punkt ihn
/// trifft, rechnet RAD_ButtonContains() fuer den Halter aus -- der Knopf ist immer
/// rund. Auch ein Loslassen, das ausserhalb des Fensters verloren ging, meldet
/// der Halter (RAD_ButtonOnMouseOut() oder das Loslassen selbst).
///
/// @par Ohne Abhaengigkeiten.
/// Er kennt weder SDL noch ein anderes Modul des Projekts. Wie er aussieht,
/// welches Symbol er traegt und was ein Klick bewirkt, weiss nur der Halter.
///

///
/// @brief In welchem Zustand der Knopf ist.
///
typedef enum
{
    RAD_BUTTON_STATE_NORMAL = 0, ///< Die Maus steht nicht ueber ihm.
    RAD_BUTTON_STATE_HOVERED,    ///< Die Maus steht ueber ihm.
    RAD_BUTTON_STATE_PRESSED,    ///< In ihm gedrueckt, die Maus steht noch ueber ihm.
    RAD_BUTTON_STATE_CLICKED,    ///< Das letzte Ereignis hat einen Klick abgeschlossen.
    RAD_BUTTON_STATE_DISABLED    ///< Gesperrt: kein Ereignis aendert den Zustand.
} RAD_ButtonState_t;

///
/// @brief Der Knopf selbst: nur ein Name. Was er haelt, steht in
///        view/state/button.c.
///
typedef struct RAD_Button RAD_Button_t;

///
/// @brief Legt einen freien Knopf an, NORMAL.
///
/// @param[in] center_x Sein Mittelpunkt, waagerecht, in Fensterpixeln.
/// @param[in] center_y Sein Mittelpunkt, senkrecht, in Fensterpixeln.
/// @param[in] radius   Sein Radius, in Pixeln.
///
/// @return Der Knopf; NULL, wenn kein Speicher da ist.
///
RAD_Button_t* RAD_CreateButton(float center_x, float center_y, float radius);

///
/// @brief Baut den Knopf ab.
///
/// @param[in,out] button Der Zeiger des Aufrufers; danach NULL. Zeigt er schon
///                       auf NULL, tut es nichts.
///
void RAD_DestroyButton(RAD_Button_t **button);

///
/// @brief Setzt seinen Mittelpunkt, etwa wenn er mit der Kamera wandert.
///
/// Der Zustand bleibt: ob die Maus danach noch ueber ihm steht, meldet der
/// Halter.
///
/// @param[in,out] button   Der Knopf.
/// @param[in]     center_x Sein Mittelpunkt, waagerecht, in Fensterpixeln.
/// @param[in]     center_y Sein Mittelpunkt, senkrecht, in Fensterpixeln.
///
void RAD_ButtonSetCenter(RAD_Button_t *button, float center_x, float center_y);

///
/// @brief Ob ein Punkt ihn trifft: im Kreis oder auf seinem Rand.
///
/// Haengt nicht vom Zustand ab -- auch gesperrt trifft ihn, was in ihm liegt.
///
/// @param[in] button Der Knopf.
/// @param[in] x      Der Punkt, waagerecht, in Fensterpixeln.
/// @param[in] y      Der Punkt, senkrecht, in Fensterpixeln.
///
/// @return true, wenn der Punkt im Kreis oder auf seinem Rand liegt.
///
bool RAD_ButtonContains(const RAD_Button_t *button, int32_t x, int32_t y);

///
/// @brief Sperrt den Knopf oder gibt ihn frei.
///
/// Gesperrt ist er #RAD_BUTTON_STATE_DISABLED, aus jedem Zustand; ein Druck,
/// der gerade laeuft, verfaellt. Ob die Maus ueber ihm steht, merkt er sich auch
/// gesperrt: freigegeben ist er danach HOVERED oder NORMAL. Ist er schon frei,
/// aendert sich nichts.
///
/// @param[in,out] button  Der Knopf.
/// @param[in]     enabled true gibt ihn frei, false sperrt ihn.
///
void RAD_ButtonSetEnabled(RAD_Button_t *button, bool enabled);

///
/// @brief Die Maus ist ueber ihn gekommen.
///
/// @param[in,out] button Der Knopf.
///
void RAD_ButtonOnMouseIn(RAD_Button_t *button);

///
/// @brief Die Maus hat ihn verlassen, auch zusammen mit dem Fenster.
///
/// Ein Druck, der gerade laeuft, ist damit abgebrochen.
///
/// @param[in,out] button Der Knopf.
///
void RAD_ButtonOnMouseOut(RAD_Button_t *button);

///
/// @brief Die Taste ist gedrueckt worden.
///
/// @param[in,out] button Der Knopf.
///
void RAD_ButtonOnButtonDown(RAD_Button_t *button);

///
/// @brief Die Taste ist losgelassen worden.
///
/// @param[in,out] button Der Knopf.
///
void RAD_ButtonOnButtonUp(RAD_Button_t *button);

///
/// @brief Sein Zustand nach dem letzten Ereignis.
///
/// @param[in] button Der Knopf.
///
/// @return Der Zustand; #RAD_BUTTON_STATE_CLICKED genau dann, wenn das letzte
///         Ereignis einen Klick abgeschlossen hat.
///
RAD_ButtonState_t RAD_ButtonState(const RAD_Button_t *button);

#endif
